from typing import Dict, Optional, Any
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs
from app.utils.logger import get_logger
from app.utils.config import settings

logger = get_logger(__name__)

class AudioAIService:
    def __init__(self):
        if not settings.ELEVEN_LABS_API_KEY:
            raise ValueError("ELEVEN_LABS_API_KEY not set in environment variables")
            
        self.client = ElevenLabs(api_key=settings.ELEVEN_LABS_API_KEY)

    async def generate_tts(
        self,
        text: str,
        voice_id: str = "gHu9GtaHOXcSqFTK06ux",
        model_id: str = "eleven_turbo_v2_5"
    ) -> bytes:
        """Generate text-to-speech audio using Eleven Labs API"""
        try:
            response = self.client.text_to_speech.convert(
                voice_id=voice_id,
                output_format="mp3_22050_32",
                text=text,
                model_id=model_id,
                voice_settings=VoiceSettings(
                    stability=0.5,
                    similarity_boost=0.5,
                    style=0.0,
                    use_speaker_boost=True,
                ),
            )
            
            return b''.join(chunk for chunk in response if chunk)

        except Exception as e:
            logger.error(f"TTS generation failed: {str(e)}")
            raise

    async def generate_sfx(
        self,
        text: str,
        duration_seconds: Optional[float] = None,
        prompt_influence: float = 0.3
    ) -> bytes:
        """Generate sound effects using AI"""
        try:
            params = {
                "text": text,
                "prompt_influence": prompt_influence
            }

            if duration_seconds is not None:
                params["duration_seconds"] = duration_seconds

            response = self.client.text_to_sound_effects.convert(**params)
            return b''.join(chunk for chunk in response if chunk)

        except Exception as e:
            logger.error(f"SFX generation failed: {str(e)}")
            raise
