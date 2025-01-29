import uvicorn
import logging
from app import create_app
from app.utils.config import settings  # Updated import path
from app.utils.logger import get_logger  # Updated import path

# Configure root logger for uvicorn
logging.basicConfig(level=settings.LOG_LEVEL)

app = create_app()
logger = get_logger(__name__, level=settings.LOG_LEVEL)

if __name__ == "__main__":
    logger.debug("Starting application in debug mode")
    uvicorn.run(
        "run:app", 
        host="0.0.0.0", 
        port=5000, 
        reload=True,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True,
        use_colors=True
    )

