from typing import Dict, Any, Optional, Union, List
from pathlib import Path
from io import BytesIO
import os
from elevenlabs.client import ElevenLabs
from app.utils.logger import get_logger
from app.utils.config import settings

logger = get_logger(__name__)

async def transcribe_audio_with_scribe(
    file_path: Union[str, Path],
    model_id: str = "scribe_v1",
    tag_audio_events: bool = True,
    language_code: Optional[str] = None,
    diarize: bool = True,
    filter_spaces: bool = False
) -> Dict[str, Any]:
    """
    Transcribe audio using ElevenLabs Scribe API
    
    Args:
        file_path: Path to the audio file
        model_id: Model to use for transcription
        tag_audio_events: Whether to tag audio events like laughter, applause, etc.
        language_code: Language of the audio file in ISO 639-3 format (e.g., 'eng' for English)
        diarize: Whether to annotate who is speaking
        filter_spaces: Whether to filter out space elements from words list
    
    Returns:
        Transcription data in a format compatible with whisper transcription
    """
    try:
        file_path = Path(file_path)
        if not file_path.exists():
            logger.error(f"Audio file not found: {file_path}")
            raise FileNotFoundError(f"Audio file not found: {file_path}")
        
        # Initialize ElevenLabs client
        api_key = settings.ELEVEN_LABS_API_KEY
        if not api_key:
            logger.error("ELEVENLABS_API_KEY not found in environment variables")
            raise ValueError("ELEVENLABS_API_KEY not found in environment variables")
            
        client = ElevenLabs(api_key=api_key)
        
        # Read the audio file
        with open(file_path, 'rb') as audio_file:
            audio_data = BytesIO(audio_file.read())
            
            # Make the transcription request
            transcription_params = {
                "file": audio_data,
                "model_id": model_id,
                "tag_audio_events": tag_audio_events,
                "diarize": diarize
            }
            
            # Only add language_code if it's provided
            if language_code:
                logger.info(f"Using ElevenLabs language code: {language_code}")
                transcription_params["language_code"] = language_code
            
            transcription = client.speech_to_text.convert(**transcription_params)
        
        # Transform response to match whisper format for compatibility
        result = {
            "text": transcription.text,
            "segments": []
        }
                
        # Also handle top-level words if available (depending on API response structure)
        if hasattr(transcription, 'words') and transcription.words:
            filtered_words = []
            for word in transcription.words:
                # Only include elements where type is "word" if filter_spaces is True
                if filter_spaces and getattr(word, 'type', 'word') != 'word':
                    continue
                filtered_words.append({
                    "word": word.text,
                    "start": word.start,
                    "end": word.end,
                    "speaker": getattr(word, 'speaker_id', None),
                    "type": getattr(word, 'type', 'word')
                })
            
            result["words"] = filtered_words
        
        logger.info(f"Successfully transcribed audio using ElevenLabs Scribe (filter_spaces={filter_spaces})")
        return result
        
    except Exception as e:
        logger.error(f"Error using ElevenLabs Scribe: {str(e)}")
        raise
