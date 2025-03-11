from typing import Dict, Any, Optional
from pathlib import Path
from etv_video_editor.core.subtitle import SubtitleProcessor as ETVSubtitleProcessor
from app.utils.logger import get_logger

logger = get_logger(__name__)

THEME_CONFIGS = {
    "single-word": {
        "mode": "single",
        "theme": "default",
        "theme_options": {
            "font": "d.ttf",
            "font_size": 36,
            "default_color": "#FFFFFF",
            "highlight_color": "#FFCC00",
            "frontend_height": 1036,
            'outline_enabled': True,
            'outline_color': '#000000',
            'outline_width': 1
        }
    },
    "full-segment": {
        "mode": "multi",
        "theme": "default",
        "theme_options": {
            'font': 'd.ttf',
            'font_size': 36,
            'default_color': '#FFFFFF',
            'highlight_color': '#FFCC00',
            'frontend_height': 1036,
            'group_size': 3 ,
            'outline_enabled': True,
            'outline_color': '#000000',
            'outline_width': 1
         }
    },
    "minimal": {
        "mode": "multi",
        "theme": "background",
        "theme_options": {
            "font": "d.ttf",
            "font_size": 36,
            'group_size': 3,
            "default_color": "#FFFFFF",
            "background_color": "#000000",
            "background_opacity": 0.4,
            "frontend_height": 1036,
            "border_radius": 15,
            "background_padding": (20, 10),

        }
    },
    "progressive-highlight": {
        "mode": "progressive",
        "theme": "background",
        "theme_options": {
            "font": "d.ttf",
            "font_size": 36,
            "default_color": "#FFFFFF",
            "background_color": "#000000",
            "background_opacity": 0,
            "frontend_height": 1036,
            "group_size": 3,
            "border_radius": 15,
            "background_padding": (20, 10),
            "hidden_opacity": 0.2
        }
    },
    "progressive": {
        "mode": "progressive",
        "theme": "default",
        "theme_options": {
            "font": "d.ttf",
            "font_size": 36,
            "default_color": "#FFFFFF",
            "background_color": "#000000",
            "background_opacity": 0,
            "frontend_height": 1036,
            "group_size": 3,
            "border_radius": 15,
            "background_padding": (20, 10),
            "hidden_opacity": 0,
        }
    },
    "word-highlight": {
        "mode": "multihighlight",
        "theme": "default",
        "theme_options": {
            'font': 'd.ttf',
            'font_size': 36,
            'default_color': '#FFFFFF',
            'background_color': '#000000',  # Black background
            'highlight_color': '#FFFF00',  # Bright white for active word
            'background_opacity': 0.4,  # Semi-transparent
            'frontend_height': 1036,
            'group_size': 3,
            'border_radius': 15,  # Radius in pixels (will be scaled based on video resolution)
            'background_padding': (20, 10),
            'hidden_opacity': 0,
        }
    }
}

class SubtitleService:
    def __init__(self):
        self.downloads_dir = Path("/path/to/downloads")
        self.output_dir = Path("/path/to/output")

    async def process_subtitles(
        self,
        video_path: str | Path,
        output_path: str | Path,
        transcript: Dict[str, Any],
        theme_id: str,
        frontend_height: int = 1036,  # Add default frontend height
        y_position: int = 672,        # Add default y position
        custom_options: Optional[Dict[str, Any]] = None,
        temp_dir: str | Path = None,
    ) -> Dict[str, Any]:
        """
        Process video with subtitles using specified theme and options
        """
        try:
            if theme_id not in THEME_CONFIGS:
                raise ValueError(f"Invalid theme ID: {theme_id}")

            theme_config = THEME_CONFIGS[theme_id].copy()
            
            if custom_options:
                theme_config["theme_options"].update(custom_options)

            # Update frontend_height in theme options
            theme_config["theme_options"]["frontend_height"] = frontend_height
            print(theme_config)
            print(y_position)
            # Process video with subtitles
            ETVSubtitleProcessor.add_subtitle_to_video(
                video_path=str(video_path),
                output_path=str(output_path),
                transcript=transcript,
                y_position=y_position,  # Use provided y_position
                temp_dir=temp_dir,
                mode=theme_config["mode"],
                theme=theme_config["theme"],
                theme_options=theme_config["theme_options"],
                codec='libx264',
                bitrate='8000k',
            )

            return {
                "status": "success",
                "theme_id": theme_id,
                "output_path": str(output_path),
                "frontend_height": frontend_height,
                "y_position": y_position
            }

        except Exception as e:
            logger.error(f"Subtitle processing failed: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
