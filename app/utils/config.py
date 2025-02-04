from pydantic_settings import BaseSettings
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "FastAPI App"
    VERSION: str = "1.0.0"
    FIREBASE_CREDENTIALS_PATH: str = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), 
        "credentials", 
        "serviceAccountKey.json"
    )
    FIREBASE_STORAGE_BUCKET: str = "easyto-video.firebasestorage.app"
    FIREBASE_DATABASE_ID: str = "easyto-video"
    DATABASE_URL: str = ""
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
    LOG_LEVEL: str = "INFO"  # Changed from "INFO" to "DEBUG"
    LOG_FILE: str | None = None  # Changed to None to disable file logging by default
    API_KEY: str | None = os.getenv("OPENAI_API_KEY") # Added API key configuration
    OPENAI_ASSISTANT_ID: str = os.getenv("OPENAI_ASSISTANT_VIDEO_EFFECTS_SUGGESTOR")
    OPENAI_ASSISTANT_VIDEO_EFFECTS_SUGGESTOR: str = os.getenv("OPENAI_ASSISTANT_VIDEO_EFFECTS_SUGGESTOR")
    OPENAI_ASSISTANT_SEGMENT_ANALYSER: str = os.getenv("OPENAI_ASSISTANT_SEGMENT_ANALYSER")

    ELEVEN_LABS_API_KEY: str = os.getenv("ELEVEN_LABS_API_KEY")
    DOWNLOADS_DIR: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
        "downloads"
    )
    OUTPUT_DIR: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
        "output"
    )
    PROJECT_ROOT: str = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    PROJECTS_COLLECTION: str = "projects"
    
    class Config:
        env_file = ".env"
        extra = "allow"  # This allows extra fields from env file

settings = Settings()