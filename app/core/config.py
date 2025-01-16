from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "FastAPI App"
    PROJECT_VERSION: str = "1.0.0"
    FIREBASE_CREDENTIALS_PATH: str = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), 
        "credentials", 
        "serviceAccountKey.json"
    )
    FIREBASE_STORAGE_BUCKET: str = "easyto-video.firebasestorage.app"
    FIREBASE_DATABASE_ID: str = "easyto-video"
    DATABASE_URL: str = ""
    
    model_config = {
        "env_file": ".env"
    }

settings = Settings()
