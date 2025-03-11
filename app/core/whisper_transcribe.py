from typing import Dict, Any
from pathlib import Path
from fastapi import HTTPException
from app.utils.config import settings
from app.utils.logger import get_logger
from app.services.whisper_service import transcribe_audio
from app.services.audio_service import AudioService
from app.services.firebase_service import FirebaseService
from app.services.storage_service import StorageService
from app.services.video_processor_service import VideoProcessorService  # Add this import
from app.utils.common import generate_unique_filename  # Add this import
from google.cloud import firestore as firestore_types

logger = get_logger(__name__)

class WhisperTranscriber:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.downloads_dir = Path(settings.DOWNLOADS_DIR)
        self.audio_service = AudioService()
        self.firebase_service = FirebaseService()
        self.storage_service = StorageService()
        self.video_processor = VideoProcessorService()  # Add this line
        self.output_dir = Path(settings.OUTPUT_DIR)  # Add this line

    async def process(self, project_id: str) -> Dict[str, Any]:
        """Process video file for transcription"""
        try:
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
            input_filename = project_details["fileName"]

            # Update status to processing
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'status': 'transcribing',
                    'progress': 10,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )

            # Download video file
            storage_folder = f"user_files/{user_id}"
            download_result = await self.storage_service.download_file(
                storage_folder=storage_folder,
                filename=input_filename
            )

            if download_result["status"] == "error":
                raise HTTPException(status_code=404, detail=download_result["error"])

            # input_filename='q.mp4'
            video_path = self.downloads_dir / input_filename

            # Extract audio
            audio_result = await self.audio_service.extract_audio(
                video_path=video_path
            )

            if audio_result["status"] == "error":
                raise HTTPException(status_code=500, detail=audio_result["error"])

            # Update progress
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'progress': 50,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )

            # Transcribe audio
            transcription = await transcribe_audio(
                file_path=audio_result["audio_path"],
                api_key=self.api_key,
                language=None,
                timestamp_granularities=["word","segment"]
            )

            # Generate thumbnail from video (moved to after transcription)
            logger.info("Starting thumbnail generation from video")
            thumbnail_filename = f"thumbnail_{generate_unique_filename()}.jpg"
            thumbnail_path = self.output_dir / thumbnail_filename
            
            thumbnail_result = await self.video_processor.thumbnail_extractor(
                video_path=str(video_path),
                output_path=str(thumbnail_path)
            )

            if thumbnail_result["status"] == "error":
                logger.error(f"Thumbnail extraction failed: {thumbnail_result['error']}")
                raise HTTPException(status_code=500, detail=thumbnail_result["error"])

            # Upload thumbnail
            thumbnail_storage_path = f"user_files/{user_id}/thumbnails/{thumbnail_filename}"
            thumbnail_upload_result = await self.storage_service.upload_file(
                file_path=str(thumbnail_path),
                destination_path=thumbnail_storage_path
            )

            if thumbnail_upload_result["status"] == "error":
                logger.error(f"Thumbnail upload failed: {thumbnail_upload_result['error']}")
                raise HTTPException(status_code=500, detail=thumbnail_upload_result["error"])

            # Get permanent thumbnail URL
            thumbnail_url = await self.storage_service.get_permanent_url(thumbnail_storage_path)

            # Update Firebase with transcription and thumbnail info
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    "status": "completed",
                    'transcription': transcription,
                    'transcriptionProgress': 100,
                    'thumbnailFilename': thumbnail_filename,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP,
                    "isActive": True,
                    'progress': 100,
                }
            )

            # Cleanup files
            await self.storage_service.delete_local_file(video_path)
            await self.storage_service.delete_local_file(thumbnail_path)
            await self.audio_service.clean_temp_files(audio_result["audio_path"])

            return {
                "status": "completed",
                'progress': 100,
                "message": "Transcription completed successfully",
                "transcription": transcription,
                'thumbnail_filename': thumbnail_filename,
                'thumbnail_url': thumbnail_url,
                "isActive":True
            }

        except Exception as e:
            logger.error(f"Error during transcription: {str(e)}")
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'status': 'failed',
                    'error': str(e),
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )
            raise HTTPException(status_code=500, detail=str(e))
