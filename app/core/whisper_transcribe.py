from typing import Dict, Any
from pathlib import Path
from fastapi import HTTPException
from app.utils.config import settings
from app.utils.logger import get_logger
from app.services.whisper_service import transcribe_audio
from app.services.elvenlab_scribe_service import transcribe_audio_with_scribe
from app.services.audio_service import AudioService
from app.services.firebase_service import FirebaseService
from app.services.storage_service import StorageService
from app.services.video_processor_service import VideoProcessorService
from app.services.translation_service import TranslationService
from app.utils.common import generate_unique_filename
from google.cloud import firestore as firestore_types

logger = get_logger(__name__)

class WhisperTranscriber:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.downloads_dir = Path(settings.DOWNLOADS_DIR)
        self.audio_service = AudioService()
        self.firebase_service = FirebaseService()
        self.storage_service = StorageService()
        self.video_processor = VideoProcessorService()
        self.translation_service = TranslationService(api_key=self.api_key)
        self.output_dir = Path(settings.OUTPUT_DIR)
    
    async def count_user_projects(self, user_id: str) -> int:
        """Count the total number of projects for a user"""
        try:
            # Use the new method to get user's projects
            user_projects = await self.firebase_service.get_docs_by_field(
                collection_name=settings.PROJECTS_COLLECTION,
                field="userId",
                value=user_id
            )
            return len(user_projects)
        except Exception as e:
            logger.error(f"Error counting user projects: {str(e)}")
            return 0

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
            
            # Count user's projects and generate a new title
            project_count = await self.count_user_projects(user_id)
            new_title = f"My video ({project_count})"
            logger.info(f"Setting project title to: {new_title}")
            
            # Update the project with the new title
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'title': new_title,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )
            
            input_filename = project_details["fileName"]
            
            # Get language info from translation service
            (whisper_language, _, _, needs_translation, _, elevenlab_language_code, 
             source_lang_name, target_lang_name) = self.translation_service.parse_language_info(project_details)
            
            logger.info(f"Using whisper language: {whisper_language}, ElevenLabs language code: {elevenlab_language_code}")
            logger.info(f"Source language: {source_lang_name}, Target language: {target_lang_name}, Needs translation: {needs_translation}")

            # Update status to processing
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'status': 'transcribing',
                    'transcriptionProgress': 10,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )

            # Download video file
            # storage_folder = f"user_files/{user_id}"
            # download_result = await self.storage_service.download_file(
            #     storage_folder=storage_folder,
            #     filename=input_filename
            # )
            #
            # if download_result["status"] == "error":
            #     raise HTTPException(status_code=404, detail=download_result["error"])

            input_filename='qqqq.mp4'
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
                    'transcriptionProgress': 50,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP
                }
            )

            # Choose transcription service based on translation needs
            if needs_translation:
                # Use Whisper if translation is needed
                logger.info("Using Whisper for transcription as translation is needed")
                transcription = await transcribe_audio(
                    file_path=audio_result["audio_path"],
                    api_key=self.api_key,
                    # language=whisper_language,
                    timestamp_granularities=["word", "segment"]
                )
            else:
                # Use ElevenLabs Scribe if no translation is needed
                logger.info(f"Using ElevenLabs Scribe for transcription as no translation is needed with language code: {elevenlab_language_code}")
                transcription = await transcribe_audio_with_scribe(
                    file_path=audio_result["audio_path"],
                    language_code=elevenlab_language_code,  # Use ElevenLabs language code instead
                    filter_spaces=True  # Enable filtering spaces by default
                )

            print(transcription)
            exit()
            logger.info(f"Audio transcribed successfully, now processing translation if needed")
            # Process transcription with translation if needed
            translation_result = await self.translation_service.process_transcription(
                transcription=transcription,
                project_details=project_details,
                project_id=project_id,
                firebase_service=self.firebase_service
            )
            
            # Extract processed transcription and metadata
            transcription = translation_result["transcription"]
            source_lang = translation_result["sourceLanguage"]
            target_lang = translation_result["targetLanguage"]
            whisper_language = translation_result["whisperLanguage"]
            subtitle_type = translation_result["subtitleType"]
            is_native = translation_result["is_native"]
            is_different_language = translation_result["is_different_language"]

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

            # Update Firebase with transcription, language info and thumbnail info
            await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    "status": "completed",
                    'transcription': transcription,
                    'transcriptionProgress': 100,
                    'thumbnailFilename': thumbnail_filename,
                    'updatedAt': firestore_types.SERVER_TIMESTAMP,
                    'sourceLanguage': source_lang,
                    'targetLanguage': target_lang,
                    'whisperLanguage': whisper_language,
                    'subtitleType': subtitle_type,
                    'isNative': is_native,
                    'isDifferentLanguage': is_different_language,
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
                'sourceLanguage': source_lang,
                'targetLanguage': target_lang,
                'is_native': is_native,
                'is_different_language': is_different_language,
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
