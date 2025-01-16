from fastapi import FastAPI, status
from pydantic import BaseModel
from app.schemas.status import StatusResponse
from app.services.firebase_service import FirebaseService
from app.schemas.viral import ViralProcessResponse
app = FastAPI()

class StatusResponse(BaseModel):
    message: str
    status: str

@app.get("/test",
            response_model=ViralProcessResponse,
            status_code=status.HTTP_200_OK)
async def test_server():
    """
    Check if the server is running.

    Returns:
        StatusResponse: A JSON object containing server status message
    """
    doc_id, created_at = FirebaseService.create_test_document()  # Removed await
    return ViralProcessResponse(
        doc_id=doc_id,
        created_at=created_at
    )