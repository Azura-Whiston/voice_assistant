# Piper TTS Backend

A lightweight backend service for text-to-speech conversion using Piper TTS models. This service provides real-time TTS capabilities with support for multiple audio formats and streaming options.

## Features

- Convert text to speech using Piper TTS models
- Support for multiple audio formats (WAV, MP3, OGG)
- Streaming audio directly to clients
- RTP streaming support for real-time applications
- Caching system to improve performance and reduce computational load
- Redis integration for distributed caching (optional)
- RESTful API with FastAPI

## Prerequisites

- Python 3.8+
- FFmpeg (for MP3/OGG conversion)
- Piper TTS models

## Installation

### Local Setup

1. Clone this repository or copy the files to your project directory

2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Install FFmpeg (required for MP3/OGG conversion):
   - Windows: Download from [FFmpeg website](https://ffmpeg.org/download.html) and add to PATH
   - Linux: `sudo apt-get install ffmpeg`
   - macOS: `brew install ffmpeg`

4. Create a `.env` file based on the `.env.example` template:
   ```bash
   cp .env.example .env
   ```

5. Place your Piper TTS models in the `models` directory:
   - Each model should have a `.onnx` file and a `.onnx.json` configuration file
   - The default model path is `models/en_GB-cori-medium.onnx`

### Docker Setup

1. Build the Docker image:
   ```bash
   docker build -t piper-tts-backend .
   ```

2. Run the container:
   ```bash
   docker run -p 8000:8000 -v $(pwd)/models:/app/models piper-tts-backend
   ```

## Usage

### API Endpoints

#### 1. Text to Speech

Convert text to speech and return an audio file URL.

```
POST /tts
```

Request body:
```json
{
  "text": "Hello, this is a test of the text to speech API.",
  "voice": "en_GB-cori-medium",
  "format": "mp3",
  "user_id": "user123",
  "question_type": "greeting"
}
```

Response:
```json
{
  "audio_url": "/audio/f8e7d6c5-4b3a-2c1d-0e9f-8a7b6c5d4e3f.mp3",
  "duration_ms": 2500.0,
  "cached": false,
  "format": "mp3"
}
```

#### 2. Stream Audio

Stream audio directly without saving to disk.

```
POST /tts/stream
```

Request body: Same as `/tts` endpoint.

Response: Audio stream in the requested format.

#### 3. RTP Streaming

Stream audio using RTP protocol for real-time applications.

```
POST /tts/rtp
```

Request body: Same as `/tts` endpoint.

Response: WebRTC session description for establishing an RTP connection.

#### 4. List Available Voices

Get a list of available voice models.

```
GET /voices
```

Response:
```json
{
  "voices": [
    {
      "name": "en_GB-cori-medium",
      "language": "en_GB",
      "sample_rate": 22050,
      "quality": "medium"
    }
  ]
}
```

#### 5. Get Audio File

Retrieve a generated audio file.

```
GET /audio/{filename}
```

Response: Audio file in the appropriate format.

## Configuration

The following environment variables can be configured:

- `MODELS_DIR`: Directory where Piper voice models are stored (default: `models`)
- `AUDIO_OUTPUT_DIR`: Directory where cached audio files are stored (default: `audio_cache`)
- `DEFAULT_VOICE`: Default voice to use if not specified (default: `en_GB-cori-medium`)
- `REDIS_URL`: Redis connection URL for distributed caching (optional)
- `CACHE_EXPIRATION`: Cache expiration time in seconds (default: 86400, i.e., 24 hours)

## Mobile Integration

To integrate with a mobile app:

1. Send text from the mobile app to the `/tts` endpoint
2. Receive the audio URL or stream the audio directly using the `/tts/stream` endpoint
3. For real-time applications with minimal latency, use the `/tts/rtp` endpoint

## Performance Considerations

- The first request for a voice model will take longer as the model needs to be loaded into memory
- Subsequent requests using the same voice will be faster
- Caching is enabled by default to improve performance for repeated requests
- For production use with high traffic, consider using Redis for distributed caching

## License

This project is licensed under the MIT License - see the LICENSE file for details.
