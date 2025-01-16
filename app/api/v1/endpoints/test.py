from fastapi import APIRouter, HTTPException
from typing import Dict

router = APIRouter()

@router.get("/")  # Changed from "/test" since we'll use prefix in api.py
async def test_route() -> Dict:
    try:
        return {
            "status": "success",
            "message": "Server is running"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
