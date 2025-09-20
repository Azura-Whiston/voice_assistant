#!/usr/bin/env python3
"""
Simple test client for the Piper TTS API.
This script tests the basic functionality of the TTS backend.
"""

import os
import sys
import json
import time
import argparse
import requests
from pathlib import Path

def test_voices_endpoint(base_url):
    """Test the /voices endpoint"""
    print("\n=== Testing /voices endpoint ===")
    try:
        response = requests.get(f"{base_url}/voices")
        if response.status_code == 200:
            voices = response.json().get("voices", [])
            print(f"Available voices: {len(voices)}")
            for voice in voices:
                print(f"- {voice['name']} ({voice.get('language', 'unknown')})")
            return voices
        else:
            print(f"Error: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        print(f"Error: {e}")
        return []

def test_tts_endpoint(base_url, text, voice=None):
    """Test the /tts endpoint"""
    print(f"\n=== Testing /tts endpoint with text: '{text}' ===")
    
    payload = {"text": text}
    if voice:
        payload["voice"] = voice
    
    try:
        start_time = time.time()
        response = requests.post(f"{base_url}/tts", json=payload)
        request_time = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            print(f"Success! Audio URL: {result['audio_url']}")
            print(f"Duration: {result['duration_ms']:.2f}ms")
            print(f"Cached: {result['cached']}")
            print(f"Request time: {request_time:.2f}s")
            
            # Download the audio file
            audio_url = f"{base_url}{result['audio_url']}"
            download_response = requests.get(audio_url)
            
            if download_response.status_code == 200:
                output_file = f"test_output_{int(time.time())}.wav"
                with open(output_file, "wb") as f:
                    f.write(download_response.content)
                print(f"Audio saved to: {output_file}")
                return output_file
            else:
                print(f"Failed to download audio: {download_response.status_code}")
                return None
        else:
            print(f"Error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def test_stream_endpoint(base_url, text, voice=None):
    """Test the /tts/stream endpoint"""
    print(f"\n=== Testing /tts/stream endpoint with text: '{text}' ===")
    
    payload = {"text": text}
    if voice:
        payload["voice"] = voice
    
    try:
        start_time = time.time()
        response = requests.post(f"{base_url}/tts/stream", json=payload, stream=True)
        request_time = time.time() - start_time
        
        if response.status_code == 200:
            output_file = f"test_stream_{int(time.time())}.wav"
            with open(output_file, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        f.write(chunk)
            
            print(f"Success! Audio streamed and saved to: {output_file}")
            print(f"Request time: {request_time:.2f}s")
            return output_file
        else:
            print(f"Error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def play_audio(file_path):
    """Play audio file if possible"""
    try:
        import sounddevice as sd
        import soundfile as sf
        
        data, samplerate = sf.read(file_path)
        sd.play(data, samplerate)
        sd.wait()
        print("Audio playback completed")
        return True
    except ImportError:
        print("sounddevice or soundfile not installed. Cannot play audio.")
        return False
    except Exception as e:
        print(f"Error playing audio: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Test the Piper TTS API")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL of the TTS API")
    parser.add_argument("--text", default="Hello, this is a test of the Piper TTS system.", help="Text to synthesize")
    parser.add_argument("--voice", help="Voice to use (optional)")
    parser.add_argument("--play", action="store_true", help="Play audio after synthesis")
    
    args = parser.parse_args()
    
    print(f"Testing TTS API at: {args.url}")
    
    # Test voices endpoint
    voices = test_voices_endpoint(args.url)
    
    # Use first voice if none specified
    voice = args.voice
    if not voice and voices:
        voice = voices[0]["name"]
        print(f"No voice specified, using: {voice}")
    
    # Test TTS endpoint
    output_file = test_tts_endpoint(args.url, args.text, voice)
    
    # Test streaming endpoint
    stream_file = test_stream_endpoint(args.url, args.text, voice)
    
    # Play audio if requested
    if args.play and output_file:
        print("\n=== Playing synthesized audio ===")
        play_audio(output_file)

if __name__ == "__main__":
    main()
