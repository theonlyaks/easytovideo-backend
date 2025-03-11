from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict
from pydantic import BaseModel, constr
from app.utils.logger import get_logger
from app.core.subtitle_ai import SubtitleAI  # Change import

router = APIRouter()
logger = get_logger(__name__)
ai_service = SubtitleAI()  # Change service initialization


class ProjectRequest(BaseModel):
    projectId: constr(min_length=1, strip_whitespace=True)

    class Config:
        json_schema_extra = {
            "example": {
                "projectId": "EeBrwx88TSdDfI4lanwP"
            }
        }


@router.post("/process")
async def process_request(request: ProjectRequest, background_tasks: BackgroundTasks) -> Dict:
    try:
        # Add processing to background tasks and return immediately
        background_tasks.add_task(ai_service.process, request.projectId)

        return {
            "status": "success",
            "message": "Subtitle process initiated",
            "projectId": request.projectId
        }

    except Exception as e:
        logger.error(f"Failed to initiate subtitle process: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))