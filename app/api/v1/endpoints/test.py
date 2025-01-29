from fastapi import APIRouter, HTTPException
from typing import Dict, Literal
from pydantic import BaseModel
from app.utils.logger import get_logger
from app.utils.config import settings
from app.core.effects_ai import EffectsAI

router = APIRouter()
logger = get_logger(__name__)
ai_service = EffectsAI()

class VideoTranscriptionRequest(BaseModel):
    filename: str  # Just the filename, not full path
    language: str | None = None

@router.post("/process")
async def process_request(request: VideoTranscriptionRequest) -> Dict:
    try:
        return await ai_service.process(
            filename=request.filename,
            language=request.language
        )
    except Exception as e:
        logger.error(f"Processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/")
async def test_route() -> Dict:
    try:
        logger.info("Processing test route request")
        response = {
            "status": "success",
            "message": "Server is running "
        }
        logger.debug(f"Test route response: {response}")
        return response
    except Exception as e:
        logger.error(f"Error in test route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
