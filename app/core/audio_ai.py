from typing import Dict, Any
from fastapi import HTTPException
from app.utils.logger import get_logger
from app.services.audio_ai_service import AudioAIService
from io import BytesIO

logger = get_logger(__name__)

class AudioAI:
    def __init__(self):
        self.audio_service = AudioAIService()

    async def generate_tts(self, text: str, voice_id: str, model_id: str) -> Dict[str, Any]:
        """Process TTS generation request"""
        try:
            audio_data = await self.audio_service.generate_tts(
                text=text,
                voice_id=voice_id,
                model_id=model_id
            )
            
            audio_buffer = BytesIO(audio_data)
            audio_buffer.seek(0)
            
            return {
                "status": "success",
                "audio_buffer": audio_buffer,
                "filename": "audio.mp3",
                "media_type": "audio/mpeg"
            }
            
        except Exception as e:
            logger.error(f"Failed to generate TTS: {str(e)}")
            raise HTTPException(status_code=500, detail=str(e))

    async def generate_sfx(self, text: str, is_auto_duration: bool = False, duration: float = None) -> Dict[str, Any]:
        """Process SFX generation request"""
        try:
            duration_args = {}
            if not is_auto_duration and duration is not None:
                duration_args['duration_seconds'] = duration

            audio_data = await self.audio_service.generate_sfx(
                text=text,
                **duration_args
            )
            
            audio_buffer = BytesIO(audio_data)
            audio_buffer.seek(0)
            
            return {
                "status": "success",
                "audio_buffer": audio_buffer,
                "filename": "sound_effect.mp3",
                "media_type": "audio/mpeg"
            }
            
        except Exception as e:
            logger.error(f"Failed to generate SFX: {str(e)}")
            raise HTTPException(status_code=500, detail=str(e))
