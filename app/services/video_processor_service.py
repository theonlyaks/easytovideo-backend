import os
from typing import Dict, Any
from pathlib import Path
from app.utils.config import settings
from app.utils.logger import get_logger
# Update video editor imports
from etv_video_editor.core.video_processor import VideoProcessor
from etv_video_editor.core.timeline import Timeline
from etv_video_editor.core.audio.audio_manager import AudioManager
from etv_video_editor.core.effects.video_clip_effect import VideoClipEffect
from etv_video_editor.core.effects.photo_overlay_effect import PhotoOverlayEffect
from etv_video_editor.core.effects.screen_shake_effect import ScreenShakeEffect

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

        # Ensure all directories exist
        for directory in [self.assets_dir, self.output_dir, self.download_dir, self.temp_dir]:
            directory.mkdir(exist_ok=True)
            logger.debug(f"Directory status - {directory}: {directory.exists()}")

    def _validate_file(self, file_path: Path, file_type: str = "file") -> bool:
        exists = file_path.exists()
        logger.debug(f"Validating {file_type} - Path: {file_path}, Exists: {exists}")
        return exists

    async def process_video_effects(
        self,
        video_filename: str,
        output_path:str,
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
                audio_manager = AudioManager(temp_dir=self.temp_dir)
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

                # Handle audio extraction
                logger.info("Processing audio extraction")
                if effects_json.get("extract_original_audio", False):
                    audio_manager.extract_audio_from_video(str(video_path))

                # Process audio effects with validation
                for audio in effects_json.get("audio_effects", []):
                    audio_path = self.assets_dir / audio["file"]
                    logger.debug(f"Checking audio file: {audio_path}")
                    
                    if not self._validate_file(audio_path, "audio"):
                        logger.error(f"Audio file not found: {audio_path}")
                        return {
                            "status": "error",
                            "error": f"Audio file not found: {audio_path}"
                        }

                    logger.info(f"Adding audio effect: {audio_path}")
                    audio_manager.add_audio(
                        str(audio_path),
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
