# Placeholder for API dependencies 
from app.services.stt_service import stt_service
from app.services.tts_service import tts_service
from app.services.plugin_service import plugin_service

def get_stt_service():
    """Get STT service instance."""
    return stt_service

def get_tts_service():
    """Get TTS service instance."""
    return tts_service

def get_plugin_service():
    """Get plugin service instance."""
    return plugin_service 