#!/usr/bin/env python3
"""
Setup script to create a Python 3.10 virtual environment for Piper TTS.
This script will check for Python 3.10, create a virtual environment,
and install all required dependencies.
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def check_python310():
    """Check if Python 3.10 is installed"""
    python_cmd = "py -3.10" if platform.system() == "Windows" else "python3.10"
    
    try:
        result = subprocess.run(
            [python_cmd, "--version"], 
            capture_output=True, 
            text=True
        )
        if "Python 3.10" in result.stdout:
            return python_cmd
        return None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

def setup_venv():
    """Setup Python 3.10 virtual environment"""
    print("=== Setting up Python 3.10 virtual environment for Piper TTS ===\n")
    
    # Check for Python 3.10
    python_cmd = check_python310()
    if not python_cmd:
        print("Error: Python 3.10 is not installed.")
        print("Please install Python 3.10 from https://www.python.org/downloads/release/python-3109/")
        return 1
    
    print(f"Found {python_cmd}")
    
    # Create virtual environment
    venv_dir = "venv_py310"
    if not Path(venv_dir).exists():
        print(f"\nCreating virtual environment in {venv_dir}...")
        try:
            subprocess.check_call([python_cmd, "-m", "venv", venv_dir])
        except subprocess.CalledProcessError as e:
            print(f"Error creating virtual environment: {e}")
            return 1
    else:
        print(f"\nVirtual environment already exists in {venv_dir}")
    
    # Get path to pip and python in virtual environment
    if platform.system() == "Windows":
        venv_python = os.path.join(venv_dir, "Scripts", "python.exe")
        venv_pip = os.path.join(venv_dir, "Scripts", "pip.exe")
        activate_cmd = os.path.join(venv_dir, "Scripts", "activate")
    else:
        venv_python = os.path.join(venv_dir, "bin", "python")
        venv_pip = os.path.join(venv_dir, "bin", "pip")
        activate_cmd = os.path.join(venv_dir, "bin", "activate")
    
    # Upgrade pip
    print("\nUpgrading pip in virtual environment...")
    try:
        subprocess.check_call([venv_python, "-m", "pip", "install", "--upgrade", "pip"])
    except subprocess.CalledProcessError as e:
        print(f"Error upgrading pip: {e}")
        return 1
    
    # Install dependencies
    print("\nInstalling dependencies...")
    try:
        # Core dependencies
        subprocess.check_call([
            venv_pip, "install", 
            "fastapi==0.104.1",
            "uvicorn==0.23.2",
            "pydantic==2.4.2",
            "python-multipart==0.0.6",
            "numpy==1.24.3",
            "onnxruntime==1.15.1",
            "soundfile==0.12.1",
            "redis==5.0.1",
            "python-dotenv==1.0.0",
            "pydub==0.25.1"
        ])
        
        # Piper TTS dependencies
        print("\nInstalling Piper TTS dependencies...")
        subprocess.check_call([
            venv_pip, "install",
            "piper-phonemize==1.1.0",
            "piper-tts==1.2.0"
        ])
        
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        return 1
    
    # Verify installation
    print("\nVerifying Piper TTS installation...")
    try:
        verify_cmd = "import piper; print(f'Piper TTS version: {piper.__version__}'); print('Piper TTS installed successfully!')"
        subprocess.check_call([venv_python, "-c", verify_cmd])
    except subprocess.CalledProcessError as e:
        print(f"Error verifying Piper TTS: {e}")
        return 1
    
    # Success message
    print("\n=== Setup completed successfully! ===")
    print(f"\nTo activate the virtual environment, run:")
    if platform.system() == "Windows":
        print(f"    {venv_dir}\\Scripts\\activate")
    else:
        print(f"    source {venv_dir}/bin/activate")
    
    print("\nTo run the server:")
    if platform.system() == "Windows":
        print(f"    {venv_dir}\\Scripts\\python simple_server.py")
    else:
        print(f"    {venv_dir}/bin/python simple_server.py")
    
    return 0

if __name__ == "__main__":
    sys.exit(setup_venv())
