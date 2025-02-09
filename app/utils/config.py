from pydantic_settings import BaseSettings
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "FastAPI App"
    VERSION: str = "1.0.0"
    
    # Volume path configuration
    VOLUME_PATH: str | None = os.getenv("VOLUME_PATH")
    
    # Keep original Firebase credentials path
    FIREBASE_CREDENTIALS_PATH: str = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), 
        "credentials", 
        "serviceAccountKey.json"
    )
    
    @property
    def _base_path(self) -> str:
        if self.VOLUME_PATH:
            return self.VOLUME_PATH
        return os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    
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
    
    @property
    def DOWNLOADS_DIR(self) -> str:
        return os.path.join(self._base_path, "downloads")
    
    @property
    def OUTPUT_DIR(self) -> str:
        return os.path.join(self._base_path, "output")
    
    @property
    def TEMP_DIR(self) -> str:
        return os.path.join(self._base_path, "temp")
    
    @property
    def TEMP_AUDIO_DIR(self) -> str:
        return os.path.join(self.TEMP_DIR, "audio")
    
    # Changed from property to regular attribute
    PROJECT_ROOT: str = ""
    
    def model_post_init(self, *args, **kwargs) -> None:
        super().model_post_init(*args, **kwargs)
        # Set PROJECT_ROOT after initialization
        self.PROJECT_ROOT = self._base_path
        # Create necessary directories
        for directory in [self.DOWNLOADS_DIR, self.OUTPUT_DIR, 
                         self.TEMP_AUDIO_DIR]:
            os.makedirs(directory, exist_ok=True)
    
    PROJECTS_COLLECTION: str = "projects"
    
    class Config:
        env_file = ".env"
        extra = "allow"  # This allows extra fields from env file

settings = Settings()