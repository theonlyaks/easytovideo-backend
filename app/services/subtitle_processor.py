import os
from typing import Dict, Any, Optional
from pathlib import Path
from etv_video_editor.core.moviepy_subtitle.processor import MoviePySubtitleProcessor
from app.utils.logger import get_logger
from app.utils.font_constants import get_font_by_code

logger = get_logger(__name__)

class SubtitleService:
    def __init__(self):
        self.assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets")
        self.temp_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "temp")

    def _get_font_path(self, font_code: str) -> str:
        """Get full font path from font code"""
        # font_info = get_font_by_code(font_code)
        font_info = font_code+'.ttf'

        # if not font_info:
        #     # Default to Roboto if font not found
        #     font_info = get_font_by_code("default")
        
        return os.path.join(self.assets_dir, font_info)

    async def process_subtitles(
        self,
        video_path: str | Path,
        output_path: str | Path,
        transcript: Dict[str, Any],
        case_name: str,
        font_code: str,
        frontend_height: int = 1036,
        y_position: int = 672,
        font_size: int = 36,
        color: str = "#FFFFFF",
        bg_color: str = "#000000",
        highlight_color: str = "#FFFF00",
        custom_options: Optional[Dict[str, Any]] = None,
        is_watermark: bool = False,
    ) -> Dict[str, Any]:
        """
        Process video with subtitles using MoviePySubtitleProcessor
        """
        try:
            # Get font path from font code
            font_path = self._get_font_path(font_code)
            watermark_font_path = self._get_font_path('poppins-regular')
            # Base theme options with defaults
            # theme_options = {
            #     'font_size': font_size,
            #     'color': color,
            #     'frontend_height': frontend_height,
            #     'y_position': y_position,
            #     'stroke_color': '#000000',
            #     'stroke_width': 1,
            #     'bg_color': bg_color,
            #     'bg_opacity': 0.2,
            #     'group_size': 3,
            #     'corner_radius': 10,
            #     'highlight_color': highlight_color,
            #     'inactive_opacity': 0.3,
            # }

            theme_options = {
                'font_size': int(font_size),  # Coming from fontSize
                'color': color,  # Coming from color
                'frontend_height': frontend_height,  # Coming from frontend_height
                'y_position': y_position,  # Coming from y_position
                'stroke_color': '#000000',
                'stroke_width': 1,
                'highlight_color': highlight_color,  # You might want to add this to theme_customization
                'group_size': 3,  # You might want to add this to theme_customization,
                'bg_color': '#000000',  # Will be converted to (0, 0, 0)
                'bg_opacity': 0.2,
                'corner_radius': 10,
                'active_scale': 1.3,  # Scale active words to 130%
                'inactive_opacity': 0.3,  # Control how faded inactive words appear
                'is_watermark': is_watermark,  # Add watermark parameter
            }
            
            # Set group_size to 8 if case_name is word_group_segment
            if case_name == "word_group_segment":
                theme_options['group_size'] = 8
                
            # Update theme options with custom options if provided
            if custom_options:
                theme_options.update(custom_options)
            print(theme_options)

            # Initialize processor
            processor = MoviePySubtitleProcessor()
            print('processing')
            # Process video
            result = processor.process(
                case_name=case_name,
                video_path=str(video_path),
                font_path=font_path,
                watermark_font_path=watermark_font_path,
                temp_dir=self.temp_dir,
                transcription=transcript,
                theme_options=theme_options,
                output_path=str(output_path)
            )
            
            if not result:
                raise ValueError("Subtitle processing failed")

            return {
                "status": "success",
                "case_name": case_name,
                "output_path": str(output_path),
                "frontend_height": frontend_height,
                "y_position": y_position,
                "theme_options": theme_options
            }

        except Exception as e:
            logger.error(f"Subtitle processing failed: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
