# Voice Assistant Backend

A FastAPI-based backend server providing Speech-to-Text (STT), Text-to-Speech (TTS), and API plugin capabilities for voice assistant applications.

## Features

- **Speech-to-Text (STT)**: Local Whisper integration with audio preprocessing
- **Text-to-Speech (TTS)**: Google TTS (gTTS) with caching and multiple language support
- **API Plugin System**: Extensible plugin architecture for custom functionality
- **API Key Management**: Secure API key generation and validation
- **Docker Support**: Containerized deployment with Docker and Docker Compose
- **ngrok Integration**: Easy internet exposure for testing and development

## Technology Stack

- **Backend Framework**: FastAPI (Python)
- **STT Engine**: Whisper (OpenAI) - Local deployment
- **TTS Engine**: Google TTS (gTTS)
- **Audio Processing**: FFmpeg
- **Containerization**: Docker & Docker Compose
- **Tunneling**: ngrok

## Quick Start

### Option 1: Docker (Recommended)

1. **Clone and navigate to the project:**
   ```bash
   cd voice_assistant_backend
   ```

2. **Build and run with Docker Compose:**
   ```bash
   docker-compose up --build
   ```

3. **Access the API:**
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/health

### Option 2: Local Development

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Access the API:**
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs

## API Endpoints

### Core Endpoints
- `GET /` - Root endpoint with service information
- `GET /health` - Health check
- `GET /docs` - Interactive API documentation

### Speech-to-Text (STT)
- `POST /api/v1/stt/transcribe` - Transcribe single audio file
- `POST /api/v1/stt/batch` - Batch audio transcription
- `GET /api/v1/stt/models` - List available Whisper models
- `GET /api/v1/stt/status` - STT service status

### Text-to-Speech (TTS)
- `POST /api/v1/tts/synthesize` - Synthesize text to speech (returns audio file)
- `POST /api/v1/tts/synthesize-info` - Get synthesis info without audio
- `POST /api/v1/tts/batch` - Batch text synthesis
- `GET /api/v1/tts/voices` - List available voices
- `GET /api/v1/tts/languages` - List supported languages
- `GET /api/v1/tts/status` - TTS service status

### Plugins
- `POST /api/v1/plugins/register` - Register new plugin
- `POST /api/v1/plugins/{plugin_id}/execute` - Execute plugin
- `GET /api/v1/plugins/list` - List registered plugins
- `GET /api/v1/plugins/{plugin_id}/config` - Get plugin configuration
- `PUT /api/v1/plugins/{plugin_id}/config` - Update plugin configuration
- `GET /api/v1/plugins/status` - Plugins service status

### Authentication
- `POST /api/v1/auth/generate-key` - Generate new API key
- `GET /api/v1/auth/keys` - List user's API keys
- `DELETE /api/v1/auth/keys/{api_key}` - Revoke API key
- `GET /api/v1/auth/validate` - Validate API key

## Usage Examples

### STT Example (Python)
```python
import requests

# Transcribe audio file
with open('audio.wav', 'rb') as f:
    files = {'audio_file': f}
    response = requests.post('http://localhost:8000/api/v1/stt/transcribe', files=files)
    result = response.json()
    print(f"Transcription: {result['text']}")
```

### TTS Example (Python)
```python
import requests

# Synthesize text to speech
data = {
    "text": "Hello, this is a test message.",
    "language": "en",
    "slow": False
}
response = requests.post('http://localhost:8000/api/v1/tts/synthesize', json=data)

# Save audio file
with open('output.mp3', 'wb') as f:
    f.write(response.content)
```

### API Key Example (Python)
```python
import requests

# Generate API key
data = {
    "user_id": "my_user",
    "permissions": ["read", "write"]
}
response = requests.post('http://localhost:8000/api/v1/auth/generate-key', json=data)
api_key = response.json()['api_key']

# Use API key in requests
headers = {'Authorization': f'Bearer {api_key}'}
response = requests.get('http://localhost:8000/api/v1/stt/status', headers=headers)
```

## Internet Exposure with ngrok

To expose your local backend to the internet:

1. **Get ngrok auth token** (optional but recommended):
   - Sign up at https://ngrok.com
   - Get your auth token from the dashboard

2. **Set environment variable:**
   ```bash
   export NGROK_AUTHTOKEN=your_ngrok_auth_token
   ```

3. **Run with ngrok tunnel:**
   ```bash
   docker-compose --profile tunnel up --build
   ```

4. **Access ngrok dashboard:**
   - Visit http://localhost:4040 to see the ngrok dashboard
   - Copy the public URL (e.g., https://abc123.ngrok.io)

5. **Use the public URL:**
   - Replace `localhost:8000` with your ngrok URL in API calls
   - Example: `https://abc123.ngrok.io/api/v1/tts/synthesize`

## Testing

Run the test suite to verify everything is working:

```bash
python test_backend.py
```

## Configuration

### Environment Variables
- `NGROK_AUTHTOKEN` - ngrok authentication token (optional)

### Audio Cache
- Audio files are cached in the `audio_cache/` directory
- Cached files are reused for identical TTS requests
- Cache is persisted across container restarts

### Whisper Models
- Models are downloaded automatically on first use
- Available models: tiny, base, small, medium, large
- Default model: base (good balance of speed and accuracy)

## Development

### Project Structure
```
voice_assistant_backend/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── database.py          # Database setup
│   ├── models/              # Data models
│   ├── services/            # Business logic services
│   ├── api/                 # API endpoints
│   ├── core/                # Core utilities
│   └── plugins/             # Plugin system
├── models/                  # AI models storage
├── audio_cache/             # TTS audio cache
├── tests/                   # Test files
├── docs/                    # Documentation
├── requirements.txt         # Python dependencies
├── Dockerfile              # Docker configuration
├── docker-compose.yml      # Docker Compose setup
└── README.md               # This file
```

### Adding New Plugins
1. Create a new plugin class in `app/plugins/`
2. Implement the required interface
3. Register the plugin via the API
4. Execute the plugin using the plugin endpoints

## Troubleshooting

### Common Issues

1. **FFmpeg not found:**
   - Ensure FFmpeg is installed in the Docker container
   - The Dockerfile includes FFmpeg installation

2. **Whisper model download issues:**
   - Check internet connection
   - Models are downloaded on first use
   - Consider using a smaller model (tiny, base) for faster startup

3. **TTS synthesis fails:**
   - Check internet connection (gTTS requires internet)
   - Verify language code is supported
   - Check audio cache directory permissions

4. **Docker build fails:**
   - Ensure Docker and Docker Compose are installed
   - Check available disk space
   - Try rebuilding: `docker-compose build --no-cache`

### Logs
- Docker logs: `docker-compose logs backend`
- Follow logs: `docker-compose logs -f backend`

## Roadmap

See [roadmap.md](roadmap.md) for detailed development phases and future features.

## License

This project is open source. Please check individual component licenses.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the API documentation at `/docs`
3. Open an issue on GitHub 