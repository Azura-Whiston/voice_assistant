FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install core Python dependencies
RUN pip install --no-cache-dir \
    fastapi==0.104.1 \
    uvicorn==0.23.2 \
    pydantic==2.4.2 \
    python-multipart==0.0.6 \
    numpy==1.24.3 \
    onnxruntime==1.15.1 \
    soundfile==0.12.1 \
    redis==5.0.1 \
    python-dotenv==1.0.0 \
    pydub==0.25.1 \
    requests==2.31.0

# Install Piper TTS dependencies
RUN pip install --no-cache-dir \
    piper-phonemize==1.1.0 \
    piper-tts==1.2.0

# Install Whisper dependencies
RUN pip install --no-cache-dir \
    torch==2.0.1 \
    openai-whisper==20231117

# Copy source code
COPY . .

# Create directories
RUN mkdir -p models/whisper audio_cache

# Download Whisper small.en model
RUN python download_whisper_model.py --model small.en

# Set environment variables
ENV MODELS_DIR=models
ENV AUDIO_OUTPUT_DIR=audio_cache
ENV DEFAULT_VOICE=en_US-lessac-low

# Expose port
EXPOSE 8000

# Run the server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
