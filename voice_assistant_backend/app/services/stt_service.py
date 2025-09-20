# Placeholder for STT service implementation 

import whisper
import os
import tempfile
import ffmpeg
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class STTService:
    def __init__(self, model_name: str = "base"):
        """
        Initialize STT service with Whisper model.
        
        Args:
            model_name: Whisper model size (tiny, base, small, medium, large)
        """
        self.model_name = model_name
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load Whisper model."""
        try:
            logger.info(f"Loading Whisper model: {self.model_name}")
            self.model = whisper.load_model(self.model_name)
            logger.info("Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise
    
    def _preprocess_audio(self, audio_path: str) -> str:
        """
        Preprocess audio file to ensure compatibility with Whisper.
        
        Args:
            audio_path: Path to input audio file
            
        Returns:
            Path to preprocessed audio file
        """
        try:
            # Create temporary file for processed audio
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Convert to 16kHz mono WAV using ffmpeg
            stream = ffmpeg.input(audio_path)
            stream = ffmpeg.output(stream, temp_path, 
                                 acodec='pcm_s16le', 
                                 ac=1, 
                                 ar='16k')
            ffmpeg.run(stream, overwrite_output=True, quiet=True)
            
            return temp_path
        except Exception as e:
            logger.error(f"Audio preprocessing failed: {e}")
            raise
    
    def transcribe(self, audio_path: str, language: Optional[str] = None) -> Dict[str, Any]:
        """
        Transcribe audio file to text.
        
        Args:
            audio_path: Path to audio file
            language: Language code (optional, Whisper will auto-detect if not provided)
            
        Returns:
            Dictionary containing transcription results
        """
        try:
            # Preprocess audio
            processed_audio_path = self._preprocess_audio(audio_path)
            
            # Transcribe with Whisper
            result = self.model.transcribe(
                processed_audio_path,
                language=language,
                task="transcribe"
            )
            
            # Clean up temporary file
            os.unlink(processed_audio_path)
            
            return {
                "text": result["text"].strip(),
                "language": result.get("language", "unknown"),
                "segments": result.get("segments", []),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return {
                "text": "",
                "language": "unknown",
                "segments": [],
                "success": False,
                "error": str(e)
            }
    
    def get_available_models(self) -> list:
        """Get list of available Whisper models."""
        return ["tiny", "base", "small", "medium", "large"]
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get current model information."""
        return {
            "model_name": self.model_name,
            "available_models": self.get_available_models(),
            "loaded": self.model is not None
        }

# Global STT service instance
stt_service = STTService() 