from typing import Optional, Literal, Dict, Any, List
from openai import AsyncOpenAI
from pathlib import Path
from app.utils.language_constants import get_whisper_language_name
from app.utils.logger import get_logger

logger = get_logger(__name__)

async def transcribe_audio(
    file_path: str | Path,
    api_key: str,
    model: Literal["whisper-1"] = "whisper-1",
    language: Optional[str] = None,
    prompt: Optional[str] = None,
    timestamp_granularities: Optional[List[Literal["segment","word"]]] = None,
    temperature: float = 0,
) -> Dict[str, Any]:
   
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    # Initialize async client
    client = AsyncOpenAI(api_key=api_key)
    
    with open(file_path, 'rb') as audio_file:
        # Always use verbose_json when timestamps are requested
        response_format = "verbose_json" if timestamp_granularities else "json"
        
        transcription_params = {
            "model": model,
            "response_format": response_format,
            "temperature": temperature
        }

        if language:
            # Ensure we're using ISO-639-1 language code, not the full name
            # OpenAI API requires ISO-639-1 format like "en", "fr", not "english", "french"
            if len(language) > 2:
                # If we got a full language name, just use the code directly
                logger.info(f"Converting language name '{language}' to ISO code for API compatibility")
                # No conversion needed, use language code directly as provided in subtitleProperties
                # Don't use the mapping in this case
                language = language.split('_')[0] if '_' in language else language[:2].lower()
            
            logger.info(f"Using language code for whisper API: '{language}'")
            transcription_params["language"] = language
                
        if prompt:
            transcription_params["prompt"] = prompt
            
        if timestamp_granularities:
            transcription_params["timestamp_granularities"] = timestamp_granularities

        response = await client.audio.transcriptions.create(
            file=audio_file,
            **transcription_params
        )
        
        return response.model_dump()
