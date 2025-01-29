from fastapi import APIRouter, HTTPException
from typing import Dict, Optional
from pydantic import BaseModel, constr
from app.utils.logger import get_logger
from app.core.audio_ai import AudioAI
from fastapi.responses import StreamingResponse
from io import BytesIO

router = APIRouter()
logger = get_logger(__name__)
audio_ai = AudioAI()

class TTSRequest(BaseModel):
    text: constr(min_length=1, strip_whitespace=True)
    voiceId: str = "gHu9GtaHOXcSqFTK06ux"
    modelId: str = "eleven_turbo_v2_5"

    class Config:
        json_schema_extra = {
            "example": {
                "text": "Hello world",
                "voiceId": "gHu9GtaHOXcSqFTK06ux",
                "modelId": "eleven_turbo_v2_5"
            }
        }

class SFXRequest(BaseModel):
    text: constr(min_length=1, strip_whitespace=True)
    isAutoDuration: bool = False
    duration: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "text": "explosion",
                "isAutoDuration": False,
                "duration": 2.5
            }
        }

@router.post("/generate-tts")
async def generate_tts(request: TTSRequest) -> StreamingResponse:
    result = await audio_ai.generate_tts(
        text=request.text,
        voice_id=request.voiceId,
        model_id=request.modelId
    )
    
    return StreamingResponse(
        result["audio_buffer"],
        media_type=result["media_type"],
        headers={"Content-Disposition": f"attachment; filename={result['filename']}"}
    )

@router.post("/generate-sfx")
async def generate_sfx(request: SFXRequest) -> StreamingResponse:
    result = await audio_ai.generate_sfx(
        text=request.text,
        is_auto_duration=request.isAutoDuration,
        duration=request.duration
    )
    
    return StreamingResponse(
        result["audio_buffer"],
        media_type=result["media_type"],
        headers={"Content-Disposition": f"attachment; filename={result['filename']}"}
    )
