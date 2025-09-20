# Placeholder for TTS API endpoints 

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import logging
from app.api.dependencies import get_tts_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/tts", tags=["Text-to-Speech"])

class TTSRequest(BaseModel):
    text: str
    language: str = "en"
    slow: bool = False

class BatchTTSRequest(BaseModel):
    texts: List[str]
    language: str = "en"
    slow: bool = False

@router.post("/synthesize")
async def synthesize_speech(
    background_tasks: BackgroundTasks,
    request: TTSRequest
):
    """
    Synthesize text to speech.
    
    Args:
        request: TTS request containing text, language, and speed settings
        
    Returns:
        Audio file response
    """
    try:
        tts_service = get_tts_service()
        result = tts_service.synthesize(
            text=request.text,
            language=request.language,
            slow=request.slow
        )
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result.get("error", "TTS synthesis failed"))
        
        # Return audio file
        audio_path = result["audio_path"]
        
        # Clean up temp file if not cached
        if not result.get("cached", False):
            background_tasks.add_task(os.unlink, audio_path)
        
        return FileResponse(
            path=audio_path,
            media_type="audio/mpeg",
            filename=f"tts_{request.language}_{hash(request.text)}.mp3"
        )
        
    except Exception as e:
        logger.error(f"TTS synthesis endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/synthesize-info")
async def synthesize_speech_info(request: TTSRequest):
    """
    Get information about TTS synthesis without generating audio.
    
    Args:
        request: TTS request containing text, language, and speed settings
        
    Returns:
        Synthesis information and metadata
    """
    try:
        tts_service = get_tts_service()
        result = tts_service.synthesize(
            text=request.text,
            language=request.language,
            slow=request.slow
        )
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result.get("error", "TTS synthesis failed"))
        
        return {
            "success": True,
            "text": request.text,
            "language": request.language,
            "slow": request.slow,
            "text_length": result["text_length"],
            "cached": result.get("cached", False),
            "audio_path": result["audio_path"]
        }
        
    except Exception as e:
        logger.error(f"TTS info endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch")
async def batch_synthesize(
    background_tasks: BackgroundTasks,
    request: BatchTTSRequest
):
    """
    Synthesize multiple texts to speech in batch.
    
    Args:
        request: Batch TTS request containing list of texts and settings
        
    Returns:
        List of synthesis results
    """
    try:
        tts_service = get_tts_service()
        results = []
        
        for i, text in enumerate(request.texts):
            result = tts_service.synthesize(
                text=text,
                language=request.language,
                slow=request.slow
            )
            
            results.append({
                "index": i,
                "text": text,
                "success": result["success"],
                "cached": result.get("cached", False),
                "error": result.get("error", None),
                "text_length": result.get("text_length", 0)
            })
        
        return {
            "success": True,
            "results": results,
            "total_texts": len(request.texts),
            "successful_syntheses": sum(1 for r in results if r["success"]),
            "language": request.language,
            "slow": request.slow
        }
        
    except Exception as e:
        logger.error(f"Batch TTS endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/voices")
async def get_voices():
    """
    Get list of available voices.
    
    Returns:
        List of available voices and their properties
    """
    try:
        tts_service = get_tts_service()
        return {
            "success": True,
            "voices": tts_service.get_voices()
        }
    except Exception as e:
        logger.error(f"Get voices endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/languages")
async def get_languages():
    """
    Get list of supported languages.
    
    Returns:
        Dictionary of supported language codes and names
    """
    try:
        tts_service = get_tts_service()
        return {
            "success": True,
            "languages": tts_service.get_supported_languages()
        }
    except Exception as e:
        logger.error(f"Get languages endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
async def get_tts_status():
    """
    Get TTS service health status.
    
    Returns:
        Service status information
    """
    try:
        tts_service = get_tts_service()
        service_info = tts_service.get_service_info()
        
        return {
            "success": True,
            "service": "TTS",
            "status": "healthy",
            "provider": service_info["provider"],
            "supported_languages": service_info["supported_languages"],
            "caching_enabled": service_info["caching_enabled"],
            "cache_directory": service_info["cache_directory"]
        }
    except Exception as e:
        logger.error(f"TTS status endpoint error: {e}")
        return {
            "success": False,
            "service": "TTS",
            "status": "error",
            "error": str(e)
        } 