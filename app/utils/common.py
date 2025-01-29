import time
import random
import string
from typing import Literal

def generate_unique_filename(
    media_type: Literal["video", "audio", "image"] = "video",
    extension: str = 'mp4'
) -> str:
    """
    Generate a unique filename with format: {random_base}_@1_{timestamp}_@1_{type}_@1_ai.{extension}
    Args:
        media_type: Type of media (video, audio, image)
        extension: File extension without dot
    Returns:
        Unique filename string
    """
    # Generate random base name (10 characters)
    random_base = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
    
    # Get current timestamp
    timestamp = int(time.time() * 1000)
    
    # Create filename with consistent format including media type
    filename = f"{random_base}_@1_{timestamp}_@1_{media_type}_@1_export.{extension}"
    
    return filename
