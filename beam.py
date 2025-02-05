import asyncio
import os
from typing import Dict, Any
from pathlib import Path

from etv_video_editor.core.photo_gen import GeneratorManager, DalleGenerator

from app.utils.config import settings
from app.utils.logger import get_logger
# Update video editor imports
from etv_video_editor.core.video_processor import VideoProcessor
from etv_video_editor.core.timeline import Timeline
from etv_video_editor.core.audio.audio_manager import AudioManager
from etv_video_editor.core.effects.video_clip_effect import VideoClipEffect
from etv_video_editor.core.effects.photo_overlay_effect import PhotoOverlayEffect
from etv_video_editor.core.effects.screen_shake_effect import ScreenShakeEffect
from etv_video_editor.core.effects.slide_up_overlay import SlideUpOverlay
from etv_video_editor.core.icons.manager import IconManager
from etv_video_editor.core.icons.providers.iconfinder import IconFinderProvider
from datetime import datetime
from etv_video_editor.core.photos.manager import PhotoManager
from etv_video_editor.core.photos.providers.pexels import PexelsPhotoProvider
from etv_video_editor.core.effects.animated_image_overlay import AnimatedImageOverlay
from etv_video_editor.core.effects.video_overlay_effect import VideoOverlayEffect
from etv_video_editor.core.footage.manager import FootageManager
from etv_video_editor.core.footage.pexels import PexelsProvider

logger = get_logger(__name__)


class VideoProcessorService:
    def __init__(self):
        self.project_root = Path(settings.PROJECT_ROOT)
        self.assets_dir = self.project_root / "assets"
        self.output_dir = self.project_root / "output"
        self.download_dir = self.project_root / "downloads"
        self.temp_dir = self.project_root / "temp"

        # Create directories if they don't exist
        self.assets_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)

        self.icon_manager = IconManager()
        self.icon_manager.add_provider("iconfinder",
                                       IconFinderProvider(
                                           api_key="Mbp9h2KoxKaszkG1xFUMGq7qo52G0W817yEA9hCnbuqFiC5uWkHkJwvQA2yDIjpY"))

        self.photo_manager = PhotoManager()
        self.pexels_provider = PexelsPhotoProvider(api_key='bxlmmXqonVXEyyS3xXQnOkz0PFhquLSztmVZTbUDIIpo6rsfUO8jV9z6')
        self.photo_manager.add_provider("pexels", self.pexels_provider)

        self.footage_manager = FootageManager()
        self.pexels_provider = PexelsProvider(
            api_key="bxlmmXqonVXEyyS3xXQnOkz0PFhquLSztmVZTbUDIIpo6rsfUO8jV9z6")
        self.footage_manager.add_provider("pexels", self.pexels_provider)

        OPENAI_API_KEY = "<YOUR_OPENAI_API_KEY>"

        self.gen_manager = GeneratorManager()
        self.dalle_gen = DalleGenerator(api_key=OPENAI_API_KEY)
        self.gen_manager.add_generator("dalle", self.dalle_gen)
        # Ensure all directories exist
        for directory in [self.assets_dir, self.output_dir, self.download_dir, self.temp_dir]:
            directory.mkdir(exist_ok=True)
            logger.debug(f"Directory status - {directory}: {directory.exists()}")

    def _validate_file(self, file_path: Path, file_type: str = "file") -> bool:
        exists = file_path.exists()
        logger.debug(f"Validating {file_type} - Path: {file_path}, Exists: {exists}")
        return exists

    def _generate_icon_filename(self, query: str) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"{timestamp}_{query}.png"

    async def _download_icon(self, keyword: str) -> str:
        icon_filename = self._generate_icon_filename(keyword)
        icon_path = await self.icon_manager.get_icon(
            query=keyword,
            filepath=str(self.download_dir / icon_filename)
        )
        return icon_path

    async def _download_stock_photo(self, keyword: str) -> str:
        photo_path = await self.photo_manager.get_photo(
            query=keyword,
            provider="pexels",
            orientation="vertical",
        )
        return photo_path

    async def _download_gen_photo(self, keyword: str) -> str:
        photo_path = await self.gen_manager.get_image(
            prompt=keyword,
            provider="dalle",
            size="1024x1792",
            quality="standard"
        )

        return photo_path

    async def _download_stock_video(self, keyword: str) -> str:
        video_path = await self.footage_manager.get_video(
            query=keyword,
            orientation="portrait",
            size="small"
        )
        return video_path

    async def process_video_effects(
            self,
            video_filename: str,
            output_path: str,
            effects_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        try:
            video_path = self.download_dir / video_filename
            if not video_path.exists():
                logger.error(f"Video file not found: {video_filename}")
                return {
                    "status": "error",
                    "error": f"Video file not found: {video_filename}"
                }

            logger.info(f"Video file not found: {effects_json}")

            # Validate effects_json structure
            if not isinstance(effects_json, dict):
                logger.error(f"Invalid effects_json format: {type(effects_json)}")
                return {
                    "status": "error",
                    "error": "Invalid effects JSON format"
                }

            try:
                # Initialize components
                logger.info("Initializing video processor components")
                video_proc = VideoProcessor(str(video_path))
                timeline = Timeline()
                timeline.set_fps(video_proc.fps)

                # Fix: Initialize AudioManager with temp_dir
                audio_manager = AudioManager(temp_dir=str(self.temp_dir))  # Convert Path to string

                # Fix: Extract audio before processing effects
                if effects_json.get("extract_original_audio", False):
                    logger.info("Extracting original audio")
                    audio_manager.extract_audio_from_video(str(video_path))

                # Process layers
                logger.info("Processing video layers")
                layer_map = {}
                layers = effects_json.get("layers", [{"name": "main_layer"}])
                for i, layer_config in enumerate(layers):
                    layer = timeline.add_layer(layer_config["name"])
                    layer_map[layer_config["name"]] = i
                    if "visible" in layer_config:
                        layer.visible = layer_config["visible"]
                    if "opacity" in layer_config:
                        layer.opacity = layer_config["opacity"]

                # Process audio effects with validation
                for audio in effects_json.get("audio_effects", []):
                    audio_path = self.assets_dir / audio["file"]
                    logger.debug(f"Processing audio file: {audio_path}")

                    if not self._validate_file(audio_path, "audio"):
                        logger.error(f"Audio file not found: {audio_path}")
                        continue  # Skip this audio file but continue processing

                    logger.info(f"Adding audio effect: {audio_path}")
                    audio_manager.add_audio(
                        str(audio_path),  # Convert Path to string
                        start_time=audio["start_time"],
                        duration=audio.get("duration")
                    )

                # Process visual effects
                logger.info("Processing visual effects")
                for effect in effects_json.get("visual_effects", []):
                    effect_type = effect.get("type")
                    logger.info(f"Applying effect: {effect_type}")
                    layer_name = effect.get("layer", "main_layer")
                    layer_index = layer_map.get(layer_name, 0)

                    if effect["type"] == "screen_shake":
                        shake_effect = ScreenShakeEffect(
                            intensity=effect.get("intensity", 10)
                        )
                        timeline.add_effect(
                            layer_index,
                            shake_effect,
                            start_time=effect["start_time"],
                            duration=effect["duration"]
                        )
                    elif effect["type"] == "SlideUpOverlay":
                        keyword = effect.get("keyword", "joke")

                        logger.info(f"Adding SlideUpOverlay: {keyword}")

                        icon_path = await self._download_icon(keyword)

                        if icon_path:  # Add check for successful icon download
                            slide_effect = SlideUpOverlay(icon_path)
                            slide_effect.parameters.update({
                                'start_time': effect["start_time"],
                                'duration': effect["duration"],
                                'animation_duration': 0.1,
                                'width_percentage': 0.45
                            })
                            timeline.add_effect(layer_index, slide_effect,
                                                start_time=effect["start_time"],
                                                duration=effect["duration"])

                            logger.info(f"Adding bubble pop sound at {effect["start_time"]}")
                            audio_manager.add_audio(
                                str(self.assets_dir / "bubble-pop.mp3"),
                                start_time=effect["start_time"],
                                duration=1  # Short duration for pop sound
                            )

                            logger.info(f"Added: {keyword}")

                    elif effect["type"] == "AnimatedImageOverlay":
                        try:
                            # Debug print
                            keyword = effect.get("keyword", "joke")

                            print(f"Attempting to get photo for keyword: {effect['keyword']}")
                            photo_path = await self._download_stock_photo(keyword)
                            # Get photo with explicit provider

                            print(f"Downloaded photo path: {photo_path}")

                            if photo_path and os.path.exists(photo_path):  # Verify file exists
                                animated_overlay = AnimatedImageOverlay(photo_path)
                                animated_overlay.parameters.update({
                                    'start_time': effect["start_time"],
                                    'duration': effect["duration"],
                                    'zoom_range': 0.15,
                                    'zoom_speed': 1.0
                                })
                                timeline.add_effect(layer_index, animated_overlay,
                                                    start_time=effect["start_time"],
                                                    duration=effect["duration"])
                            else:
                                print(f"Failed to get valid photo path for {effect['keyword']}")

                        except Exception as e:
                            print(f"Error in AnimatedImageOverlay effect: {str(e)}")

                    elif effect["type"] == "AnimatedGenerativeImageOverlay":
                        try:
                            # Debug print
                            print(f"Attempting to get photo for keyword: {effect['keyword']}")
                            keyword = effect.get("keyword", "joke")

                            # Ensure the provider is properly initialized before each use
                            photo_path = await self._download_gen_photo(keyword)

                            if photo_path and os.path.exists(photo_path):  # Verify file exists
                                animated_overlay = AnimatedImageOverlay(photo_path)
                                animated_overlay.parameters.update({
                                    'start_time': effect["start_time"],
                                    'duration': effect["duration"],
                                    'zoom_range': 0.15,
                                    'zoom_speed': 1.0
                                })
                                timeline.add_effect(layer_index, animated_overlay,
                                                    start_time=effect["start_time"],
                                                    duration=effect["duration"])
                            else:
                                print(f"Failed to get valid photo path for {effect['keyword']}")

                        except Exception as e:
                            print(f"Error in AnimatedImageOverlay effect: {str(e)}")

                    elif effect["type"] == "VideoOverlayEffect":
                        try:
                            # Debug print
                            print(f"Attempting to get photo for keyword: {effect['keyword']}")

                            keyword = effect.get("keyword", "joke")

                            print(f"Attempting to get photo for keyword: {effect['keyword']}")
                            video_path = await self._download_stock_video(keyword)

                            print(f"Downloaded photo path: {video_path}")

                            if video_path and os.path.exists(video_path):  # Verify file exists

                                video_overlay_effect = VideoOverlayEffect(video_path, start_time=effect["start_time"],
                                                                          duration=effect["duration"])

                                timeline.add_effect(layer_index, video_overlay_effect,
                                                    start_time=effect["start_time"],
                                                    duration=effect["duration"])
                            else:
                                print(f"Failed to get valid photo path for {effect['keyword']}")

                        except Exception as e:
                            print(f"Error in AnimatedImageOverlay effect: {str(e)}")

                    elif effect["type"] == "photo_overlay":
                        photo_effect = PhotoOverlayEffect(
                            image_path=str(self.download_dir / effect["file"]),
                            start_time=effect["start_time"],
                            duration=effect["duration"]
                        )
                        if "opacity" in effect:
                            photo_effect.opacity = effect["opacity"]
                        timeline.add_effect(
                            layer_index,
                            photo_effect,
                            start_time=effect["start_time"],
                            duration=effect["duration"]
                        )

                # Set output path
                # output_filename = effects_json.get("output_path", "final_output.mp4")
                # output_path = self.output_dir / output_filename

                # Process video with optimized settings
                output_settings = {
                    'codec': 'libx264',
                    'audio_codec': 'aac',
                    'bitrate': '10000k',
                    'crf': 17,
                    'preset': 'slow',
                    'audio_bitrate': '320k'
                }

                logger.info(f"Processing final video to: {output_path}")
                video_proc.process_video(
                    output_path=str(output_path),
                    timeline=timeline,
                    audio_manager=audio_manager,
                    output_settings=output_settings,
                    preview=False
                )

            except Exception as processing_error:
                logger.error(f"Video processing error: {str(processing_error)}", exc_info=True)
                return {
                    "status": "error",
                    "error": f"Video processing failed: {str(processing_error)}"
                }
            finally:
                # Cleanup
                try:
                    logger.info("Cleaning up resources")
                    audio_manager.cleanup()
                except Exception as cleanup_error:
                    logger.error(f"Cleanup error: {str(cleanup_error)}")

            return {
                "status": "success",
                "data": {
                    "output_path": str(output_path)
                },
                "error": None
            }

        except Exception as e:
            logger.error(f"Video processor service error: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }
