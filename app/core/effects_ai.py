from typing import Dict, Any, Literal
from pathlib import Path
from fastapi import HTTPException
from app.utils.config import settings
from app.utils.logger import get_logger
from app.services.whisper_service import transcribe_audio
from app.services.audio_service import AudioService
from app.services.assistant_service import get_assistant_response
from app.services.video_processor_service import VideoProcessorService
from app.services.firebase_service import FirebaseService
from app.services.storage_service import StorageService
from app.utils.common import generate_unique_filename
from app.utils.segments import clean_transcript_segments, process_segments_with_recommendations
from app.utils.assistant import process_segments_with_assistant
from firebase_admin import firestore
import time
from app.services.chat_completion_service import get_chat_completion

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
            # download_result = await self.storage_service.download_file(
            #     storage_folder=storage_folder,
            #     filename=input_filename
            # )
            #
            # if download_result["status"] == "error":
            #     raise HTTPException(status_code=404, detail=download_result["error"])

            # Update progress for AI processing
            await self.firebase_service.update_progress(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                status="processing",
                progress=30,
                message="Starting AI processing"
            )
            input_filename='VID_20250129201731.mp4'
            # AI Processing Steps
            video_path = self.downloads_dir / input_filename
            output_path = self.output_dir / output_filename

            if not video_path.exists():
                raise HTTPException(
                    status_code=404,
                    detail=f"Video file not found in downloads directory: {input_filename}"
                )

            # Step 1: Extract audio from video
            logger.info(f"Starting audio extraction from: {input_filename}")
            # audio_result = await self.audio_service.extract_audio(
            #     video_path=video_path
            # )
            #
            # if audio_result["status"] == "error":
            #     raise HTTPException(status_code=500, detail=audio_result["error"])

            # Update progress
            # await self.firebase_service.update_progress(
            #     collection_name=settings.PROJECTS_COLLECTION,
            #     doc_id=project_id,
            #     status="processing",
            #     progress=50,
            #     message="Audio extracted, starting transcription"
            # )
            
            # Step 2: Transcribe the audio
            logger.info("Starting audio transcription")
            # transcription = await transcribe_audio(
            #     file_path=audio_result["audio_path"],
            #     api_key=self.api_key,
            #     language=None,
            #     timestamp_granularities=["word", "segment"]
            # )

            # Clean the segments
            # transcription['segments'] = clean_transcript_segments(transcription['segments'])
            # logger.info(f"Cleaned transcription segments: {transcription['segments']}")
            #
            # # Process each segment with chat completion
            # processed_segments = await process_segments_with_assistant(
            #     segments=transcription['segments'],
            #     get_completion_fn=get_chat_completion,
            #     model=self.model,
            #     api_key=self.api_key
            # )
            # logger.info(f"Processed segments without AI effects and recommendations: {processed_segments}")
            #
            # # Add recommendations to segments
            # processed_segments = process_segments_with_recommendations(processed_segments)
            #
            # # Update transcription with processed segments
            # transcription['segments'] = processed_segments
            # logger.info(f"Processed segments with AI effects and recommendations: {processed_segments}")
            #
            # # Update progress
            # await self.firebase_service.update_progress(
            #     collection_name=settings.PROJECTS_COLLECTION,
            #     doc_id=project_id,
            #     status="processing",
            #     progress=70,
            #     message="Processing with AI assistant"
            # )

            processed_segments = data = [
   {
       'id': 0,
       'text': "imagine a 15-foot wave rushing through city streets but this wasn't water it",
       'start': 0.0,
       'end': 5.28000020980835,
       'duration': 5.28,
       'intent': 'story',
       'sentiment': 'neutral',
       'tone': ['urgent', 'emotional'],
       'pacing': 'fast',
       'hook_score': 'high',
       'entities': [{'type': 'products', 'keyword': 'molasses'}],
       'safe_keywords': ['disaster', 'city streets'],
       'sound_effect':'bubble_pop',
       'ai_image_prompt': 'An ominous 15-foot wave of thick, dark molasses surging through the narrow city streets, overwhelming the urban landscape, with buildings looming on either side',
       'recommendations': [
           {'asset': 'stock_video', 'layout': 'full_screen', 'score': 114.4, 'reasons': ['Full screen maximizes impact for high-engagement moments']},
           {'asset': 'stock_video', 'layout': 'full_screen', 'score': 112.4, 'reasons': ['Full screen maximizes impact for high-engagement moments']},
           {'asset': 'ai_image', 'layout': 'centered_square', 'score': 110.0, 'reasons': []}
       ]
   },
   {
       'id': 1,
       'text': 'was molasses January 15th a massive tank holding 2.3 millions of gallons of',
       'start': 5.28000020980835,
       'end': 12.0,
       'duration': 6.72,
       'intent': 'story',
       'sentiment': 'neutral',
       'tone': ['urgent'],
       'pacing': 'fast',
       'hook_score': 'high',
       'sound_effect': 'shine_ding',
       'entities': [
           {'type': 'products', 'keyword': 'molasses'},
           {'type': 'locations', 'keyword': 'Boston'}
       ],
       'safe_keywords': ['molasses disaster', 'tank collapse', 'Boston tragedy'],
       'ai_image_prompt': 'A massive tank, towering over Boston streets, on the verge of rupturing, with gallons of molasses about to unleash a sticky wave in an urban landscape',
       'recommendations': [
           {'asset': 'stock_video', 'layout': 'centered_square', 'score': 118.0, 'reasons': []},
           {'asset': 'stock_video', 'layout': 'full_screen', 'score': 112.4, 'reasons': ['Full screen maximizes impact for high-engagement moments']},
           {'asset': 'stock_video', 'layout': 'split_screen', 'score': 101.0, 'reasons': []}
       ]
   },
   {
       'id': 2,
       'text': 'molasses collapsed in Boston North End the sticky wave moved at 35 miles per',
       'start': 12.0,
       'end': 19.280000686645508,
       'duration': 7.28,
       'intent': 'fact',
       'sentiment': 'neutral',
       'tone': ['urgent'],
       'pacing': 'fast',
       'hook_score': 'high',
       'sound_effect': 'mouse_click',
       'entities': [
           {'type': 'locations', 'keyword': 'Boston'},
           {'type': 'products', 'keyword': 'molasses'}
       ],
       'safe_keywords': ['disaster', 'Boston North End', 'sticky wave'],
       'ai_image_prompt': 'A colossal wave of molasses surging through the Boston North End, overwhelming buildings with its sticky presence at a startling speed, evoking a sense of urgency and disaster',
       'recommendations': [
           {'asset': 'stock_video', 'layout': 'full_screen', 'score': 142.4, 'reasons': ['Full screen maximizes impact for high-engagement moments']},
           {'asset': 'stock_video', 'layout': 'split_screen', 'score': 119.0, 'reasons': []},
           {'asset': 'stock_video', 'layout': 'centered_square', 'score': 118.0, 'reasons': []}
       ]
   },
   {
       'id': 3,
       'text': 'hour crushing buildings lifting a train off its track and various things',
       'start': 19.280000686645508,
       'end': 26.1200008392334,
       'duration': 6.84,
       'intent': 'fact',
       'sentiment': 'neutral',
       'tone': ['urgent', 'emotional'],
       'pacing': 'moderate',
       'hook_score': 'medium',
       'sound_effect': 'flash_whoosh_swoosh',
       'entities': [
           {'type': 'products', 'keyword': 'train'},
           {'type': 'none', 'keyword': 'buildings'}
       ],
       'safe_keywords': ['molasses disaster', 'Boston catastrophe', 'cleanup efforts'],
       'ai_image_prompt': 'An enormous wave of molasses lifting a train off its track amidst destruction, with crushed buildings in the backdrop, chaotic atmosphere, early 20th-century Boston',
       'recommendations': [
           {'asset': 'ai_image', 'layout': 'full_screen', 'score': 103.0, 'reasons': []},
           {'asset': 'stock_video', 'layout': 'full_screen', 'score': 98.0, 'reasons': []},
           {'asset': 'ai_image', 'layout': 'full_screen', 'score': 89.0, 'reasons': []}
       ]
   },
   {
       'id': 4,
       'text': 'the cleanup took weeks people said you should smell molasses in Boston streets',
       'start': 26.1200008392334,
       'end': 32.959999084472656,
       'duration': 6.84,
       'intent': 'fact',
       'sentiment': 'neutral',
       'tone': ['casual'],
       'pacing': 'moderate',
       'hook_score': 'low',
       'sound_effect': 'shine_ding',
       'entities': [
           {'type': 'locations', 'keyword': 'Boston'},
           {'type': 'products', 'keyword': 'molasses'}
       ],
       'safe_keywords': ['cleanup', 'molasses smell', 'Boston streets'],
       'ai_image_prompt': 'People cleaning up Boston streets flooded with molasses, with a hint of molasses scent in the air and historic buildings in the background',
       'recommendations': [
           {'asset': 'stock_video', 'layout': 'split_screen', 'score': 89.80000000000001, 'reasons': []},
           {'asset': 'stock_photo', 'layout': 'split_screen', 'score': 84.4, 'reasons': []},
           {'asset': 'stock_video', 'layout': 'centered_square', 'score': 76.4, 'reasons': []}
       ]
   },
   {
       'id': 5,
       'text': 'for decades after today local joke that on hot summer day you can still catch a',
       'start': 32.959999084472656,
       'end': 39.2400016784668,
       'duration': 6.28,
       'intent': 'story',
       'sentiment': 'neutral',
       'tone': ['humorous'],
       'pacing': 'moderate',
       'hook_score': 'low',
       'sound_effect': 'mouse_click',
       'entities': [{'type': 'none', 'keyword': 'none'}],
       'safe_keywords': ['local joke', 'hot summer day'],
       'ai_image_prompt': 'A whimsical depiction of Boston locals laughing on a hot summer day with an ethereal aroma of molasses in the air, reminiscent of the Great Molasses Flood event',
       'recommendations': [
           {'asset': 'stock_photo', 'layout': 'centered_square', 'score': 81.2, 'reasons': []},
           {'asset': 'original_clip', 'layout': 'centered_square', 'score': 67.6, 'reasons': []},
           {'asset': 'stock_photo', 'layout': 'centered_square', 'score': 58.0, 'reasons': []}
       ]
   },
   {
       'id': 6,
       'text': 'whiff of sweetness in this year',
       'start': 39.2400016784668,
       'end': 43.31999969482422,
       'duration': 4.08,
       'intent': 'story',
       'sentiment': 'neutral',
       'tone': ['emotional', 'casual'],
       'pacing': 'moderate',
       'hook_score': 'low',
       'entities': [{'type': 'none', 'keyword': 'none'}],
       'safe_keywords': ['sweetness', 'local joke'],
       'sound_effect': 'flash_whoosh_swoosh',
       'ai_image_prompt': 'An intangible scent of molasses wafting through the summer air in Boston, evoking memories of an old local legend, with people smiling subtly as they recognize the familiar aroma',
       'recommendations': [
           {'asset': 'stock_photo', 'layout': 'centered_square', 'score': 74.0, 'reasons': []},
           {'asset': 'original_clip', 'layout': 'split_screen', 'score': 66.4, 'reasons': []},
           {'asset': 'ai_image', 'layout': 'full_screen', 'score': 62.0, 'reasons': []}
       ]
   }
]

            # Step 4: Process video with effects
            video_result = await self.video_processor.process_video_effects(
                video_filename=input_filename,
                output_path=output_path,
                segments=processed_segments
            )

            if video_result["status"] == "error":
                raise HTTPException(status_code=500, detail=video_result["error"])

            # Clean up audio files
            # await self.audio_service.clean_temp_files(audio_result["audio_path"])

            # Upload processed file
            output_storage_path = f"user_files/{user_id}/{output_filename}"
            output_file_path = str(output_path)
            
            # upload_result = await self.storage_service.upload_file(
            #     file_path=output_file_path,
            #     destination_path=output_storage_path
            # )
            #
            # if upload_result["status"] == "error":
            #     raise HTTPException(status_code=500, detail=upload_result["error"])

            # # Cleanup local files
            # cleanup_results = {
            #     "input": await self.storage_service.delete_local_file(video_path),
            #     "output": await self.storage_service.delete_local_file(output_path)
            # }

            # Update project document
            update_result = await self.firebase_service.update_doc(
                collection_name=settings.PROJECTS_COLLECTION,
                doc_id=project_id,
                data={
                    'outputFileName': output_filename,
                    'outputStoragePath': output_storage_path,
                    'status': 'completed',
                    'progress': 100,
                    'updatedAt': firestore.SERVER_TIMESTAMP
                }
            )

            return {
                "status": "success",
                "project": project_data,
                # "download": download_result,
                "process": video_result,
                # "upload": upload_result,
                # "cleanup": cleanup_results,
                "output_filename": output_filename,
                "output_storage_path": output_storage_path,
                "update_result": update_result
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
