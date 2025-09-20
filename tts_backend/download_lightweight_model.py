#!/usr/bin/env python3
"""
Download lightweight Piper TTS models suitable for free-tier hosting.
This script downloads the en_US-lessac-low model which requires only ~200-250MB RAM.
"""

import os
import sys
import requests
import hashlib
from pathlib import Path
from tqdm import tqdm

# Model information
MODELS = {
    "en_US-lessac-low": {
        "onnx_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx",
        "onnx_md5": "d6345fc14341f5a00d5c1fac2c3c5384",
        "config_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx.json",
        "config_md5": "8c2c440d0c481ab7763d568d04e73920",
    },
    "en_US-ryan-low": {
        "onnx_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/low/en_US-ryan-low.onnx",
        "onnx_md5": "a1d46f17aba9d74d5783b332aed00a6d",
        "config_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/low/en_US-ryan-low.onnx.json",
        "config_md5": "f98a41b7b3ab7e138f9dce76130e158f",
    },
    "en_US-lessac-medium": {
        "onnx_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
        "onnx_md5": "f5c6d1d5ddb9eabed5570a31a0c37096",
        "config_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
        "config_md5": "8c2c440d0c481ab7763d568d04e73920",
    }
}

def calculate_md5(file_path):
    """Calculate MD5 hash of a file"""
    md5_hash = hashlib.md5()
    with open(file_path, "rb") as f:
        # Read in chunks to handle large files
        for chunk in iter(lambda: f.read(4096), b""):
            md5_hash.update(chunk)
    return md5_hash.hexdigest()

def download_file(url, file_path):
    """Download a file with progress bar"""
    response = requests.get(url, stream=True)
    response.raise_for_status()
    
    total_size = int(response.headers.get('content-length', 0))
    block_size = 1024  # 1 Kibibyte
    
    with open(file_path, 'wb') as f, tqdm(
        desc=file_path.name,
        total=total_size,
        unit='iB',
        unit_scale=True,
        unit_divisor=1024,
    ) as bar:
        for data in response.iter_content(block_size):
            size = f.write(data)
            bar.update(size)

def main():
    """Download lightweight Piper TTS models"""
    # Create models directory
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    # Ask user which model to download
    print("Available lightweight models:")
    print("1. en_US-lessac-low (92MB, ~200-250MB RAM usage)")
    print("2. en_US-ryan-low (92MB, male voice)")
    print("3. en_US-lessac-medium (268MB, better quality)")
    
    choice = input("Enter your choice (1-3) [default: 1]: ").strip() or "1"
    
    model_name = {
        "1": "en_US-lessac-low",
        "2": "en_US-ryan-low",
        "3": "en_US-lessac-medium"
    }.get(choice)
    
    if not model_name:
        print("Invalid choice. Defaulting to en_US-lessac-low")
        model_name = "en_US-lessac-low"
    
    model_info = MODELS[model_name]
    
    # Download ONNX model
    onnx_path = models_dir / f"{model_name}.onnx"
    if onnx_path.exists():
        print(f"Model {onnx_path} already exists. Checking MD5...")
        if calculate_md5(onnx_path) == model_info["onnx_md5"]:
            print("MD5 matches. Skipping download.")
        else:
            print("MD5 mismatch. Re-downloading...")
            download_file(model_info["onnx_url"], onnx_path)
    else:
        print(f"Downloading {model_name}.onnx...")
        download_file(model_info["onnx_url"], onnx_path)
    
    # Download config file
    config_path = models_dir / f"{model_name}.onnx.json"
    if config_path.exists():
        print(f"Config {config_path} already exists. Checking MD5...")
        if calculate_md5(config_path) == model_info["config_md5"]:
            print("MD5 matches. Skipping download.")
        else:
            print("MD5 mismatch. Re-downloading...")
            download_file(model_info["config_url"], config_path)
    else:
        print(f"Downloading {model_name}.onnx.json...")
        download_file(model_info["config_url"], config_path)
    
    # Update environment variable
    print(f"\nModel {model_name} downloaded successfully!")
    print(f"To use this model, set the DEFAULT_VOICE environment variable to {model_name}")
    print("For Docker deployment, update your docker-compose.yml or Dockerfile:")
    print(f"  DEFAULT_VOICE={model_name}")
    
    # Update Dockerfile
    dockerfile_path = Path("Dockerfile")
    if dockerfile_path.exists():
        with open(dockerfile_path, "r") as f:
            dockerfile_content = f.read()
        
        if "DEFAULT_VOICE=" in dockerfile_content:
            print("\nWould you like to update the Dockerfile to use this model? (y/n)")
            update_dockerfile = input().strip().lower() == "y"
            
            if update_dockerfile:
                import re
                updated_content = re.sub(
                    r'ENV DEFAULT_VOICE=.*', 
                    f'ENV DEFAULT_VOICE={model_name}', 
                    dockerfile_content
                )
                
                with open(dockerfile_path, "w") as f:
                    f.write(updated_content)
                
                print("Dockerfile updated successfully!")
    
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nDownload cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
