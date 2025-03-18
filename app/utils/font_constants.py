from typing import Dict, Any, List, Optional
from pathlib import Path

# Define font constants with their file names
FONTS = [
    {
        "code": "default",
        "font_name": "base.ttf",
        "display_name": "Roboto",
        "is_default": True,
        "weight": "regular",
        "style": "normal"
    },
    {
        "code": "arial",
        "font_name": "Arial.ttf",
        "display_name": "Arial",
        "is_default": False,
        "weight": "regular",
        "style": "normal"
    },
    {
        "code": "opensans",
        "font_name": "OpenSans-Regular.ttf",
        "display_name": "Open Sans",
        "is_default": False,
        "weight": "regular",
        "style": "normal"
    }
]

# Create a dictionary for quick lookup
FONT_MAP = {font["code"]: font for font in FONTS}

def get_font_by_code(font_code: str) -> Optional[Dict[str, Any]]:
    """
    Get font information by font code
    
    Args:
        font_code: The code of the font to retrieve
        
    Returns:
        Font dictionary or None if not found
    """
    return FONT_MAP.get(font_code)

def get_font_path(font_code: str, fonts_dir: str = None) -> Optional[Path]:
    """
    Get the full path to a font file
    
    Args:
        font_code: The code of the font
        fonts_dir: Optional directory where fonts are stored (defaults to settings.FONTS_DIR)
        
    Returns:
        Path object for the font file or None if not found
    """
    font = get_font_by_code(font_code)
    if not font:
        return None
    
    if not fonts_dir:
        # Import here to avoid circular imports
        from app.utils.config import settings
        fonts_dir = settings.FONTS_DIR
    
    return Path(fonts_dir) / font["font_name"]

def get_default_font() -> Dict[str, Any]:
    """
    Get the default font information
    
    Returns:
        Dictionary with default font information
    """
    for font in FONTS:
        if font.get("is_default", False):
            return font
    
    # Fallback to the first font if no default is specified
    return FONTS[0]

def list_available_fonts() -> List[Dict[str, Any]]:
    """
    Get a list of all available fonts
    
    Returns:
        List of font dictionaries
    """
    return FONTS
