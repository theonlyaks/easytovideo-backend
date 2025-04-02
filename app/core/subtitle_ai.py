from typing import Dict, Any
from pathlib import Path
from fastapi import HTTPException
from app.utils.config import settings
from app.utils.logger import get_logger
from app.services.subtitle_processor import SubtitleService
from app.services.firebase_service import FirebaseService
from app.services.storage_service import StorageService
from app.utils.common import generate_unique_filename
from google.cloud import firestore as firestore_types
from app.services.credit_service import CreditService
from app.services.subscription_service import SubscriptionService
import tempfile

logger = get_logger(__name__)

PROGRESS_STEPS = {
    'STARTED': {'progress': 0, 'message': 'Starting subtitle process'},
    'DOWNLOADING': {'progress': 20, 'message': 'Downloading video file'},
    'PROCESSING': {'progress': 40, 'message': 'Adding subtitle'},
    'UPLOADING': {'progress': 80, 'message': 'Uploading processed video'},
    'CLEANUP': {'progress': 90, 'message': 'Cleaning up'},
    'COMPLETED': {'progress': 100, 'message': 'Subtitle processing completed'},
    'FAILED': {'progress': 0, 'message': 'Processing failed'}
}

class SubtitleAI:
    def __init__(self):
        self.downloads_dir = Path(settings.DOWNLOADS_DIR)
        self.output_dir = Path(settings.OUTPUT_DIR)
        self.subtitle_service = SubtitleService()
        self.firebase_service = FirebaseService()
        self.storage_service = StorageService()
        self.temp_dir = Path(settings.TEMP_DIR)
        self.credit_service = CreditService()
        self.subscription_service = SubscriptionService()

    async def update_status(self, project_id: str, status_key: str, custom_message: str = None):
        """Helper method to update progress status"""
        # Convert lowercase status keys to uppercase
        status_key = status_key.upper()
        
        # Default to FAILED if status key not found
        progress_data = PROGRESS_STEPS.get(status_key, PROGRESS_STEPS['FAILED'])
        
        await self.firebase_service.update_progress(
            collection_name=settings.PROJECTS_COLLECTION,
            doc_id=project_id,
            status="processing" if status_key not in ['COMPLETED', 'FAILED'] else status_key.lower(),
            progress=progress_data['progress'],
            message=custom_message or progress_data['message']
        )

    async def process(self, project_id: str) -> Dict[str, Any]:
        """Process video with subtitles based on project settings"""
        try:
            tempfile.tempdir = self.temp_dir
            await self.update_status(project_id, 'STARTED')

            # Get project data
            project_data = await self.firebase_service.get_doc_by_id(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id
            )

            if not project_data:
                raise HTTPException(status_code=404, detail="Project not found")

            # Extract project details
            project_details = project_data["data"]
            user_id = project_details["userId"]
            
            # Check credits before processing
            has_credits = await self.credit_service.check_credits(user_id)
            # if not has_credits:
            #     await self.firebase_service.update_progress(
            #         collection_name=settings.PROJECTS_COLLECTION,
            #         doc_id=project_id,
            #         status="failed",
            #         progress=0,
            #         message="Not enough credits to process video"
            #     )
            #     logger.info(f"User ran out of credit")
            #
            #     return {
            #         "status": "error",
            #         "detail": "Not enough credits to process video"
            #     }
                
            input_filename = project_details["fileName"]
            subtitle_position = project_details.get("subTitlePosition", {})
            frontend_height = subtitle_position.get("frontend_video_height", 1036)
            y_position = subtitle_position.get("y_position", 672)
            selected_theme_id = project_details.get("selectedThemeId", "single-word")
            transcription = project_details.get("transcription", {})
            theme_customization = project_details.get("themeCustomization", {})

            if not transcription:
                raise HTTPException(status_code=400, detail="No transcription data found")

            # Check subscription status using the service
            has_active_subscription = await self.subscription_service.check_subscription_status(user_id)
            is_watermark = not has_active_subscription

            # Generate output filename
            output_filename = generate_unique_filename()

            # Download input file
            await self.update_status(project_id, 'DOWNLOADING')
            storage_folder = f"user_files/{user_id}"
            download_result = await self.storage_service.download_file(
                storage_folder=storage_folder,
                filename=input_filename
            )

            if download_result["status"] == "error":
                raise HTTPException(status_code=404, detail=download_result["error"])

            # Process subtitles
            await self.update_status(project_id, 'PROCESSING')
            # input_filename='qq.mp4'

            video_path = self.downloads_dir / input_filename
            output_path = self.output_dir / output_filename
            print(project_details.get("selectedThemeId", 'word_group_segment'),theme_customization.get("fontId", 'poppins-regular')
                  ,frontend_height,y_position,theme_customization.get("fontSize", 40),theme_customization.get("color", "#FFFFFF"))
            result = await self.subtitle_service.process_subtitles(
                video_path=video_path,
                output_path=output_path,
                transcript=transcription,
                case_name=project_details.get("selectedThemeId", 'word_group_segment'),
                font_code=theme_customization.get("fontId", 'poppins-regular'),
                frontend_height=frontend_height,
                y_position=y_position,
                font_size=theme_customization.get("fontSize", 40),
                color=theme_customization.get("color", "#FFFFFF"),
                bg_color=theme_customization.get("color", "#FFFFFF"),
                highlight_color=theme_customization.get("color", "#FFFFFF"),
                is_watermark=is_watermark  # Add watermark parameter
            )

            # return

            if result["status"] == "error":
                raise HTTPException(status_code=500, detail=result["error"])


            # Upload processed file
            await self.update_status(project_id, 'UPLOADING')
            output_storage_path = f"user_files/{user_id}/{output_filename}"
            upload_result = await self.storage_service.upload_file(
                file_path=str(output_path),
                destination_path=output_storage_path
            )

            if upload_result["status"] == "error":
                raise HTTPException(status_code=500, detail=upload_result["error"])

            # Cleanup local files
            await self.update_status(project_id, 'CLEANUP')
            cleanup_results = {
                "input": await self.storage_service.delete_local_file(video_path),
                "output": await self.storage_service.delete_local_file(output_path)
            }

            # Update project document
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'outputFileName': output_filename,
                    'outputStoragePath': output_storage_path,
                    'status': 'completed',
                    'progress': 100,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )

            await self.update_status(project_id, 'COMPLETED')
            return {
                "status": "success",
                "output_filename": output_filename,
                "output_storage_path": output_storage_path,
                "download": download_result,
                "process": result,
                "upload": upload_result,
                "cleanup": cleanup_results
            }

        except Exception as e:
            logger.error(f"Error during subtitle processing: {str(e)}")
            await self.update_status(project_id, 'FAILED', str(e))
            
            # Restore credit on failure
            if 'project_data' in locals() and project_data and 'data' in project_data and 'userId' in project_data["data"]:
                await self.credit_service.restore_credit_on_failure(project_data["data"]["userId"])
                logger.info(f"Credit restoration attempted for user {project_data['data']['userId']}")
                
            raise HTTPException(status_code=500, detail=str(e))
