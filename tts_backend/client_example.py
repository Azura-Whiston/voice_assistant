#!/usr/bin/env python3
"""
Example client for the Piper TTS Backend.
This script demonstrates how to use the TTS API endpoints, including RTP streaming.
"""

import os
import sys
import json
import asyncio
import argparse
from pathlib import Path
import requests
import sounddevice as sd
import soundfile as sf
import numpy as np

# For WebRTC/RTP streaming
try:
    from aiortc import RTCPeerConnection, RTCSessionDescription
    from aiortc.contrib.media import MediaPlayer, MediaRecorder
    AIORTC_AVAILABLE = True
except ImportError:
    print("Warning: aiortc not installed. RTP streaming will not be available.")
    print("Install with: pip install aiortc")
    AIORTC_AVAILABLE = False

class TtsClient:
    """Client for the Piper TTS Backend"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        
    def list_voices(self):
        """List available voices"""
        response = requests.get(f"{self.base_url}/voices")
        return response.json()
    
    def text_to_speech(self, text, voice=None, audio_format="mp3", user_id=None, question_type=None):
        """Convert text to speech and return audio file URL"""
        payload = {
            "text": text,
            "format": audio_format
        }
        
        if voice:
            payload["voice"] = voice
        if user_id:
            payload["user_id"] = user_id
        if question_type:
            payload["question_type"] = question_type
            
        response = requests.post(f"{self.base_url}/tts", json=payload)
        return response.json()
    
    def stream_tts(self, text, voice=None, audio_format="mp3", output_file=None):
        """Stream audio directly and optionally save to file"""
        payload = {
            "text": text,
            "format": audio_format
        }
        
        if voice:
            payload["voice"] = voice
            
        response = requests.post(
            f"{self.base_url}/tts/stream", 
            json=payload,
            stream=True
        )
        
        if response.status_code == 200:
            if output_file:
                with open(output_file, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                return {"success": True, "file": output_file}
            else:
                # Return the content for direct playback
                return {"success": True, "content": response.content}
        else:
            return {"success": False, "error": response.text}
    
    def download_audio(self, audio_url, output_file=None):
        """Download audio file from the provided URL"""
        full_url = f"{self.base_url}{audio_url}"
        response = requests.get(full_url)
        
        if response.status_code == 200:
            if output_file:
                with open(output_file, 'wb') as f:
                    f.write(response.content)
                return {"success": True, "file": output_file}
            else:
                return {"success": True, "content": response.content}
        else:
            return {"success": False, "error": response.text}
    
    async def rtp_stream(self, text, voice=None):
        """Stream audio using RTP protocol"""
        if not AIORTC_AVAILABLE:
            print("Error: aiortc library not available. Cannot use RTP streaming.")
            return {"success": False, "error": "aiortc not installed"}
        
        payload = {"text": text}
        if voice:
            payload["voice"] = voice
            
        # Get the SDP offer from the server
        response = requests.post(f"{self.base_url}/tts/rtp", json=payload)
        if response.status_code != 200:
            return {"success": False, "error": response.text}
        
        offer_data = response.json()
        
        # Create a peer connection
        pc = RTCPeerConnection()
        
        # Set up media recorder
        recorder = MediaRecorder("received_audio.wav")
        
        @pc.on("track")
        async def on_track(track):
            print(f"Receiving {track.kind} track")
            recorder.addTrack(track)
            await recorder.start()
        
        # Set the remote description
        await pc.setRemoteDescription(
            RTCSessionDescription(sdp=offer_data["sdp"], type=offer_data["type"])
        )
        
        # Create an answer
        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)
        
        # Print the local description for debugging
        print(f"Local SDP:\n{pc.localDescription.sdp}")
        
        # Wait for the audio to finish
        await asyncio.sleep(10)  # Adjust based on expected audio length
        
        # Close the connection and recorder
        await recorder.stop()
        await pc.close()
        
        return {"success": True, "file": "received_audio.wav"}

async def main():
    parser = argparse.ArgumentParser(description="Piper TTS Client Example")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL of the TTS server")
    parser.add_argument("--text", default="Hello, this is a test of the text to speech API.", help="Text to convert to speech")
    parser.add_argument("--voice", help="Voice to use (optional)")
    parser.add_argument("--format", default="mp3", choices=["wav", "mp3", "ogg"], help="Audio format")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--method", default="tts", choices=["tts", "stream", "rtp"], help="API method to use")
    parser.add_argument("--list-voices", action="store_true", help="List available voices")
    
    args = parser.parse_args()
    
    client = TtsClient(args.url)
    
    if args.list_voices:
        voices = client.list_voices()
        print("Available voices:")
        for voice in voices.get("voices", []):
            print(f"  - {voice['name']} ({voice['language']})")
        return
    
    if args.method == "tts":
        print(f"Converting text to speech: '{args.text}'")
        result = client.text_to_speech(args.text, args.voice, args.format)
        print(f"Result: {json.dumps(result, indent=2)}")
        
        if "audio_url" in result:
            output_file = args.output or f"output.{args.format}"
            download_result = client.download_audio(result["audio_url"], output_file)
            
            if download_result["success"]:
                print(f"Audio saved to {output_file}")
                # Play the audio if possible
                try:
                    data, samplerate = sf.read(output_file)
                    sd.play(data, samplerate)
                    sd.wait()
                except Exception as e:
                    print(f"Could not play audio: {e}")
            else:
                print(f"Error downloading audio: {download_result.get('error')}")
    
    elif args.method == "stream":
        print(f"Streaming text to speech: '{args.text}'")
        output_file = args.output or f"output_stream.{args.format}"
        result = client.stream_tts(args.text, args.voice, args.format, output_file)
        
        if result["success"]:
            print(f"Audio saved to {output_file}")
            # Play the audio if possible
            try:
                data, samplerate = sf.read(output_file)
                sd.play(data, samplerate)
                sd.wait()
            except Exception as e:
                print(f"Could not play audio: {e}")
        else:
            print(f"Error streaming audio: {result.get('error')}")
    
    elif args.method == "rtp":
        if not AIORTC_AVAILABLE:
            print("Error: aiortc library not available. Cannot use RTP streaming.")
            return
            
        print(f"RTP streaming text to speech: '{args.text}'")
        result = await client.rtp_stream(args.text, args.voice)
        
        if result["success"]:
            print(f"Audio received and saved to {result['file']}")
            # Play the audio if possible
            try:
                data, samplerate = sf.read(result["file"])
                sd.play(data, samplerate)
                sd.wait()
            except Exception as e:
                print(f"Could not play audio: {e}")
        else:
            print(f"Error with RTP streaming: {result.get('error')}")

if __name__ == "__main__":
    asyncio.run(main())
