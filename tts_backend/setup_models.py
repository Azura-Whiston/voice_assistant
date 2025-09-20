#!/usr/bin/env python3
"""
Setup script to copy Piper TTS models to the correct location.
This script helps with initial setup of the TTS backend.
"""

import os
import shutil
from pathlib import Path
import argparse

def setup_models(source_dir, target_dir="models"):
    """
    Copy Piper TTS model files from source directory to target directory.
    
    Args:
        source_dir: Directory containing Piper TTS model files
        target_dir: Target directory for model files (default: "models")
    """
    # Create target directory if it doesn't exist
    Path(target_dir).mkdir(exist_ok=True)
    
    # Find all .onnx and .onnx.json files in source directory
    source_path = Path(source_dir)
    model_files = list(source_path.glob("*.onnx")) + list(source_path.glob("*.onnx.json"))
    
    if not model_files:
        print(f"No model files found in {source_dir}")
        return
    
    # Copy files to target directory
    for file_path in model_files:
        target_path = Path(target_dir) / file_path.name
        shutil.copy2(file_path, target_path)
        print(f"Copied {file_path} to {target_path}")
    
    print(f"\nSetup complete! {len(model_files)} files copied to {target_dir}")
    print("You can now run the TTS backend with: uvicorn main:app --reload")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Setup Piper TTS models")
    parser.add_argument(
        "source_dir", 
        help="Directory containing Piper TTS model files"
    )
    parser.add_argument(
        "--target-dir", 
        default="models",
        help="Target directory for model files (default: models)"
    )
    
    args = parser.parse_args()
    setup_models(args.source_dir, args.target_dir)
