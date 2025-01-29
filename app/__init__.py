from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.utils.config import settings
from app.api.v1.api import api_router
from app.utils.logger import get_logger

logger = get_logger(__name__, level=settings.LOG_LEVEL)

def create_app() -> FastAPI:
    logger.info("Initializing FastAPI application")
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json"
    )
    
    # Add CORS middleware
    logger.debug("Configuring CORS middleware")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    logger.debug("Including API routers")
    app.include_router(api_router, prefix=settings.API_V1_STR)
    
    logger.info("FastAPI application initialized successfully")
    return app