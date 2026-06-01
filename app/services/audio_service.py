from typing import Dict, Optional
from pathlib import Path
from moviepy import VideoFileClip
from app.utils.config import settings
from app.utils.logger import get_logger
from pydub import AudioSegment
from pydub.effects import normalize

logger = get_logger(__name__)

class AudioService:
    def __init__(self):
        self.output_dir = Path(settings.TEMP_AUDIO_DIR)
        self._ensure_output_dir()

    def _ensure_output_dir(self):
        """Ensure output directory exists"""
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def process_audio_with_pydub(
            self,
            input_path: str | Path,
            output_path: Optional[str | Path] = None,
            gain_db: int = 6  # Default to +6 dB
    ) -> str:
        try:
            input_path = Path(input_path)
            audio = AudioSegment.from_file(input_path)

            # Apply enhancements
            audio = audio.set_channels(1)
            audio = normalize(audio)
            audio = audio.set_frame_rate(16000)
            audio += gain_db  # Increase volume

            if not output_path:
                output_path = input_path.with_name(f"{input_path.stem}_processed.wav")
            else:
                output_path = Path(output_path)

            audio.export(output_path, format="wav")
            logger.info(f"Processed audio saved to: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to process audio with pydub: {e}")
            raise e

    async def extract_audio(
        self,
        video_path: str | Path,
        output_filename: Optional[str] = None,
        audio_codec: str = "mp3",
    ) -> Dict:
        """
        Extract audio from video file and save to local storage
        
        Args:
            video_path: Path to video file
            output_filename: Optional custom filename for output
            audio_codec: Audio codec to use (default: mp3)
            
        Returns:
            Dict containing status and output path
        """
        try:
            video_path = Path(video_path)
            if not video_path.exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")

            # Generate output filename if not provided
            if not output_filename:
                output_filename = f"{video_path.stem}_audio.{audio_codec}"
            
            output_path = self.output_dir / output_filename
            
            logger.info(f"Extracting audio from: {video_path}")
            video = VideoFileClip(str(video_path))
            audio = video.audio
            
            # Extract audio
            audio.write_audiofile(
                str(output_path),
                codec=audio_codec,
                logger=None  # Disable moviepy's printing
            )
            # processed_path = self.process_audio_with_pydub(output_path)

            # Clean up
            audio.close()
            video.close()
            
            logger.info(f"Audio extracted successfully to: {output_path}")
            return {
                "status": "success",
                "audio_path": str(output_path),
                "error": None
            }

        except Exception as e:
            logger.error(f"Audio extraction failed: {str(e)}")
            return {
                "status": "error",
                "audio_path": None,
                "error": str(e)
            }

    async def clean_temp_files(self, file_path: Optional[str | Path] = None):
        """
        Clean up temporary audio files
        If file_path is provided, removes specific file, otherwise cleans entire directory
        """
        try:
            if file_path:
                path = Path(file_path)
                if path.exists():
                    path.unlink()
                    logger.info(f"Removed temporary file: {path}")
            else:
                for file in self.output_dir.glob("*"):
                    file.unlink()
                logger.info("Cleaned all temporary audio files")
                
        except Exception as e:
            logger.error(f"Error cleaning temporary files: {str(e)}")
