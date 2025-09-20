#!/usr/bin/env python3
"""
Helper script to run the Piper TTS backend server.
This script sets up the environment and starts the server.
"""

import os
import sys
import argparse
import shutil
import subprocess
from pathlib import Path

def copy_model_files(source_dir, target_dir="models"):
    """Copy model files from source directory to target directory"""
    # Create target directory if it doesn't exist
    Path(target_dir).mkdir(exist_ok=True)
    
    # Find all .onnx and .onnx.json files in source directory
    source_path = Path(source_dir)
    model_files = list(source_path.glob("*.onnx")) + list(source_path.glob("*.onnx.json"))
    
    if not model_files:
        print(f"No model files found in {source_dir}")
        return False
    
    # Copy files to target directory
    for file_path in model_files:
        target_path = Path(target_dir) / file_path.name
        shutil.copy2(file_path, target_path)
        print(f"Copied {file_path} to {target_path}")
    
    print(f"Setup complete! {len(model_files)} files copied to {target_dir}")
    return True

def main():
    parser = argparse.ArgumentParser(description="Run Piper TTS Backend Server")
    parser.add_argument(
        "--model-dir", 
        default="d:/yesfile/StudentCurriculumDesigner/StudentCurriculumDesigner/tts-models/piper",
        help="Directory containing Piper TTS model files"
    )
    parser.add_argument(
        "--host", 
        default="0.0.0.0",
        help="Host to bind the server to"
    )
    parser.add_argument(
        "--port", 
        default="8000",
        help="Port to bind the server to"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development"
    )
    
    args = parser.parse_args()
    
    # Create necessary directories
    Path("models").mkdir(exist_ok=True)
    Path("audio_cache").mkdir(exist_ok=True)
    
    # Copy model files if needed
    if not list(Path("models").glob("*.onnx")):
        print(f"No model files found in models directory. Copying from {args.model_dir}...")
        if not copy_model_files(args.model_dir):
            print("Failed to copy model files. Please check the model directory.")
            return 1
    
    # Create .env file if it doesn't exist
    env_file = Path(".env")
    if not env_file.exists():
        with open(env_file, "w") as f:
            f.write(f"MODELS_DIR=models\n")
            f.write(f"AUDIO_OUTPUT_DIR=audio_cache\n")
            f.write(f"DEFAULT_VOICE=en_GB-cori-medium\n")
    
    # Run the server
    reload_arg = "--reload" if args.reload else ""
    cmd = f"uvicorn main:app --host {args.host} --port {args.port} {reload_arg}"
    
    print(f"Starting server with command: {cmd}")
    return subprocess.call(cmd, shell=True)

if __name__ == "__main__":
    sys.exit(main())
