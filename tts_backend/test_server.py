#!/usr/bin/env python3
"""
Test server for TTS API with simple GET endpoint
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os

# Initialize FastAPI app
app = FastAPI(
    title="Test TTS API",
    description="A test API for text-to-speech",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Test TTS API is running"}

@app.get("/tts")
async def text_to_speech_get(text: str):
    """Simple GET endpoint for TTS"""
    print(f"Received GET request with text: {text}")
    
    # Just return a mock response for testing
    return {
        "audio_url": "/audio/test.wav",
        "duration_ms": 1000,
        "cached": False,
        "text_received": text
    }

if __name__ == "__main__":
    uvicorn.run("test_server:app", host="0.0.0.0", port=8000, reload=True)
