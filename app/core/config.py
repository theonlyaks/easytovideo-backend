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
    
    class Config:
        env_file = ".env"
        extra = "allow"  # This allows extra fields from env file

settings = Settings()
