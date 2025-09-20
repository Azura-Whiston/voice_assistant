# Placeholder for STT API endpoints 

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
import os
import tempfile
import uuid
from typing import List, Optional
import logging
from app.api.dependencies import get_stt_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/stt", tags=["Speech-to-Text"])

@router.post("/transcribe")
async def transcribe_audio(
    background_tasks: BackgroundTasks,
    audio_file: UploadFile = File(...),
    language: Optional[str] = None
):
    """
    Transcribe a single audio file to text.
    
    Args:
        audio_file: Audio file to transcribe
        language: Language code (optional, auto-detect if not provided)
        
    Returns:
        Transcription result with text and metadata
    """
    try:
        # Validate file type
        if not audio_file.content_type or not audio_file.content_type.startswith('audio/'):
            raise HTTPException(status_code=400, detail="File must be an audio file")
        
        # Create temporary file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=f"_{uuid.uuid4()}")
        temp_path = temp_file.name
        temp_file.close()
        
        try:
            # Save uploaded file
            with open(temp_path, "wb") as buffer:
                content = await audio_file.read()
                buffer.write(content)
            
            # Get STT service and transcribe
            stt_service = get_stt_service()
            result = stt_service.transcribe(temp_path, language)
            
            if not result["success"]:
                raise HTTPException(status_code=500, detail=result.get("error", "Transcription failed"))
            
            return {
                "success": True,
                "text": result["text"],
                "language": result["language"],
                "segments": result["segments"],
                "file_name": audio_file.filename,
                "file_size": len(content)
            }
            
        finally:
            # Clean up temporary file
            background_tasks.add_task(os.unlink, temp_path)
            
    except Exception as e:
        logger.error(f"Transcription endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch")
async def batch_transcribe(
    background_tasks: BackgroundTasks,
    audio_files: List[UploadFile] = File(...),
    language: Optional[str] = None
):
    """
    Transcribe multiple audio files in batch.
    
    Args:
        audio_files: List of audio files to transcribe
        language: Language code (optional, auto-detect if not provided)
        
    Returns:
        List of transcription results
    """
    try:
        results = []
        temp_files = []
        
        for audio_file in audio_files:
            # Validate file type
            if not audio_file.content_type or not audio_file.content_type.startswith('audio/'):
                continue
            
            # Create temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=f"_{uuid.uuid4()}")
            temp_path = temp_file.name
            temp_file.close()
            temp_files.append(temp_path)
            
            try:
                # Save uploaded file
                with open(temp_path, "wb") as buffer:
                    content = await audio_file.read()
                    buffer.write(content)
                
                # Get STT service and transcribe
                stt_service = get_stt_service()
                result = stt_service.transcribe(temp_path, language)
                
                results.append({
                    "file_name": audio_file.filename,
                    "success": result["success"],
                    "text": result.get("text", ""),
                    "language": result.get("language", "unknown"),
                    "error": result.get("error", None),
                    "file_size": len(content)
                })
                
            except Exception as e:
                results.append({
                    "file_name": audio_file.filename,
                    "success": False,
                    "text": "",
                    "language": "unknown",
                    "error": str(e),
                    "file_size": 0
                })
        
        # Clean up temporary files
        for temp_path in temp_files:
            background_tasks.add_task(os.unlink, temp_path)
        
        return {
            "success": True,
            "results": results,
            "total_files": len(audio_files),
            "successful_transcriptions": sum(1 for r in results if r["success"])
        }
        
    except Exception as e:
        logger.error(f"Batch transcription endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/models")
async def get_models():
    """
    Get list of available Whisper models.
    
    Returns:
        List of available model names and current model info
    """
    try:
        stt_service = get_stt_service()
        return {
            "success": True,
            "available_models": stt_service.get_available_models(),
            "current_model": stt_service.get_model_info()
        }
    except Exception as e:
        logger.error(f"Get models endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
async def get_stt_status():
    """
    Get STT service health status.
    
    Returns:
        Service status information
    """
    try:
        stt_service = get_stt_service()
        model_info = stt_service.get_model_info()
        
        return {
            "success": True,
            "service": "STT",
            "status": "healthy" if model_info["loaded"] else "unhealthy",
            "model_loaded": model_info["loaded"],
            "current_model": model_info["model_name"],
            "available_models": model_info["available_models"]
        }
    except Exception as e:
        logger.error(f"STT status endpoint error: {e}")
        return {
            "success": False,
            "service": "STT",
            "status": "error",
            "error": str(e)
        } 