from fastapi import FastAPI
from app.core.config import settings
from app.routes import health, viral

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

app.include_router(health.router, prefix=settings.API_V1_STR)
app.include_router(viral.router, prefix=settings.API_V1_STR)