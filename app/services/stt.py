import whisper
import os
import tempfile
import ffmpeg
from typing import Optional, Dict, Any

class STTService:
    def __init__(self, model_name: str = "base"):
        self.model_name = model_name
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load Whisper model."""
        try:
            print(f"Loading Whisper model: {self.model_name}")
            self.model = whisper.load_model(self.model_name)
            print("Whisper model loaded successfully")
        except Exception as e:
            print(f"Failed to load Whisper model: {e}")
            raise
    
    def transcribe(self, audio_path: str, language: Optional[str] = None) -> Dict[str, Any]:
        """Transcribe audio file to text."""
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
                "success": True
            }
            
        except Exception as e:
            print(f"Transcription failed: {e}")
            return {
                "text": "",
                "language": "unknown",
                "success": False,
                "error": str(e)
            }
    
    def _preprocess_audio(self, audio_path: str) -> str:
        """Preprocess audio file to ensure compatibility with Whisper."""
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
            print(f"Audio preprocessing failed: {e}")
            raise

# Global STT service instance
stt_service = STTService() 