#!/usr/bin/env python3
"""
Helper script to run the Piper TTS backend using Docker.
This script builds and runs the Docker container with proper volume mounts.
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path

def check_docker_installed():
    """Check if Docker is installed and running"""
    try:
        subprocess.check_call(["docker", "--version"], stdout=subprocess.DEVNULL)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def run_docker():
    """Build and run the Docker container"""
    parser = argparse.ArgumentParser(description="Run Piper TTS Backend using Docker")
    parser.add_argument(
        "--model-dir", 
        default="d:/yesfile/StudentCurriculumDesigner/StudentCurriculumDesigner/tts-models/piper",
        help="Directory containing Piper TTS model files"
    )
    parser.add_argument(
        "--port", 
        default="8000",
        help="Port to bind the server to"
    )
    parser.add_argument(
        "--build-only",
        action="store_true",
        help="Only build the Docker image without running it"
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Build the Docker image without using cache"
    )
    
    args = parser.parse_args()
    
    # Check if Docker is installed
    if not check_docker_installed():
        print("Error: Docker is not installed or not running.")
        print("Please install Docker Desktop from https://www.docker.com/products/docker-desktop/")
        return 1
    
    # Create necessary directories
    Path("models").mkdir(exist_ok=True)
    Path("audio_cache").mkdir(exist_ok=True)
    
    # Copy model files if needed
    if not list(Path("models").glob("*.onnx")):
        print(f"No model files found in models directory. Copying from {args.model_dir}...")
        model_files = list(Path(args.model_dir).glob("*.onnx")) + list(Path(args.model_dir).glob("*.onnx.json"))
        
        if not model_files:
            print(f"No model files found in {args.model_dir}")
            return 1
        
        for file_path in model_files:
            target_path = Path("models") / file_path.name
            with open(file_path, "rb") as src, open(target_path, "wb") as dst:
                dst.write(src.read())
            print(f"Copied {file_path} to {target_path}")
        
        print(f"Setup complete! {len(model_files)} files copied to models directory")
    
    # Build Docker image
    print("Building Docker image...")
    build_cmd = ["docker", "build", "-t", "piper-tts-backend"]
    
    # Add no-cache flag if specified
    if args.no_cache:
        print("Building without cache...")
        build_cmd.append("--no-cache")
        
    # Add the build context
    build_cmd.append(".")
    
    try:
        subprocess.check_call(build_cmd)
        print("Docker image built successfully!")
    except subprocess.CalledProcessError as e:
        print(f"Error building Docker image: {e}")
        return 1
    
    if args.build_only:
        print("Build completed. Use 'docker run -p 8000:8000 -v ./models:/app/models -v ./audio_cache:/app/audio_cache piper-tts-backend' to run the container.")
        return 0
    
    # Run Docker container
    print(f"Running Docker container on port {args.port}...")
    
    # Get absolute paths for volume mounts
    models_dir = os.path.abspath("models")
    audio_cache_dir = os.path.abspath("audio_cache")
    
    run_cmd = [
        "docker", "run", "--rm", "-it",
        "-p", f"{args.port}:8000",
        "-v", f"{models_dir}:/app/models",
        "-v", f"{audio_cache_dir}:/app/audio_cache",
        "piper-tts-backend"
    ]
    
    try:
        subprocess.check_call(run_cmd)
        return 0
    except subprocess.CalledProcessError as e:
        print(f"Error running Docker container: {e}")
        return 1
    except KeyboardInterrupt:
        print("\nStopping Docker container...")
        return 0

if __name__ == "__main__":
    sys.exit(run_docker())
