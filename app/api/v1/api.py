from fastapi import APIRouter
from app.api.v1.endpoints import health, test, effects, audio_ai, whisper_transcribe, subtitle_ai

api_router = APIRouter()

api_router.include_router(
    health.router,
    prefix="/health",
    tags=["health"]
)

api_router.include_router(
    test.router,
    prefix="/test",
    tags=["test"]
)

api_router.include_router(
    effects.router,
    prefix="/effects",
    tags=["effects"]
)

api_router.include_router(
    audio_ai.router,
    prefix="/audio_ai",
    tags=["audio_ai"]
)

api_router.include_router(
    whisper_transcribe.router,
    prefix="/whisper",
    tags=["whisper"]
)

api_router.include_router(
    subtitle_ai.router,
    prefix="/subtitle",
    tags=["subtitle"]
)


