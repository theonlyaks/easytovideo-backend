from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict
from pydantic import BaseModel, constr
from app.utils.logger import get_logger
from app.core.whisper_transcribe import WhisperTranscriber

router = APIRouter()
logger = get_logger(__name__)
transcriber = WhisperTranscriber()

class TranscribeRequest(BaseModel):
    projectId: constr(min_length=1, strip_whitespace=True)

    class Config:
        json_schema_extra = {
            "example": {
                "projectId": "EeBrwx88TSdDfI4lanwP"
            }
        }

@router.post("/transcribe")
async def transcribe_video(request: TranscribeRequest,background_tasks: BackgroundTasks) -> Dict:
    try:

        background_tasks.add_task(transcriber.process, request.projectId)

        return {
            "status": "success",
            "message": "Process initiated",
            "projectId": request.projectId
        }


        # result = await transcriber.process(request.projectId)
        # return {
        #     "status": "success",
        #     "data": result,
        #     "projectId": request.projectId
        # }
    except Exception as e:
        logger.error(f"Failed to transcribe video: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
