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

logger = get_logger(__name__)


class EffectsAI:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.model = "gpt-4-1106-preview"  # Add model parameter
        self.audio_service = AudioService()
        self.downloads_dir = Path(settings.DOWNLOADS_DIR)
        self.assistant_id = settings.OPENAI_ASSISTANT_SEGMENT_ANALYSER
        self.video_processor = VideoProcessorService()
        self.output_dir = Path(settings.OUTPUT_DIR)
        self.firebase_service = FirebaseService()
        self.storage_service = StorageService()

    async def process(self, project_id: str) -> Dict[str, Any]:
        """
        Complete processing pipeline including Firebase operations and AI processing
        """

        try:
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
            storage_folder = f"user_files/{user_id}"
            download_result = await self.storage_service.download_file(
                storage_folder=storage_folder,
                filename=input_filename
            )

            if download_result["status"] == "error":
                raise HTTPException(status_code=404, detail=download_result["error"])

            # Update progress for AI processing
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="processing",
                progress=30,
                message="Starting AI processing"
            )
            # input_filename='VID_20250129201731.mp4'
            # AI Processing Steps
            video_path = self.downloads_dir / input_filename
            output_path = self.output_dir / output_filename

            if not video_path.exists():
                raise HTTPException(
                    status_code=404,
                    detail=f"Video file not found in downloads directory: {input_filename}"
                )

            # Generate thumbnail from first frame
            logger.info("Starting thumbnail generation process")
            thumbnail_filename = f"thumbnail_{output_filename.rsplit('.', 1)[0]}.jpg"
            thumbnail_path = self.output_dir / thumbnail_filename
            logger.info(f"Thumbnail will be saved to: {thumbnail_path}")

            thumbnail_result = await self.video_processor.thumbnail_extractor(
                video_path=str(video_path),
                output_path=str(thumbnail_path)
            )
            logger.info(f"Thumbnail extraction result: {thumbnail_result}")

            if thumbnail_result["status"] == "error":
                logger.error(f"Thumbnail extraction failed: {thumbnail_result['error']}")
                raise HTTPException(status_code=500, detail=thumbnail_result["error"])

            # Upload thumbnail

            thumbnail_storage_path = f"user_files/{user_id}/{thumbnail_filename}"
            logger.info(f"Uploading thumbnail to: {thumbnail_storage_path}")

            thumbnail_upload_result = await self.storage_service.upload_file(
                file_path=str(thumbnail_path),
                destination_path=thumbnail_storage_path
            )
            logger.info(f"Thumbnail upload result: {thumbnail_upload_result}")

            if thumbnail_upload_result["status"] == "error":
                logger.error(f"Thumbnail upload failed: {thumbnail_upload_result['error']}")
                raise HTTPException(status_code=500, detail=thumbnail_upload_result["error"])

            # Remove URL generation code and just use the filename
            logger.info(f"Using thumbnail filename: {thumbnail_filename}")

            # Step 1: Extract audio from video
            logger.info(f"Starting audio extraction from: {input_filename}")
            audio_result = await self.audio_service.extract_audio(
                video_path=video_path
            )

            if audio_result["status"] == "error":
                raise HTTPException(status_code=500, detail=audio_result["error"])

            # Update progress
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

            # Clean the segments
            transcription['segments'] = clean_transcript_segments(transcription['segments'])
            logger.info(f"Cleaned transcription segments: {transcription['segments']}")

            # Process each segment with chat completion
            processed_segments = await process_segments_with_assistant(
                segments=transcription['segments'],
                get_completion_fn=get_chat_completion,
                model=self.model,
                api_key=self.api_key
            )
            logger.info(f"Processed segments without AI effects and recommendations: {processed_segments}")

            # Add recommendations to segments
            processed_segments = process_segments_with_recommendations(processed_segments)

            # Update transcription with processed segments
            transcription['segments'] = processed_segments
            logger.info(f"Processed segments with AI effects and recommendations: {processed_segments}")
            # Update progress
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="processing",
                progress=70,
                message="Processing with AI assistant"
            )

            # Step 4: Process video with effects
            video_result = await self.video_processor.process_video_effects(
                video_filename=input_filename,
                output_path=str(output_path),
                segments=processed_segments
            )

            if video_result["status"] == "error":
                raise HTTPException(status_code=500, detail=video_result["error"])

            # Clean up audio files
            await self.audio_service.clean_temp_files(audio_result["audio_path"])

            # Upload processed file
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
                    'thumbnailFilename': thumbnail_filename,  # Store just the filename
                    'status': 'completed',
                    'progress': 100,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )

            # Clean up thumbnail file
            await self.storage_service.delete_local_file(thumbnail_path)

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
                "thumbnail_filename": thumbnail_filename,  # Return filename instead of URL
                "thumbnail_result": thumbnail_result,
                "thumbnail_upload": thumbnail_upload_result,
            }

        except Exception as e:
            # Update progress on error
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="failed",
                progress=0,
                message=str(e)
            )
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=str(e))
