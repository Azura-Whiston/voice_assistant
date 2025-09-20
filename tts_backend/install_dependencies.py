#!/usr/bin/env python3
"""
Installation script for Piper TTS Backend dependencies.
This script installs all required Python packages and system dependencies.
"""

import os
import sys
import subprocess
import platform

def install_dependencies():
    """Install all required Python packages"""
    print("Installing Python dependencies...")
    
    # Check if pip is available
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "--version"])
    except subprocess.CalledProcessError:
        print("Error: pip is not installed or not in PATH. Please install pip first.")
        return False
    
    # Install Python dependencies
    try:
        print("Installing packages from requirements.txt...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
    except subprocess.CalledProcessError as e:
        print(f"Error installing packages: {e}")
        return False
    
    # Special handling for soundfile on Windows
    if platform.system() == "Windows":
        try:
            print("Installing soundfile with PySoundFile backend...")
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "PySoundFile"
            ])
        except subprocess.CalledProcessError as e:
            print(f"Warning: Could not install PySoundFile: {e}")
            print("You may need to install libsndfile manually.")
    
    print("\nAll Python dependencies installed successfully!")
    
    # Check for system dependencies
    if platform.system() == "Windows":
        print("\nNOTE: For MP3 conversion, you need to install FFmpeg:")
        print("1. Download FFmpeg from https://ffmpeg.org/download.html")
        print("2. Extract the files to a folder (e.g., C:\\ffmpeg)")
        print("3. Add the bin folder to your PATH environment variable")
        print("   (e.g., C:\\ffmpeg\\bin)")
    elif platform.system() == "Linux":
        print("\nNOTE: For MP3 conversion, you need to install FFmpeg:")
        print("sudo apt-get update && sudo apt-get install -y ffmpeg libsndfile1")
    elif platform.system() == "Darwin":  # macOS
        print("\nNOTE: For MP3 conversion, you need to install FFmpeg:")
        print("brew install ffmpeg")
    
    return True

def main():
    """Main function"""
    print("=== Piper TTS Backend Dependency Installer ===\n")
    
    if install_dependencies():
        print("\nSetup complete! You can now run the server with:")
        print("python run_server.py")
        return 0
    else:
        print("\nSetup failed. Please check the error messages above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
