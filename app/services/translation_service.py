import asyncio
import json
from typing import Dict, List, Any, Tuple, Optional
from openai import AsyncOpenAI
from app.services.chat_completion_service import get_chat_completion
from app.utils.logger import get_logger
from app.utils.language_constants import (
    get_language_name,
    parse_subtitle_type,
    is_special_subtitle_type,
    get_special_subtitle_info
)
from app.services.firebase_service import FirebaseService
from google.cloud import firestore as firestore_types

logger = get_logger(__name__)

class TranslationService:
    def __init__(self, api_key: str, max_parallel_requests: int = 5):
        """Initialize translation service."""
        self.api_key = api_key
        self.semaphore = asyncio.Semaphore(max_parallel_requests)
        
    def _process_hinglish(self, transcription: Dict[str, Any]) -> Dict[str, Any]:
        """Process hinglish transcription - custom handler for Hindi to Hinglish"""
        # This is a placeholder for the custom hinglish processing
        logger.info("Applying custom Hinglish processing")
        return transcription
        
    def parse_language_info(self, project_details: Dict[str, Any]) -> Tuple[str, str, str, bool, str, Optional[str], str, str]:
        """Extract language information from project details
        
        Args:
            project_details: Project details from Firebase
            
        Returns:
            Tuple of (whisper_language, source_language, target_language, needs_translation, subtitle_type, 
                     elevenlab_language_code, source_language_full_name, target_language_full_name)
        """
        # Default values
        whisper_language = "en"
        source_lang = "en"
        target_lang = "en"
        needs_translation = False
        elevenlab_language_code = "eng"  # Default to English
        
        # Get subtitle properties if available
        subtitle_props = project_details.get("subtitleProperties", {})
        if not subtitle_props:
            source_full_name = get_language_name(source_lang) or "English"
            target_full_name = get_language_name(target_lang) or "English"
            return whisper_language, source_lang, target_lang, needs_translation, "", elevenlab_language_code, source_full_name, target_full_name
            
        # Get video language (source language) - this should be the language code
        video_lang = subtitle_props.get("videoLang", "en")
        source_lang = video_lang
        
        # Get subtitle type and parse it
        subtitle_type = subtitle_props.get("subtitleType", f"{video_lang}_native")
        source_from_type, target_from_type, is_native, elevenlab_language_code = parse_subtitle_type(subtitle_type)
        
        # Use whisper language directly from props - but note this should be the ISO code
        # NOT the full language name (API requires ISO-639-1 format)
        whisper_language = subtitle_props.get("whisperLanguage", video_lang)
        
        # Make sure we're using the ISO code for whisper, not the full name
        if whisper_language and len(whisper_language) > 2:
            logger.warning(f"Received full language name '{whisper_language}' instead of ISO code, using source language code instead")
            whisper_language = video_lang  # Fall back to the language code
        
        logger.info(f"Using whisper_language='{whisper_language}', video_lang='{video_lang}', subtitle_type='{subtitle_type}', elevenlab_code='{elevenlab_language_code}'")
            
        # If source from subtitle type doesn't match video language, use the one from subtitle type
        if source_from_type != video_lang:
            logger.warning(f"Source language mismatch: video_lang={video_lang}, subtitle_source={source_from_type}")
            source_lang = source_from_type
            
        # Set target language based on parsed subtitle type
        target_lang = target_from_type if not is_native else source_lang
        
        # Get the full language names for better AI understanding
        source_language_full_name = get_language_name(source_lang) or source_lang
        target_language_full_name = get_language_name(target_lang) or target_lang
        
        # Determine if translation is needed
        needs_translation = not is_native and source_lang != target_lang
        
        logger.info(f"Using whisper_language='{whisper_language}', video_lang='{video_lang}', subtitle_type='{subtitle_type}', "
                   f"elevenlab_code='{elevenlab_language_code}', source_full_name='{source_language_full_name}', "
                   f"target_full_name='{target_language_full_name}'")
        
        return (whisper_language, source_lang, target_lang, needs_translation, 
                subtitle_type, elevenlab_language_code, source_language_full_name, target_language_full_name)
        
    # Direct call to OpenAI for translation without JSON format requirement
    async def _translate_text_direct(self, text: str, source_lang_name: str, target_lang_name: str) -> str:
        """Direct call to OpenAI API for translation without JSON format requirement"""
        try:
            client = AsyncOpenAI(api_key=self.api_key)
            
            messages = [
                {"role": "system", "content": f"You are a professional translator that translates from {source_lang_name} to {target_lang_name}. Translate the text faithfully while preserving meaning. Return only the translated text."},
                {"role": "user", "content": text}
            ]
            
            # Make a direct API call without response_format parameter
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Error in direct translation: {str(e)}")
            return text  # Return original text if translation fails
        
    async def translate_segment(self, segment: Dict[str, Any], source_lang: str, target_lang: str, 
                               source_lang_name: str, target_lang_name: str) -> Dict[str, Any]:
        """Translate a single segment from source to target language."""
        # Skip translation if languages are the same
        if source_lang == target_lang:
            return segment
            
        async with self.semaphore:
            text = segment.get("text", "")
            if not text:
                return segment
            
            # Use direct translation approach without JSON format
            try:
                translated_text = await self._translate_text_direct(
                    text=text,
                    source_lang_name=source_lang_name,
                    target_lang_name=target_lang_name
                )
                
                segment["text"] = translated_text
            except Exception as e:
                logger.error(f"Error translating segment: {str(e)}")
                # Keep original text if translation fails
            
            return segment
    
    async def translate_transcription(self, transcription: Dict[str, Any], source_lang: str, 
                                    target_lang: str, source_lang_name: str, target_lang_name: str) -> Dict[str, Any]:
        """Translate all segments in the transcription."""
        # Skip translation if languages are the same
        if not source_lang or not target_lang or source_lang == target_lang:
            logger.info("Skipping translation: source and target languages are the same")
            return transcription
            
        if "segments" not in transcription:
            logger.warning("Transcription does not contain segments, skipping translation")
            return transcription
            
        segments = transcription["segments"]
        logger.info(f"Translating {len(segments)} segments from {source_lang_name} ({source_lang}) to {target_lang_name} ({target_lang})")
        
        # Process segments in parallel batches
        tasks = [
            self.translate_segment(segment, source_lang, target_lang, source_lang_name, target_lang_name)
            for segment in segments
        ]
        
        translated_segments = await asyncio.gather(*tasks)
        transcription["segments"] = translated_segments
        
        # Update text field if it exists in the root
        if "text" in transcription:
            all_text = " ".join([segment.get("text", "") for segment in translated_segments])
            transcription["text"] = all_text
            
        return transcription
    
    async def process_transcription(self, 
                                   transcription: Dict[str, Any], 
                                   project_details: Dict[str, Any],
                                   project_id: str,
                                   firebase_service: Optional[FirebaseService] = None) -> Dict[str, Any]:
        """Process transcription with translation if needed
        
        Args:
            transcription: Raw whisper transcription
            project_details: Project details from Firebase
            project_id: Project ID
            firebase_service: Firebase service for progress updates
            
        Returns:
            Processed transcription
        """
        # Parse language information
        (whisper_language, source_lang, target_lang, needs_translation, subtitle_type, 
         elevenlab_language_code, source_lang_name, target_lang_name) = (
            self.parse_language_info(project_details)
        )
        
        # Determine if this is a native language subtitle
        is_native = source_lang == target_lang
        
        # Determine if source and target languages are different
        is_different_language = source_lang != target_lang
        
        # Check if we need special handling for this subtitle type
        has_special_handling = is_special_subtitle_type(subtitle_type)
        
        logger.info(f"Processing transcription with whisper_language={whisper_language}, "
                   f"source={source_lang} ({source_lang_name}), target={target_lang} ({target_lang_name}), "
                   f"needs_translation={needs_translation}, is_native={is_native}, "
                   f"is_different_language={is_different_language}, special_handling={has_special_handling}")
        # Process transcription based on language settings
        processed_transcription = transcription
        
        # Handle special subtitle types if needed
        if has_special_handling:
            special_info = get_special_subtitle_info(subtitle_type)
            custom_handler = special_info.get("custom_handler")
            
            # Apply custom handler if it exists as a method in this class
            if custom_handler and hasattr(self, f"_process_{custom_handler}"):
                handler_method = getattr(self, f"_process_{custom_handler}")
                processed_transcription = handler_method(processed_transcription)
                # No need for further translation after custom handling
                needs_translation = False
        
        # Translate transcription if needed
        if needs_translation:
            logger.info(f"Translating transcription from {source_lang_name} to {target_lang_name}")
            
            # Update progress if firebase service is provided
            if firebase_service:
                await firebase_service.update_doc(
                    collection_name="projects",
                    doc_id=project_id,
                    data={
                        'status': 'translating',
                        'transcriptionProgress': 70,
                        'updatedAt': firestore_types.SERVER_TIMESTAMP
                    }
                )
            
            processed_transcription = await self.translate_transcription(
                transcription=processed_transcription,
                source_lang=source_lang,
                target_lang=target_lang,
                source_lang_name=source_lang_name,
                target_lang_name=target_lang_name
            )
            
            # Update progress after translation
            if firebase_service:
                await firebase_service.update_doc(
                    collection_name="projects",
                    doc_id=project_id,
                    data={
                        'transcriptionProgress': 90,
                        'updatedAt': firestore_types.SERVER_TIMESTAMP
                    }
                )
        
        # Return processed transcription along with language info
        return {
            "transcription": processed_transcription,
            "sourceLanguage": source_lang,
            "targetLanguage": target_lang,
            "whisperLanguage": whisper_language,
            "subtitleType": subtitle_type,
            "translated": needs_translation,
            "is_native": is_native,
            "is_different_language": is_different_language
        }
