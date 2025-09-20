"""
Whisper utilities for speech-to-text functionality.
This module provides functions for transcribing audio using the Whisper model.
"""

import os
import io
import time
import logging
import tempfile
from pathlib import Path
from typing import Dict, Optional, Tuple, Union, BinaryIO

import numpy as np
import torch

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Global variables
whisper_models = {}
MODELS_DIR = os.getenv("MODELS_DIR", "models")
WHISPER_MODEL_NAME = os.getenv("WHISPER_MODEL", "small.en")

def load_whisper_model(model_name: str = WHISPER_MODEL_NAME):
    """
    Load a Whisper model for speech recognition.
    
    Args:
        model_name: The name of the Whisper model to load
        
    Returns:
        The loaded Whisper model
    """
    if model_name in whisper_models:
        return whisper_models[model_name]
    
    try:
        import whisper
    except ImportError:
        logger.error("Whisper not installed. Install with 'pip install openai-whisper'")
        raise ImportError("Whisper not installed")
    
    try:
        # Check if CUDA is available
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Whisper model {model_name} on {device}")
        
        # Load the model
        model = whisper.load_model(model_name, device=device)
        whisper_models[model_name] = model
        
        logger.info(f"Loaded Whisper model: {model_name}")
        return model
    except Exception as e:
        logger.error(f"Failed to load Whisper model {model_name}: {e}")
        raise

def transcribe_audio(
    audio_data: Union[bytes, BinaryIO, str],
    model_name: str = WHISPER_MODEL_NAME,
    language: Optional[str] = None,
    task: str = "transcribe"
) -> Dict:
    """
    Transcribe audio data using Whisper.
    
    Args:
        audio_data: Audio data as bytes, file-like object, or path to audio file
        model_name: The name of the Whisper model to use
        language: Language code (optional, Whisper will auto-detect if None)
        task: Task to perform (transcribe or translate)
        
    Returns:
        Dict containing the transcription results
    """
    start_time = time.time()
    
    # Load the model
    model = load_whisper_model(model_name)
    
    # Handle different input types
    temp_file = None
    try:
        # Load audio using soundfile instead of relying on Whisper's loader
        import soundfile as sf
        
        if isinstance(audio_data, bytes):
            # Create a temporary file for the audio data
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            temp_file.write(audio_data)
            temp_file.close()
            audio_path = temp_file.name
            # Load audio with soundfile
            audio_array, sample_rate = sf.read(audio_path)
        elif hasattr(audio_data, 'read'):
            # File-like object
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            temp_file.write(audio_data.read())
            temp_file.close()
            audio_path = temp_file.name
            # Load audio with soundfile
            audio_array, sample_rate = sf.read(audio_path)
        elif isinstance(audio_data, str):
            # Path to audio file
            audio_path = audio_data
            # Load audio with soundfile
            audio_array, sample_rate = sf.read(audio_path)
        else:
            raise ValueError("Invalid audio data type")
        
        logger.info(f"Loaded audio file with shape {audio_array.shape} and sample rate {sample_rate}")
        
        # Convert audio to mono if stereo
        if len(audio_array.shape) > 1 and audio_array.shape[1] > 1:
            audio_array = audio_array.mean(axis=1)
        
        # Convert to float32 if needed
        if audio_array.dtype != np.float32:
            audio_array = audio_array.astype(np.float32)
        
        # Transcribe the audio using the loaded audio array directly
        options = {
            "task": task,
            "verbose": False,
        }
        
        if language:
            options["language"] = language
        
        # Use the audio array directly instead of file path
        result = model.transcribe(audio_array, **options)
        
        # Calculate processing time
        processing_time = time.time() - start_time
        logger.info(f"Transcription completed in {processing_time:.2f} seconds")
        
        # Add processing time to result
        result["processing_time"] = processing_time
        
        return result
    
    except Exception as e:
        logger.error(f"Error transcribing audio: {e}")
        raise
    
    finally:
        # Clean up temporary file if created
        if temp_file and os.path.exists(temp_file.name):
            os.unlink(temp_file.name)

def unload_whisper_models():
    """
    Unload all Whisper models to free up memory.
    """
    global whisper_models
    
    if not whisper_models:
        return
    
    logger.info(f"Unloading {len(whisper_models)} Whisper models")
    
    # Clear the models dictionary
    whisper_models.clear()
    
    # Force garbage collection
    import gc
    gc.collect()
    
    # Clear CUDA cache if available
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        
    logger.info("Whisper models unloaded")
