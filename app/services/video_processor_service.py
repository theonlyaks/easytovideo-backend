import asyncio
import os
from typing import Dict, Any
from pathlib import Path
import random  # Add this at the top with other imports

from etv_video_editor.core.effects.square_frame_effect import SquareFrameEffect
from etv_video_editor.core.effects.transitions import DollyMode
from etv_video_editor.core.photo_gen import GeneratorManager, DalleGenerator
from etv_video_editor.core.effects.split_screen_effect import SplitScreenEffect

from app.utils.config import settings
from app.utils.logger import get_logger
# Update video editor imports
from etv_video_editor.core.video_processor import VideoProcessor
from etv_video_editor.core.timeline import Timeline
from etv_video_editor.core.audio.audio_manager import AudioManager
from etv_video_editor.core.icons.manager import IconManager
from etv_video_editor.core.icons.providers.iconfinder import IconFinderProvider
from datetime import datetime
from etv_video_editor.core.photos.manager import PhotoManager
from etv_video_editor.core.photos.providers.pexels import PexelsPhotoProvider
from etv_video_editor.core.effects.animated_image_overlay import AnimatedImageOverlay
from etv_video_editor.core.effects.video_overlay_effect import VideoOverlayEffect
from etv_video_editor.core.footage.manager import FootageManager
from etv_video_editor.core.footage.pexels import PexelsProvider
from etv_video_editor.core.effects.full_screen_effect import FullScreenEffect
from etv_video_editor.core.utils.thumbnail_extractor import ThumbnailExtractor
from etv_video_editor.core.utils.video_clipper import VideoClipper
from etv_video_editor.core.utils.transition_factory import TransitionFactory
from etv_video_editor.core.effects.plain_effect import PlainEffect

logger = get_logger(__name__)

class VideoProcessorService:
    def __init__(self):
        self.project_root = Path(settings.PROJECT_ROOT)
        self.project_local_root = Path(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        self.assets_dir =  self.project_local_root / "assets"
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

        self.used_keywords = set()  # Add this line to track used keywords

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
            filepath=str(self.download_dir / icon_filename),
            )
        return icon_path

    async def _download_stock_photo(self, keyword: str, orientation: str = "portrait") -> str:
        # return None
        photo_path = await self.photo_manager.get_photo(
            query=keyword,
            provider="pexels",
            orientation=orientation,
            download_dir=str(self.download_dir)
        )
        print(f"photo_path {photo_path}")
        return photo_path

    async def _download_gen_photo(self, keyword: str, orientation: str = "portrait") -> str:
        # return 'C:\\Users\\dream\\PycharmProjects\\backend-python\\downloads\\qqw.png'
        # return 'etv-backend/downloads/aa.png'
        size = "1024x1024" if orientation == "portrait" else "1024x1792"
        photo_path = await self.gen_manager.get_image(
            prompt=keyword,
            provider="dalle",
            size="1024x1792",
            quality="standard",
            download_dir=str(self.download_dir)
        )
        print(f"photo_path {photo_path}")

        return photo_path

    async def _download_stock_video(self, keyword: str, orientation: str = "portrait") -> str:
        # return None
        video_path = await self.footage_manager.get_video(
            query=keyword,
            orientation=orientation,
            size="small",
            download_dir=str(self.download_dir)
        )
        print(f"video_path {video_path}")

        return video_path

    async def _get_asset_for_segment(self, segment, asset_type):
        """Helper method to download assets based on segment data"""
        try:
            # Get layout from segment's best recommendation
            recommendations = segment.get('recommendations', [])
            layout = None
            if recommendations:
                best_rec = max(recommendations, key=lambda x: x['score'])
                layout = best_rec.get('layout')

            orientation = "square" if layout in ["split_screen"] else "portrait"

            if asset_type in ["stock_video", "stock_photo"]:
                # Collect all possible keywords
                keywords = []
                
                # Add entity keywords
                for entity in segment.get('entities', []):
                    if entity['type'] != 'none' and entity['keyword'] != 'none':
                        keywords.append(entity['keyword'])
                
                # Add safe keywords
                keywords.extend(segment.get('safe_keywords', []))
                
                # Try each keyword until finding an unused one
                for keyword in keywords:
                    if keyword not in self.used_keywords:
                        self.used_keywords.add(keyword)  # Mark as used
                        if asset_type == "stock_video":
                            path = await self._download_stock_video(keyword, orientation=orientation)
                        else:  # stock_photo
                            path = await self._download_stock_photo(keyword, orientation=orientation)
                        if path:
                            return path
                
                # If all keywords are used, log warning and skip
                logger.warning(f"All keywords used for segment at {segment.get('start')}. Skipping.")
                return None

            elif asset_type == "ai_image":
                prompt = segment['ai_image_prompt']
                return await self._download_gen_photo(prompt)

        except Exception as e:
            logger.error(f"Asset download error: {str(e)}")
            return None

    def _apply_layout_effect(self, timeline, asset_path, layout, layer_map, start_time, duration):
        """Helper method to apply layout effects"""
        try:
            if not os.path.exists(asset_path):
                return None

            layer_name = "main_layer" if layout == "full_screen" else "overlay_layer"
            layer_index = layer_map[layer_name]

            if asset_path.endswith(('.mp4', '.mov')):
                effect = VideoOverlayEffect(asset_path,
                                            start_time=start_time,
                                            duration=duration)
            else:
                effect = AnimatedImageOverlay(asset_path)

            # Apply layout-specific parameters
            if layout == "centered_square":
                effect.parameters.update({
                    'width_percentage': 0.6,
                    'height_percentage': 0.6,
                    'center_x': 0.5,
                    'center_y': 0.5
                })
            elif layout == "split_screen":
                effect.parameters.update({
                    'width_percentage': 0.5,
                    'height_percentage': 1.0,
                    'position_x': 0.5,  # Right half of screen
                    'position_y': 0.0
                })

            effect.parameters.update({
                'start_time': start_time,
                'duration': duration
            })

            timeline.add_effect(layer_index, effect,
                                start_time=start_time,
                                duration=duration)
            return effect

        except Exception as e:
            logger.error(f"Layout application error: {str(e)}")
            return None

    async def thumbnail_extractor(self, video_path: str, output_path: str) -> Dict[str, Any]:
        """Extract thumbnail using the ThumbnailExtractor utility."""
        try:
            extractor = ThumbnailExtractor()
            result = await extractor.extract_thumbnail(
                video_path=video_path,
                output_path=output_path
            )
            return result
        except Exception as e:
            logger.error(f"Error in thumbnail extraction: {e}")
            return {"status": "error", "error": str(e)}

    async def video_clip(self, video_path: str, start_time: float, end_time: float, download_dir: str = None, output_path: str=None):
        """Test the video clipping functionality."""
        try:
            clipper = VideoClipper()
            result = await clipper.clip_video(
                video_path=video_path,
                start_time=start_time,
                end_time=end_time,
                download_dir=download_dir,
                output_path=output_path
            )

            if result["status"] == "success":
                print(f"Successfully created clip at: {result['clip_path']}")
                print(f"Clip duration: {result['duration']:.2f} seconds")
                print(f"Total frames: {result['total_frames']}")
            else:
                print(f"Failed to create clip: {result['error']}")

            return result
        except Exception as e:
            print(f"Error in video clipping: {e}")
            return {"status": "error", "error": str(e)}

    async def process_video_effects(
        self,
        video_filename: str,
        output_path:str,
        segments: list
    ) -> Dict[str, Any]:
        # Reset used keywords at the start of processing
        self.used_keywords.clear()
        try:
            video_path = self.download_dir / video_filename
            if not video_path.exists():
                logger.error(f"Video file not found: {video_filename}")
                return {
                    "status": "error",
                    "error": f"Video file not found: {video_filename}"
                }

            logger.info(f"Video file not found: {segments}")

            # Validate effects_json structure
            if not isinstance(segments, list):
                logger.error(f"Invalid segments json format: {type(segments)}")
                return {
                    "status": "error",
                    "error": "Invalid effects JSON format"
                }

            try:
                # Initialize components
                logger.info("Initializing video processor components")
                video_proc = VideoProcessor(str(video_path),temp_dir=str(self.temp_dir))
                timeline = Timeline()
                timeline.set_fps(video_proc.fps)
                
                # Fix: Initialize AudioManager with temp_dir
                audio_manager = AudioManager(temp_dir=str(self.temp_dir))  # Convert Path to string

                logger.info("Extracting original audio")
                print(f"Extracting original audio")

                audio_manager.extract_audio_from_video(str(video_path))
                # Fix: Extract audio before processing effects

                # Process layers
                logger.info("Processing video layers")
                layer_map = {
                    "main_layer": 0,
                    "overlay_layer": 1,
                }
                for layer_name in layer_map:
                    timeline.add_layer(layer_name)

                layer_name="overlay_layer"

                logger.info("Processing segments")
                bg_music_path = self.assets_dir / f"bg_suspense.mp3"
                audio_manager.add_audio(
                    str(bg_music_path),
                    start_time=0,
                    volume=0.2,
                    loop=True
                )

                logger.info("Processing segments")
                print(f"Processing segments")

                for idx, segment in enumerate(segments):
                    start_time = segment['start']
                    duration = segment['duration']

                    print(f"Processing segments {idx} {segment}")

                    recommendations = segment.get('recommendations', [])
                    if not recommendations:
                        continue
                    if segment and idx == 0:  # Only apply PlainEffect for first segment
                        print(f"Processing zero index segment")

                        effect = PlainEffect(start_time=0.0, duration=0.5)
                        effect = TransitionFactory.apply_transition(
                            effect=effect,
                            transition_type='dolly_zoom',
                            params={
                                'duration': 0.501,
                                'blur_amount': 0.7,
                                'mode': DollyMode.RESET
                            }
                        )
                        timeline.add_effect(1, effect,
                                            start_time=0,
                                            duration=0.5)

                        continue
                    best_rec = max(recommendations, key=lambda x: x['score'])
                    print(f"Downloading asset: {best_rec['asset']}")

                    logger.info(f"Downloading asset: {best_rec['asset']}")
                    asset_path = await self._get_asset_for_segment(segment, best_rec['asset'])
                    print(f"downloaded asset: {asset_path}")

                    if not asset_path:
                        logger.warning(f"Could not get asset for segment starting at {segment['start']}")
                        continue


                    asset_type = best_rec['asset']

                    layer_index = layer_map[layer_name]

                    layout = best_rec['layout']
                    try:
                        # Determine if the asset is a video based on asset type
                        is_video = asset_type in ['stock_video', 'original_clip']

                        # Fix the path concatenation by using proper Path methods
                        sound_effect = segment.get('sound_effect')
                        logger.info(f"Sound effect: {sound_effect}")

                        if sound_effect:

                            audio_path = self.assets_dir / f"{sound_effect}.mp3"
                            logger.info(f"Sound effect path: {audio_path}")

                            if self._validate_file(audio_path, "audio"):

                                logger.info(f"Applying sound effect: {audio_path}")

                                audio_manager.add_audio(
                                    str(audio_path),
                                    start_time=start_time,
                                    duration=duration,
                                    volume=0.5
                                )
                        # print(f"Applying asset stock video full screen{asset_path}")
                        transition = segment.get('transition', None)
                        logger.info(f"Transition is {transition}")

                        # if layout == "full_screen" or best_rec['asset']=='ai_image':
                        # if idx == 1:
                        if layout == "full_screen" or best_rec['asset']=='ai_image':
                            # asset_path = self.download_dir / f"{asset_path}"
                            logger.info(f"Applying asset full screen {asset_path}")
                            if asset_path and os.path.exists(asset_path):
                                logger.info(f"Applying asset ")

                                effect = FullScreenEffect(str(asset_path),
                                                          is_video=is_video,
                                                          start_time=start_time,
                                                          duration=duration,
                                                          pan_amplitude=3,
                                                          zoom_factor=0.9,
                                                          zoom_speed=0.02)
                                logger.info(f"Outside Transition  FullScreenEffect is {transition}")

                                if transition:
                                    logger.info(f"Inside Transition  FullScreenEffect is {transition}")

                                    effect = TransitionFactory.apply_transition(
                                        effect=effect,
                                        transition_type=transition,
                                        params={
                                            'duration': 0.5,
                                        }
                                    )

                                timeline.add_effect(layer_index, effect,
                                                    start_time=start_time,
                                                    duration=duration)
                        elif layout == "centered_square":
                            logger.info(f"Applying asset stock video full screen{asset_path}")
                            if asset_path and os.path.exists(asset_path):
                                logger.info(f"Applying asset stock")

                                effect = SquareFrameEffect(
                                                    start_time=start_time,
                                                    duration=duration,
                                                    padding_percent=5,
                                                    is_video=is_video,
                                                    media_path=asset_path,
                                                    corner_radius=5,
                                                    pan_amplitude=10,
                                                    zoom_factor=1.0,
                                                    zoom_speed=0.0012,
                                                    height_percent=70,
                                                    background_opacity=0.3)

                                logger.info(f"Outside Transition  SquareFrameEffect is {transition}")


                                if transition:
                                    logger.info(f"Inside Transition  SquareFrameEffect is {transition}")

                                    effect = TransitionFactory.apply_transition(
                                        effect=effect,
                                        transition_type=transition,
                                        params={
                                            'duration': 0.8,
                                        }
                                    )
                                timeline.add_effect(layer_index, effect,
                                                    start_time=start_time,
                                                    duration=duration)

                        elif layout == "split_screen":
                            logger.info(f"Applying asset stock video full screen")

                            if asset_path and os.path.exists(asset_path):
                                # Randomly decide if inverse should be True or False
                                inverse_random = random.choice([True, False])

                                effect = SplitScreenEffect(
                                    second_media_path=asset_path,
                                    start_time=start_time,
                                    duration=duration,
                                    is_video=is_video,
                                    gap_size=10,
                                    gap_color=(0, 0, 0),
                                    padding=20,
                                    corner_radius=15,
                                    pan_amplitude=5,
                                    zoom_speed=0.0012,
                                    zoom_factor=1.0,
                                    inverse=inverse_random  # Random True/False value
                                )

                                logger.info(f"Outside Transition  split_effect is {transition}")

                                if transition:
                                    logger.info(f"Inside Transition  split_effect is {transition}")

                                    effect = TransitionFactory.apply_transition(
                                        effect=effect,
                                        transition_type=transition,
                                        params={
                                            'duration': 0.8,
                                        }
                                    )
                                timeline.add_effect(layer_index, effect,
                                                    start_time=start_time,
                                                    duration=duration)


                    except Exception as effect_error:
                        logger.error(f"Effect error: {str(effect_error)}")
                        continue
                # Process visual effects
                logger.info("Combining all")
                print(f"Combining all")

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
                print(f"Processing final video to: {output_path}")

                logger.info(f"Processing final video to: {output_path}")
                video_proc.process_video(
                    output_path=str(output_path),
                    timeline=timeline,
                    audio_manager=audio_manager,
                    output_settings=output_settings,
                    preview=False
                )

            except Exception as processing_error:
                print(f"Video processing error: {str(processing_error)}")
                logger.error(f"Video processing error: {str(processing_error)}", exc_info=True)
                return {
                    "status": "error",
                    "error": f"Video processing failed: {str(processing_error)}"
                }
            finally:
                # Cleanup
                try:
                    print(f"Cleaning up resources")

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
