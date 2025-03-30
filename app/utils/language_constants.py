from typing import Dict, Any, Optional, List, Tuple

VIDEO_LANGUAGES: Dict[str, Dict[str, Any]] = {
    "en": {
        "code": "en",
        "name": "English",
        "flag": "🇺🇸",
        "isNative": True,
        "whisper_language": "english",
        "elevenlab_language_code": "eng"
    },
    "hi": {
        "code": "hi",
        "name": "Hindi",
        "flag": "🇮🇳",
        "hasTranslation": True,
        "additionalOptions": ["hinglish"],
        "isNative": True,
        "whisper_language": "hindi",
        "elevenlab_language_code": "hin"
    },
    "ta": {
        "code": "ta",
        "name": "Tamil",
        "flag": "🇮🇳",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "tamil",
        "elevenlab_language_code": "tam"
    },
    "te": {
        "code": "te",
        "name": "Telugu",
        "flag": "🇮🇳",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "telugu",
        "elevenlab_language_code": "tel"
    },
    "ar": {
        "code": "ar",
        "name": "Arabic",
        "flag": "🇸🇦",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "arabic",
        "elevenlab_language_code": "ara"
    },
    "es": {
        "code": "es",
        "name": "Spanish",
        "flag": "🇪🇸",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "spanish",
        "elevenlab_language_code": "spa"
    },
    "fr": {
        "code": "fr",
        "name": "French",
        "flag": "🇫🇷",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "french",
        "elevenlab_language_code": "fra"
    },
    "de": {
        "code": "de",
        "name": "German",
        "flag": "🇩🇪",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "german",
        "elevenlab_language_code": "deu"
    },
    "zh": {
        "code": "zh",
        "name": "Chinese",
        "flag": "🇨🇳",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "chinese",
        "elevenlab_language_code": "cmn"  # Mandarin Chinese
    },
    "ja": {
        "code": "ja",
        "name": "Japanese",
        "flag": "🇯🇵",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "japanese",
        "elevenlab_language_code": "jpn"
    },
    "ko": {
        "code": "ko",
        "name": "Korean",
        "flag": "🇰🇷",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "korean",
        "elevenlab_language_code": "kor"
    },
    "ru": {
        "code": "ru",
        "name": "Russian",
        "flag": "🇷🇺",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "russian",
        "elevenlab_language_code": "rus"
    },
    "bn": {
        "code": "bn",
        "name": "Bengali",
        "flag": "🇧🇩",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "bengali",
        "elevenlab_language_code": "ben"
    },
    "pt": {
        "code": "pt",
        "name": "Portuguese",
        "flag": "🇵🇹",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "portuguese",
        "elevenlab_language_code": "por"
    },
    "id": {
        "code": "id",
        "name": "Indonesian",
        "flag": "🇮🇩",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "indonesian",
        "elevenlab_language_code": "ind"
    },
    "ms": {
        "code": "ms",
        "name": "Malay",
        "flag": "🇲🇾",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "malay",
        "elevenlab_language_code": "msa"
    },
    "ur": {
        "code": "ur",
        "name": "Urdu",
        "flag": "🇮🇳", 
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "urdu",
        "elevenlab_language_code": "urd"
    },
    "pa": {
        "code": "pa",
        "name": "Punjabi",
        "flag": "🇮🇳",
        "hasTranslation": True,
        "isNative": False,
        "whisper_language": "punjabi",
        "elevenlab_language_code": "pan"
    }
}

# Special subtitle types that need custom handling
SPECIAL_SUBTITLE_TYPES = {
    "hi_hinglish": {
        "source_lang": "hi", 
        "target_lang": "en", 
        "custom_handler": "hinglish"  # Name of the custom handler function
    }
    # Add more special cases as needed
}

def parse_subtitle_type(subtitle_type: str) -> Tuple[str, str, bool, Optional[str]]:
    """Parse the subtitle type string into source and target languages
    
    Args:
        subtitle_type: Format like 'hi_en' or 'en_native'
        
    Returns:
        Tuple containing (source_language, target_language, is_native, elevenlab_language_code)
    """
    if not subtitle_type or "_" not in subtitle_type:
        return "en", "en", True, get_elevenlab_language_code("en")
        
    parts = subtitle_type.split("_")
    source_lang = parts[0]
    target_specifier = parts[1]
    
    # Get ElevenLabs language code for the source language
    elevenlab_code = get_elevenlab_language_code(source_lang)
    
    # Check if it's a native subtitle (no translation)
    if target_specifier.lower() == "native":
        return source_lang, source_lang, True, elevenlab_code
        
    # Return source, target, native flag, and ElevenLabs language code
    return source_lang, target_specifier, False, elevenlab_code

def is_special_subtitle_type(subtitle_type: str) -> bool:
    """Check if the subtitle type requires special handling"""
    return subtitle_type in SPECIAL_SUBTITLE_TYPES

def get_special_subtitle_info(subtitle_type: str) -> Dict[str, Any]:
    """Get the special handling info for a subtitle type"""
    return SPECIAL_SUBTITLE_TYPES.get(subtitle_type, {})

def get_whisper_language_name(language_code: str) -> Optional[str]:
    """Get the whisper language name for a given language code"""
    if language_code in VIDEO_LANGUAGES:
        return VIDEO_LANGUAGES[language_code]["whisper_language"]
    return None

def get_supported_language_codes() -> List[str]:
    """Get a list of all supported language codes"""
    return list(VIDEO_LANGUAGES.keys())

def get_language_name(language_code: str) -> Optional[str]:
    """Get the human readable name for a language code"""
    if language_code in VIDEO_LANGUAGES:
        return VIDEO_LANGUAGES[language_code]["name"]
    return None
    
def is_language_supported(language_code: str) -> bool:
    """Check if a language code is supported"""
    return language_code in VIDEO_LANGUAGES

def get_elevenlab_language_code(language_code: str) -> Optional[str]:
    """Get the ElevenLabs language code for a given language code"""
    if language_code in VIDEO_LANGUAGES:
        return VIDEO_LANGUAGES[language_code].get("elevenlab_language_code")
    return None
