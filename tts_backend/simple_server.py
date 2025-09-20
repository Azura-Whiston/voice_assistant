#!/usr/bin/env python3
"""
Simple TTS Backend Server using Piper TTS.
This is a simplified version with minimal dependencies.
"""

import os
import io
import json
import uuid
import wave
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from fastapi import FastAPI, HTTPException, Request, File, UploadFile, Form
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Simple Piper TTS API",
    description="A lightweight API for text-to-speech using Piper",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
MODELS_DIR = os.getenv("MODELS_DIR", "models")
AUDIO_OUTPUT_DIR = os.getenv("AUDIO_OUTPUT_DIR", "audio_cache")
DEFAULT_VOICE = os.getenv("DEFAULT_VOICE", "en_US-lessac-low")

# Create directories if they don't exist
Path(MODELS_DIR).mkdir(exist_ok=True)
Path(AUDIO_OUTPUT_DIR).mkdir(exist_ok=True)

# Voice models cache
voice_models = {}

# Pydantic models
class TTSRequest(BaseModel):
    text: str
    voice: Optional[str] = DEFAULT_VOICE
    user_id: Optional[str] = None
    question_type: Optional[str] = None

class TTSResponse(BaseModel):
    audio_url: str
    duration_ms: float
    cached: bool

def load_voice_model(voice_name: str):
    """Load a Piper voice model"""
    if voice_name in voice_models:
        return voice_models[voice_name]
    
    # Look for model files
    model_path = Path(MODELS_DIR) / f"{voice_name}.onnx"
    config_path = Path(MODELS_DIR) / f"{voice_name}.onnx.json"
    
    if not model_path.exists() or not config_path.exists():
        raise HTTPException(
            status_code=404, 
            detail=f"Voice model {voice_name} not found. Please ensure the model files exist in the models directory."
        )
    
    try:
        # Import piper here to avoid dependency issues
        from piper import PiperVoice
        
        # Load the model
        voice = PiperVoice.load(str(model_path), str(config_path))
        voice_models[voice_name] = voice
        logger.info(f"Loaded voice model: {voice_name}")
        return voice
    except ImportError:
        logger.error("Failed to import piper-tts. Please install it with: pip install piper-tts")
        raise HTTPException(
            status_code=500,
            detail="piper-tts not installed. Please install it with: pip install piper-tts"
        )
    except Exception as e:
        logger.error(f"Failed to load voice model {voice_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to load voice model: {str(e)}"
        )

def generate_cache_key(text: str, voice: str, user_id: Optional[str] = None, question_type: Optional[str] = None) -> str:
    """Generate a cache key for the TTS request"""
    key_parts = [text, voice]
    if user_id:
        key_parts.append(user_id)
    if question_type:
        key_parts.append(question_type)
    return ":".join(key_parts)

def check_cache(cache_key: str) -> Optional[str]:
    """Check if audio is cached"""
    # Check file system cache
    cache_filename = f"{hash(cache_key)}.wav"
    audio_path = Path(AUDIO_OUTPUT_DIR) / cache_filename
    if audio_path.exists():
        logger.info(f"File system cache hit for key: {cache_key}")
        return str(audio_path)
    
    return None

def synthesize_speech(text: str, voice_name: str) -> tuple:
    """Synthesize speech from text using Piper"""
    # Load the voice model
    voice = load_voice_model(voice_name)
    
    try:
        # Create a temporary file path for WAV output
        temp_wav_path = os.path.join(AUDIO_OUTPUT_DIR, f"temp_{uuid.uuid4()}.wav")
        
        # Get the sample rate - try different attribute paths based on Piper version
        sample_rate = 22050  # Default sample rate
        try:
            if hasattr(voice, 'config') and hasattr(voice.config, 'audio'):
                sample_rate = voice.config.audio.sample_rate
            elif hasattr(voice, 'sample_rate'):
                sample_rate = voice.sample_rate
            elif hasattr(voice, 'config') and hasattr(voice.config, 'sample_rate'):
                sample_rate = voice.config.sample_rate
            logger.info(f"Using sample rate: {sample_rate}")
        except Exception as e:
            logger.warning(f"Could not determine sample rate from model, using default: {e}")
        
        # Create a WAV file and pass it directly to Piper's synthesize method
        with wave.open(temp_wav_path, 'wb') as wav_file:
            # Configure the WAV file parameters
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)  # Set sample rate explicitly
            
            # Synthesize directly to the WAV file
            voice.synthesize(text, wav_file)
        
        # Read the audio data from the temporary file
        audio_array, _ = sf.read(temp_wav_path)
        
        # Convert to float32 if needed
        if audio_array.dtype != np.float32:
            audio_array = audio_array.astype(np.float32)
            if np.max(np.abs(audio_array)) > 1.0:
                audio_array = audio_array / 32767.0
        
        # Clean up the temporary file
        try:
            os.remove(temp_wav_path)
        except Exception as e:
            logger.warning(f"Failed to remove temporary file {temp_wav_path}: {e}")
        
        # Calculate duration
        duration_ms = (len(audio_array) / sample_rate) * 1000
        
        return audio_array, sample_rate, duration_ms
    except Exception as e:
        logger.error(f"Speech synthesis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Speech synthesis failed: {str(e)}"
        )

@app.get("/")
async def root():
    return {"message": "Simple Piper TTS API is running"}

@app.get("/voices")
async def list_voices():
    """List available voice models"""
    voices = []
    
    # Check models directory
    for file in Path(MODELS_DIR).glob("*.onnx"):
        config_file = Path(str(file) + ".json")
        if config_file.exists():
            voice_name = file.stem
            
            # Try to load config to get language info
            try:
                with open(config_file, "r") as f:
                    config = json.load(f)
                    
                voice_info = {
                    "name": voice_name,
                    "language": config.get("language", {}).get("code", "unknown"),
                    "sample_rate": config.get("audio", {}).get("sample_rate", 22050),
                    "quality": config.get("audio", {}).get("quality", "medium"),
                }
                voices.append(voice_info)
            except Exception as e:
                logger.error(f"Failed to load voice config for {voice_name}: {e}")
                voices.append({"name": voice_name, "language": "unknown"})
    
    return {"voices": voices}

@app.post("/tts", response_model=TTSResponse)
async def text_to_speech(request: TTSRequest):
    """Convert text to speech and return audio file URL (POST method)"""
    return await _process_tts_request(request)

@app.get("/tts", response_model=TTSResponse)
async def text_to_speech_get(text: str, voice: str = DEFAULT_VOICE, user_id: Optional[str] = None, question_type: Optional[str] = None):
    """Convert text to speech and return audio file URL (GET method)"""
    logger.info(f"GET /tts request received with text: {text}")
    request = TTSRequest(
        text=text,
        voice=voice,
        user_id=user_id,
        question_type=question_type
    )
    return await _process_tts_request(request)

async def _process_tts_request(request: TTSRequest):
    """Convert text to speech and return audio file URL"""
    # Generate cache key
    cache_key = generate_cache_key(
        request.text, 
        request.voice, 
        request.user_id, 
        request.question_type
    )
    
    # Check cache
    cached_path = check_cache(cache_key)
    if cached_path:
        # Get audio duration (estimate based on file size)
        try:
            file_size = os.path.getsize(cached_path)
            # Rough estimate: 16-bit mono at 22050Hz
            duration_ms = (file_size / 2 / 22050) * 1000
        except Exception as e:
            logger.error(f"Error getting audio duration: {e}")
            duration_ms = 0
            
        return TTSResponse(
            audio_url=f"/audio/{Path(cached_path).name}",
            duration_ms=duration_ms,
            cached=True
        )
    
    # Synthesize speech
    audio_array, sample_rate, duration_ms = synthesize_speech(request.text, request.voice)
    
    # Save audio to WAV file
    filename = f"{uuid.uuid4()}.wav"
    audio_path = str(Path(AUDIO_OUTPUT_DIR) / filename)
    
    # Save as WAV using wave module
    with wave.open(audio_path, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        import numpy as np
        wav_file.writeframes((audio_array * 32767).astype(np.int16).tobytes())
    
    return TTSResponse(
        audio_url=f"/audio/{filename}",
        duration_ms=duration_ms,
        cached=False
    )

@app.get("/audio/{filename}")
async def get_audio(filename: str):
    """Serve audio file"""
    file_path = Path(AUDIO_OUTPUT_DIR) / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    
    return FileResponse(
        path=str(file_path),
        media_type="audio/wav",
        filename=filename
    )

@app.post("/tts/stream")
async def stream_tts(request: TTSRequest):
    """Stream audio directly without saving to disk (for real-time applications)"""
    # Synthesize speech
    audio_array, sample_rate, _ = synthesize_speech(request.text, request.voice)
    
    # Convert to WAV format in memory
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        import numpy as np
        wav_file.writeframes((audio_array * 32767).astype(np.int16).tobytes())
    
    wav_buffer.seek(0)
    
    # Stream the audio
    return StreamingResponse(
        content=wav_buffer,
        media_type="audio/wav"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("simple_server:app", host="0.0.0.0", port=8001, reload=True)
