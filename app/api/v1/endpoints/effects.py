from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict
from pydantic import BaseModel, constr
from app.utils.logger import get_logger
from app.core.effects_ai import EffectsAI

router = APIRouter()
logger = get_logger(__name__)
ai_service = EffectsAI()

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
            "message": "Process initiated",
            "projectId": request.projectId
        }
        
    except Exception as e:
        logger.error(f"Failed to initiate process: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))