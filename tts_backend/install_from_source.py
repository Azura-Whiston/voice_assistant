#!/usr/bin/env python3
"""
Install Piper TTS and dependencies from source.
This script clones and installs the required repositories directly.
"""

import os
import sys
import shutil
import subprocess
import tempfile
from pathlib import Path

def install_from_source():
    """Install Piper TTS and dependencies from source"""
    print("=== Installing Piper TTS and dependencies from source ===\n")
    
    # Create a temporary directory for cloning
    temp_dir = tempfile.mkdtemp()
    print(f"Using temporary directory: {temp_dir}")
    
    try:
        # Install basic dependencies
        print("Installing basic dependencies...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "numpy", "onnxruntime", "librosa", "scipy"
        ])
        
        # Clone piper-phonemize
        print("\nCloning piper-phonemize repository...")
        phonemize_dir = os.path.join(temp_dir, "piper-phonemize")
        subprocess.check_call([
            "git", "clone", "https://github.com/rhasspy/piper-phonemize.git", phonemize_dir
        ])
        
        # Install piper-phonemize
        print("\nInstalling piper-phonemize from source...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-e", phonemize_dir
        ])
        
        # Clone piper
        print("\nCloning piper repository...")
        piper_dir = os.path.join(temp_dir, "piper")
        subprocess.check_call([
            "git", "clone", "https://github.com/rhasspy/piper.git", piper_dir
        ])
        
        # Install piper
        print("\nInstalling piper from source...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-e", os.path.join(piper_dir, "src/python")
        ])
        
        # Verify installation
        print("\nVerifying installation...")
        try:
            # Try importing piper
            import_cmd = (
                "import piper; "
                "print(f'Piper TTS version: {piper.__version__}'); "
                "print('Piper TTS installed successfully!')"
            )
            subprocess.check_call([sys.executable, "-c", import_cmd])
            return True
        except (subprocess.CalledProcessError, ImportError) as e:
            print(f"Error verifying piper-tts: {e}")
            return False
    
    except subprocess.CalledProcessError as e:
        print(f"Error during installation: {e}")
        return False
    
    finally:
        # Clean up
        print(f"\nCleaning up temporary directory: {temp_dir}")
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    if install_from_source():
        print("\nInstallation successful! You can now run the TTS server with:")
        print("python simple_server.py")
        sys.exit(0)
    else:
        print("\nInstallation failed. Please check the error messages above.")
        sys.exit(1)
