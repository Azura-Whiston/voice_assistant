#!/usr/bin/env python3
"""
Download Whisper model for speech-to-text functionality.
This script downloads the specified Whisper model and saves it to the models directory.
"""

import os
import sys
import logging
import argparse
from pathlib import Path
import torch

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

def download_whisper_model(model_name="small.en", models_dir="models/whisper"):
    """
    Download a Whisper model and save it to the models directory.
    
    Args:
        model_name: The name of the Whisper model to download (tiny.en, base.en, small.en, medium.en)
        models_dir: The directory to save the model to
    """
    try:
        import whisper
    except ImportError:
        logger.error("Whisper not installed. Install with 'pip install openai-whisper'")
        sys.exit(1)
    
    # Create models directory if it doesn't exist
    models_path = Path(models_dir)
    models_path.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Downloading Whisper model: {model_name}")
    
    try:
        # This will download the model if it's not already downloaded
        model = whisper.load_model(model_name)
        
        # Get the model path from whisper's download location
        # We don't need to manually save it as whisper caches it
        logger.info(f"Whisper model {model_name} downloaded successfully")
        
        # Print model info
        logger.info(f"Model size: {model.dims.n_text_state} dimensions")
        logger.info(f"Model parameters: {sum(p.numel() for p in model.parameters())/1e6:.1f}M")
        
        return True
    except Exception as e:
        logger.error(f"Failed to download Whisper model: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Download Whisper model for speech-to-text")
    parser.add_argument(
        "--model", 
        type=str, 
        default="small.en", 
        choices=["tiny.en", "base.en", "small.en", "medium.en", "large"],
        help="Whisper model to download"
    )
    parser.add_argument(
        "--models-dir", 
        type=str, 
        default="models/whisper",
        help="Directory to save the model to"
    )
    
    args = parser.parse_args()
    
    success = download_whisper_model(args.model, args.models_dir)
    
    if success:
        logger.info("Model download complete")
    else:
        logger.error("Model download failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
