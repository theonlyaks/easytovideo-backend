from typing import Dict, Any
from pathlib import Path
from fastapi import HTTPException
from app.utils.config import settings
from app.utils.logger import get_logger
from app.services.whisper_service import transcribe_audio
from app.services.audio_service import AudioService
from app.services.video_processor_service import VideoProcessorService
from app.services.firebase_service import FirebaseService
from app.services.storage_service import StorageService
from app.utils.common import generate_unique_filename
from app.utils.segments import clean_transcript_segments, process_segments_with_recommendations
from app.utils.assistant import process_segments_with_assistant
from app.services.chat_completion_service import get_chat_completion
from google.cloud import firestore as firestore_types  # Add this import
from app.services.credit_service import CreditService
from app.services.video_engine import ViralEngine  # Add this import
from app.services.global_theme_analyzer import GlobalThemeAnalyzer  # Add this import
import os

logger = get_logger(__name__)

PROGRESS_STEPS = {
    'STARTED': {'progress': 0, 'message': 'Starting process'},
    'DOWNLOADING': {'progress': 5, 'message': 'Downloading input file'},
    'DOWNLOADED': {'progress': 10, 'message': 'File downloaded successfully'},
    'CLIPPING': {'progress': 15, 'message': 'Clipping video'},
    'AUDIO_EXTRACTION': {'progress': 20, 'message': 'Extracting audio'},
    'TRANSCRIPTION': {'progress': 25, 'message': 'Transcribing audio'},
    'TRANSCRIPTION_COMPLETE': {'progress': 30, 'message': 'Transcription completed'},
    'AI_PROCESSING': {'progress': 35, 'message': 'Processing with AI assistant'},
    'EFFECTS_PROCESSING': {'progress': 35, 'message': 'Starting video effects'}, # Video processing starts at 35%
    'THUMBNAIL_GENERATION': {'progress': 92, 'message': 'Generating thumbnail'},
    'UPLOADING': {'progress': 95, 'message': 'Uploading processed file'},
    'CLEANUP': {'progress': 98, 'message': 'Cleaning up temporary files'},
    'COMPLETED': {'progress': 100, 'message': 'Processing completed'},
    'FAILED': {'progress': 0, 'message': 'Processing failed'}
}

class EffectsAI:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.model = "gpt-4o-mini"
        self.audio_service = AudioService()  # No need to pass output_dir
        self.downloads_dir = Path(settings.DOWNLOADS_DIR)
        self.assistant_id = settings.OPENAI_ASSISTANT_SEGMENT_ANALYSER
        self.video_processor = VideoProcessorService()
        self.output_dir = Path(settings.OUTPUT_DIR)
        self.firebase_service = FirebaseService()
        self.storage_service = StorageService()
        self.credit_service = CreditService()
        self.viral_engine = ViralEngine()
        self.theme_analyzer = GlobalThemeAnalyzer()

    async def update_status(self, project_id: str, status_key: str, custom_message: str = None):
        """Helper method to update progress status"""
        progress_data = PROGRESS_STEPS[status_key]
        await self.firebase_service.update_progress(
            collection_name=settings.PROJECTS_COLLECTION,
            doc_id=project_id,
            status="processing" if status_key != 'COMPLETED' and status_key != 'FAILED' else status_key.lower(),
            progress=progress_data['progress'],
            message=custom_message or progress_data['message']
        )

    async def process(self, project_id: str) -> Dict[str, Any]:
        """
        Complete processing pipeline including Firebase operations and AI processing
        """
        try:
            await self.update_status(project_id, 'STARTED')
            
            # Get project data first
            project_data = await self.firebase_service.get_doc_by_id(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id
            )
            print(f"Project Data {project_data["data"]}")

            # Extract user_id
            user_id = project_data["data"]["userId"]
            logger.info(f"User ran out of credit{project_data["data"]}")
            # Check credits before processing
            has_credits = await self.credit_service.check_credits(user_id)
            if not has_credits:
                await self.firebase_service.update_progress(
                    collection_name=settings.PROJECTS_COLLECTION,
                    doc_id=project_id,
                    status="failed",
                    progress=0,
                    message="Not enough credits to process video"
                )
                logger.info(f"User ran out of credit")

                return {
                    "status": "error",
                    "detail": "Not enough credits to process video"
                }

            # Initialize progress
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="processing",
                progress=0,
                message="Starting process"
            )

            # Get project data
            project_data = await self.firebase_service.get_doc_by_id(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id
            )

            # Extract project details
            project_details = project_data["data"]
            user_id = project_details["userId"]
            input_filename = project_details["fileName"]
            output_filename = generate_unique_filename()

            # Create output directory
            self.output_dir.mkdir(parents=True, exist_ok=True)

            # Download input file
            await self.update_status(project_id, 'DOWNLOADING')
            storage_folder = f"user_files/{user_id}"
            download_result = await self.storage_service.download_file(
                storage_folder=storage_folder,
                filename=input_filename
            )
            await self.update_status(project_id, 'DOWNLOADED')

            if download_result["status"] == "error":
                raise HTTPException(status_code=404, detail=download_result["error"])

            # Add video clipping if isOriginalClip is false
            if not project_details.get("isOriginalClip", True):
                await self.update_status(project_id, 'CLIPPING')
                start_time = project_details.get("startTime", 0)
                end_time = project_details.get("endTime", None)
                
                # Generate unique name for clipped file
                clipped_filename = f"clipped_{generate_unique_filename()}"
                clipped_path = self.downloads_dir / clipped_filename
                
                clip_result = await self.video_processor.video_clip(
                    video_path=str(self.downloads_dir / input_filename),
                    start_time=start_time,
                    end_time=end_time,
                    download_dir=str(self.downloads_dir),
                    output_path=str(clipped_path)
                )
                
                if clip_result["status"] == "error":
                    raise HTTPException(status_code=500, detail=clip_result["error"])
                
                # Delete original downloaded file
                await self.storage_service.delete_local_file(self.downloads_dir / input_filename)
                
                # Update input_filename to use clipped video
                input_filename = clipped_filename

            # Update progress for AI processing
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="processing",
                progress=30,
                message="Starting AI processing"
            )
            # input_filename='qqq.mp4'
            # AI Processing Steps
            video_path = self.downloads_dir / input_filename
            output_path = self.output_dir / output_filename

            if not video_path.exists():
                raise HTTPException(
                    status_code=404,
                    detail=f"Video file not found in downloads directory: {input_filename}"
                )

            # Step 1: Extract audio from video
            await self.update_status(project_id, 'AUDIO_EXTRACTION')
            logger.info(f"Starting audio extraction from: {input_filename}")
            audio_result = await self.audio_service.extract_audio(
                video_path=video_path
            )

            if audio_result["status"] == "error":
                raise HTTPException(status_code=500, detail=audio_result["error"])

            # Update progress
            await self.update_status(project_id, 'TRANSCRIPTION')
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="processing",
                progress=50,
                message="Audio extracted, starting transcription"
            )
            
            # Step 2: Transcribe the audio
            logger.info("Starting audio transcription")
            transcription = await transcribe_audio(
                file_path=audio_result["audio_path"],
                api_key=self.api_key,
                language=None,
                timestamp_granularities=["segment"]
            )
            await self.update_status(project_id, 'TRANSCRIPTION_COMPLETE')

            print(f"{transcription['text']}")

            # Analyze global theme
            global_theme = await self.theme_analyzer.analyze_transcript(
                full_text=transcription['text'],
                get_completion_fn=get_chat_completion,
                model=self.model,
                api_key=self.api_key
            )
            logger.info(f"Global theme analysis: {global_theme}")

            # Set global theme in video processor
            self.video_processor.ai_globale_theme = global_theme
            # Clean the segments
            transcription['segments'] = clean_transcript_segments(transcription['segments'])
            logger.info(f"Cleaned transcription segments: {transcription['segments']}")

            # Process each segment with chat completion
            await self.update_status(project_id, 'AI_PROCESSING')
            processed_segments = await process_segments_with_assistant(
                segments=transcription['segments'],
                get_completion_fn=get_chat_completion,
                model=self.model,
                api_key=self.api_key
            )
            logger.info(f"Processed segments without AI effects and recommendations: {processed_segments}")

            # Process with Viral Engine
            logger.info("Processing segments with Viral Engine")
            viral_processed_segments = self.viral_engine.process_all_segments(processed_segments)
            logger.info(f"Viral engine processed segments: {viral_processed_segments}")

            # Update transcription with viral processed segments
            transcription['segments'] = viral_processed_segments
            logger.info(f"Final processed segments: {viral_processed_segments}")


            
            # Update progress
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="processing",
                progress=70,
                message="Processing with AI assistant"
            )
            # return None
            # Step 4: Process video with effects
            await self.update_status(project_id, 'EFFECTS_PROCESSING')
            video_result = await self.video_processor.process_video_effects(
                video_filename=input_filename,
                output_path=str(output_path),
                segments=viral_processed_segments,
                project_id=project_id  # Add this parameter
            )
            # return

            # return  None
            if video_result["status"] == "error":
                raise HTTPException(status_code=500, detail=video_result["error"])

            # Generate thumbnail from output video
            await self.update_status(project_id, 'THUMBNAIL_GENERATION')
            logger.info("Starting thumbnail generation from output video")
            thumbnail_filename = f"thumbnail_{output_filename.rsplit('.', 1)[0]}.jpg"
            thumbnail_path = self.output_dir / thumbnail_filename
            logger.info(f"Thumbnail will be saved to: {thumbnail_path}")
            
            thumbnail_result = await self.video_processor.thumbnail_extractor(
                video_path=str(output_path),  # Use output video path instead of input
                output_path=str(thumbnail_path)
            )
            logger.info(f"Thumbnail extraction result: {thumbnail_result}")

            if thumbnail_result["status"] == "error":
                logger.error(f"Thumbnail extraction failed: {thumbnail_result['error']}")
                raise HTTPException(status_code=500, detail=thumbnail_result["error"])

            # Upload thumbnail
            await self.update_status(project_id, 'UPLOADING')
            thumbnail_storage_path = f"user_files/{user_id}/thumbnails/{thumbnail_filename}"
            logger.info(f"Uploading thumbnail to: {thumbnail_storage_path}")
            
            thumbnail_upload_result = await self.storage_service.upload_file(
                file_path=str(thumbnail_path),
                destination_path=thumbnail_storage_path
            )
            logger.info(f"Thumbnail upload result: {thumbnail_upload_result}")

            if thumbnail_upload_result["status"] == "error":
                logger.error(f"Thumbnail upload failed: {thumbnail_upload_result['error']}")
                raise HTTPException(status_code=500, detail=thumbnail_upload_result["error"])

            # Get permanent thumbnail URL
            logger.info(f"Generating permanent URL for thumbnail: {thumbnail_storage_path}")
            thumbnail_url = await self.storage_service.get_permanent_url(thumbnail_storage_path)
            
            if not thumbnail_url:
                logger.error("Failed to generate permanent thumbnail URL")
                # Continue processing but log the file details for debugging
                logger.error(f"Thumbnail file details - Path: {thumbnail_path}, Storage Path: {thumbnail_storage_path}")
            else:
                logger.info(f"Generated thumbnail URL: {thumbnail_url}")

            # Clean up audio files
            await self.audio_service.clean_temp_files(audio_result["audio_path"])

            # Upload processed file
            await self.update_status(project_id, 'UPLOADING')
            output_storage_path = f"user_files/{user_id}/{output_filename}"
            output_file_path = str(output_path)

            logger.info(f"Uploading processed file... {output_file_path}")


            upload_result = await self.storage_service.upload_file(
                file_path=output_file_path,
                destination_path=output_storage_path
            )

            logger.info(f"Upload result{upload_result}")

            if upload_result["status"] == "error":
                raise HTTPException(status_code=500, detail=upload_result["error"])

            logger.info(f"Cleaning up files")

            # Cleanup local files
            await self.update_status(project_id, 'CLEANUP')
            cleanup_results = {
                "input": await self.storage_service.delete_local_file(video_path),
                "output": await self.storage_service.delete_local_file(output_path)
            }
            logger.info(f"Wrapping up")

            # Update project document
            update_result = await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'outputFileName': output_filename,
                    'outputStoragePath': output_storage_path,
                    'thumbnailFilename':thumbnail_filename,
                    'status': 'completed',
                    'progress': 100,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )

            # Clean up thumbnail file
            await self.storage_service.delete_local_file(thumbnail_path)

            await self.update_status(project_id, 'COMPLETED')
            return {
                "status": "success",
                "project": project_data,
                "download": download_result,
                "process": video_result,
                "upload": upload_result,
                "cleanup": cleanup_results,
                "output_filename": output_filename,
                "output_storage_path": output_storage_path,
                "update_result": update_result,
                "thumbnail_filename":thumbnail_filename,
                "thumbnail_url": thumbnail_url,
            }

        except Exception as e:
            logger.error(f"Error occurred during processing: {str(e)}")
            await self.update_status(project_id, 'FAILED', str(e))
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="failed",
                progress=0,
                message=str(e)
            )

            # Restore credit using credit service
            await self.credit_service.restore_credit_on_failure(project_data["data"]["userId"])
            logger.info(f"Credit restoration attempted for user {project_data['data']['userId']}")

            raise HTTPException(status_code=500, detail=str(e))
