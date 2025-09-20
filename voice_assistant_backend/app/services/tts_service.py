from gtts import gTTS
import os
import tempfile
import uuid
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class TTSService:
    def __init__(self):
        """Initialize TTS service with gTTS."""
        self.supported_languages = {
            "en": "English",
            "es": "Spanish", 
            "fr": "French",
            "de": "German",
            "it": "Italian",
            "pt": "Portuguese",
            "ru": "Russian",
            "ja": "Japanese",
            "ko": "Korean",
            "zh": "Chinese",
            "ar": "Arabic",
            "hi": "Hindi"
        }
        self.cache_dir = "audio_cache"
        self._ensure_cache_dir()
    
    def _ensure_cache_dir(self):
        """Ensure cache directory exists."""
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
    
    def _generate_cache_key(self, text: str, language: str, slow: bool = False) -> str:
        """Generate cache key for audio file."""
        import hashlib
        content = f"{text}_{language}_{slow}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _get_cached_audio(self, cache_key: str) -> Optional[str]:
        """Get cached audio file if exists."""
        cache_path = os.path.join(self.cache_dir, f"{cache_key}.mp3")
        if os.path.exists(cache_path):
            return cache_path
        return None
    
    def _save_to_cache(self, cache_key: str, audio_path: str):
        """Save audio file to cache."""
        cache_path = os.path.join(self.cache_dir, f"{cache_key}.mp3")
        try:
            import shutil
            shutil.copy2(audio_path, cache_path)
            logger.info(f"Audio cached: {cache_path}")
        except Exception as e:
            logger.warning(f"Failed to cache audio: {e}")
    
    def synthesize(self, text: str, language: str = "en", slow: bool = False) -> Dict[str, Any]:
        """
        Synthesize text to speech.
        
        Args:
            text: Text to synthesize
            language: Language code (e.g., 'en', 'es', 'fr')
            slow: Whether to use slow speech
            
        Returns:
            Dictionary containing audio file path and metadata
        """
        try:
            if not text.strip():
                return {
                    "success": False,
                    "error": "Empty text provided"
                }
            
            # Validate language
            if language not in self.supported_languages:
                return {
                    "success": False,
                    "error": f"Unsupported language: {language}. Supported: {list(self.supported_languages.keys())}"
                }
            
            # Check cache first
            cache_key = self._generate_cache_key(text, language, slow)
            cached_audio = self._get_cached_audio(cache_key)
            
            if cached_audio:
                return {
                    "success": True,
                    "audio_path": cached_audio,
                    "cached": True,
                    "language": language,
                    "text_length": len(text)
                }
            
            # Generate new audio
            temp_file = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            try:
                # Create gTTS object and save audio
                tts = gTTS(text=text, lang=language, slow=slow)
                tts.save(temp_path)
                
                # Save to cache
                self._save_to_cache(cache_key, temp_path)
                
                return {
                    "success": True,
                    "audio_path": temp_path,
                    "cached": False,
                    "language": language,
                    "text_length": len(text)
                }
                
            except Exception as e:
                # Clean up temp file on error
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                raise e
                
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_supported_languages(self) -> Dict[str, str]:
        """Get list of supported languages."""
        return self.supported_languages
    
    def get_voices(self) -> Dict[str, Any]:
        """Get available voices (gTTS uses language-based voices)."""
        return {
            "voices": [
                {
                    "id": lang_code,
                    "name": lang_name,
                    "language": lang_code,
                    "gender": "unknown"  # gTTS doesn't specify gender
                }
                for lang_code, lang_name in self.supported_languages.items()
            ]
        }
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get TTS service information."""
        return {
            "service": "gTTS",
            "provider": "Google",
            "supported_languages": len(self.supported_languages),
            "caching_enabled": True,
            "cache_directory": self.cache_dir
        }

# Global TTS service instance
tts_service = TTSService() 