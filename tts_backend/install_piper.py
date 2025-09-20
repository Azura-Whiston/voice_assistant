#!/usr/bin/env python3
"""
Focused installer for Piper TTS dependencies.
This script installs the minimal set of dependencies needed for Piper TTS.
"""

import os
import sys
import subprocess
import platform

def install_piper():
    """Install Piper TTS and its dependencies"""
    print("=== Installing Piper TTS and dependencies ===\n")
    
    # Get Python version
    python_version = sys.version_info
    print(f"Python version: {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # For Python 3.12, we need to use the latest versions
    if python_version.major == 3 and python_version.minor >= 12:
        print("Python 3.12+ detected, using latest compatible versions...")
        
        # Install latest numpy
        print("Installing latest numpy...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "numpy"
            ])
            print("Latest numpy installed successfully!\n")
        except subprocess.CalledProcessError as e:
            print(f"Error installing numpy: {e}")
            return False
        
        # Install latest onnxruntime
        print("Installing latest onnxruntime...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "onnxruntime"
            ])
            print("Latest onnxruntime installed successfully!\n")
        except subprocess.CalledProcessError as e:
            print(f"Error installing onnxruntime: {e}")
            return False
        
        # Install piper-phonemize first with specific version
        print("Installing piper-phonemize dependency...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "piper-phonemize==1.1.0"
            ])
            print("piper-phonemize installed successfully!\n")
        except subprocess.CalledProcessError as e:
            print(f"Error installing piper-phonemize: {e}")
            print("Trying alternative approach...")
        
        # Install piper-tts with specific version
        print("Installing piper-tts...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "piper-tts==1.2.0", "--no-deps"
            ])
            print("piper-tts installed successfully!\n")
            
            # Now install remaining dependencies
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "librosa", "scipy"
            ])
            print("Additional dependencies installed successfully!\n")
        except subprocess.CalledProcessError as e:
            print(f"Error installing piper-tts: {e}")
            return False
    else:
        # For older Python versions, use specific versions
        # Install numpy
        print("Installing numpy...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "numpy==1.24.3"
            ])
            print("Numpy installed successfully!\n")
        except subprocess.CalledProcessError as e:
            print(f"Error installing numpy: {e}")
            return False
        
        # Install onnxruntime
        print("Installing onnxruntime...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "onnxruntime==1.15.1"
            ])
            print("onnxruntime installed successfully!\n")
        except subprocess.CalledProcessError as e:
            print(f"Error installing onnxruntime: {e}")
            return False
        
        # Install piper-tts
        print("Installing piper-tts...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "piper-tts==1.2.0"
            ])
            print("piper-tts installed successfully!\n")
        except subprocess.CalledProcessError as e:
            print(f"Error installing piper-tts: {e}")
            return False
    
    # Verify piper-tts installation
    print("Verifying piper-tts installation...")
    try:
        # Try importing piper
        import_cmd = (
            "import piper; "
            "print(f'Piper TTS version: {piper.__version__}'); "
            "print('Piper TTS installed successfully!')"
        )
        subprocess.check_call([sys.executable, "-c", import_cmd])
    except (subprocess.CalledProcessError, ImportError) as e:
        print(f"Error verifying piper-tts: {e}")
        return False
    
    print("\nAll dependencies installed successfully!")
    return True

if __name__ == "__main__":
    if install_piper():
        print("\nYou can now run the TTS server with:")
        print("python simple_server.py")
        sys.exit(0)
    else:
        print("\nInstallation failed. Please check the error messages above.")
        sys.exit(1)
