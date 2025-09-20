import os
import time
import json
import uuid
import logging
import io
import wave
import tempfile
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, List, Any, Union

import numpy as np
import soundfile as sf
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks, UploadFile, File, Form, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import redis
from dotenv import load_dotenv
from pydub import AudioSegment

# Try to import Piper TTS
try:
    from piper import PiperVoice
    PIPER_AVAILABLE = True
except ImportError:
    print("Warning: piper-tts not installed. Install with 'pip install piper-tts'")
    PIPER_AVAILABLE = False
    
    # Create a placeholder PiperVoice class to avoid NameError
    class PiperVoice:
        """Placeholder class when piper-tts is not installed"""
        @staticmethod
        def load(model_path, config_path):
            raise ImportError("piper-tts not installed")
        
        def synthesize(self, text, file):
            raise ImportError("piper-tts not installed")

# Try to import whisper utilities
try:
    from whisper_utils import load_whisper_model, transcribe_audio, unload_whisper_models
    WHISPER_AVAILABLE = True
except ImportError:
    print("Warning: whisper_utils not available. STT functionality will be disabled.")
    WHISPER_AVAILABLE = False

# Try to import ChatGPT utilities
try:
    from chatgpt_utils import get_chatgpt_response
    CHATGPT_AVAILABLE = True
except ImportError:
    print("Warning: chatgpt_utils not available. ChatGPT functionality will be disabled.")
    CHATGPT_AVAILABLE = False

# Configure FFmpeg binary path
ffmpeg_bin_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ffmpeg', 'bin')
os.environ['PATH'] = ffmpeg_bin_path + os.pathsep + os.environ.get('PATH', '')

# Set explicit path for pydub
from pydub.utils import which

# Explicitly set ffmpeg paths for pydub
ffmpeg_path = os.path.join(ffmpeg_bin_path, 'ffmpeg.exe')
AudioSegment.converter = ffmpeg_path

# Also set these environment variables that pydub checks
os.environ['FFMPEG_BINARY'] = ffmpeg_path
os.environ['PATH'] = ffmpeg_bin_path + os.pathsep + os.environ.get('PATH', '')

print(f"FFmpeg path set to: {AudioSegment.converter}")
if not os.path.exists(AudioSegment.converter):
    print(f"WARNING: FFmpeg executable not found at {AudioSegment.converter}")
else:
    print(f"FFmpeg executable found at {AudioSegment.converter}")

# Override pydub's get_encoder_name function to always return our ffmpeg path
from pydub.utils import get_encoder_name as original_get_encoder_name
import pydub.utils
def fixed_get_encoder_name():
    return ffmpeg_path
pydub.utils.get_encoder_name = fixed_get_encoder_name

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Piper TTS API",
    description="A lightweight API for text-to-speech using Piper",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.exception_handlers import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError as FastAPIRequestValidationError
from starlette.requests import Request as StarletteRequest

@app.exception_handler(FastAPIRequestValidationError)
async def validation_exception_handler(request: StarletteRequest, exc: FastAPIRequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation error. Please check your request data.",
            "errors": exc.errors(),
            "body": exc.body if hasattr(exc, 'body') else None
        },
    )

@app.on_event("startup")
async def startup_checks():
    # Check for required environment variables
    missing_env = []
    if not os.getenv("OPENAI_API_KEY"):
        missing_env.append("OPENAI_API_KEY")
    if missing_env:
        logger.warning(f"Missing environment variables: {', '.join(missing_env)}")
    # Check for required model files
    required_voice = DEFAULT_VOICE
    model_path = Path(MODELS_DIR) / f"{required_voice}.onnx"
    config_path = Path(MODELS_DIR) / f"{required_voice}.onnx.json"
    if not model_path.exists() or not config_path.exists():
        logger.warning(f"Default voice model files missing: {model_path}, {config_path}")
    # Check for ffmpeg binary
    if not os.path.exists(ffmpeg_path):
        logger.error(f"FFmpeg binary not found at {ffmpeg_path}. Audio processing will fail.")
    # Check for critical Python dependencies
    try:
        import pydub
    except ImportError:
        logger.error("pydub is not installed. Audio conversion will fail.")
    try:
        import soundfile
    except ImportError:
        logger.error("soundfile is not installed. Audio file reading will fail.")
    # Optionally, fail fast if critical dependencies are missing
    # raise RuntimeError("Critical startup checks failed.")

# Configuration
MODELS_DIR = os.getenv("MODELS_DIR", "models")
AUDIO_OUTPUT_DIR = os.getenv("AUDIO_OUTPUT_DIR", "audio_cache")
DEFAULT_VOICE = os.getenv("DEFAULT_VOICE", "en_GB-cori-medium")
DEFAULT_WHISPER_MODEL = os.getenv("DEFAULT_WHISPER_MODEL", "small.en")
DEFAULT_CHATGPT_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
DEFAULT_SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", "You are a helpful voice assistant. Provide concise and accurate responses.")
REDIS_URL = os.getenv("REDIS_URL", None)
CACHE_EXPIRATION = int(os.getenv("CACHE_EXPIRATION", 86400))  # 24 hours default

# Initialize Redis if available
redis_client = None
if REDIS_URL:
    try:
        redis_client = redis.from_url(REDIS_URL)
        logger.info("Redis cache initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Redis: {e}")

# Create directories if they don't exist
Path(MODELS_DIR).mkdir(exist_ok=True)
Path(AUDIO_OUTPUT_DIR).mkdir(exist_ok=True)

# Voice models cache
voice_models: Dict[str, PiperVoice] = {}

# Enum for audio formats
class AudioFormat(str, Enum):
    WAV = "wav"
    MP3 = "mp3"
    OGG = "ogg"

# Pydantic models
class TTSRequest(BaseModel):
    text: str
    voice: Optional[str] = DEFAULT_VOICE
    user_id: Optional[str] = None
    question_type: Optional[str] = None
    format: AudioFormat = AudioFormat.WAV
    
class TTSResponse(BaseModel):
    audio_url: str
    duration_ms: float
    cached: bool
    format: str

class STTRequest(BaseModel):
    model: Optional[str] = DEFAULT_WHISPER_MODEL
    language: Optional[str] = None  # Auto-detect if None
    task: str = "transcribe"  # transcribe or translate

class STTResponse(BaseModel):
    text: str
    language: str
    segments: List[Dict[str, Any]]
    processing_time: float
    
class ChatGPTRequest(BaseModel):
    prompt: str
    model: Optional[str] = DEFAULT_CHATGPT_MODEL
    system_message: Optional[str] = DEFAULT_SYSTEM_PROMPT
    temperature: float = 0.7
    max_tokens: int = 1000
    
class ChatGPTResponse(BaseModel):
    text: str
    model: str
    processing_time: float
    usage: Dict[str, int]
    
class AssistantRequest(BaseModel):
    # STT options
    stt_model: Optional[str] = DEFAULT_WHISPER_MODEL
    language: Optional[str] = None
    
    # ChatGPT options
    chatgpt_model: Optional[str] = DEFAULT_CHATGPT_MODEL
    system_message: Optional[str] = DEFAULT_SYSTEM_PROMPT
    temperature: float = 0.7
    max_tokens: int = 1000
    
    # TTS options
    voice: Optional[str] = DEFAULT_VOICE
    format: AudioFormat = AudioFormat.MP3
    
class AssistantResponse(BaseModel):
    input_text: str
    response_text: str
    audio_url: str
    duration_ms: float
    format: str
    stt_time: float
    chatgpt_time: float
    tts_time: float
    total_time: float
    
def load_voice_model(voice_name: str) -> PiperVoice:
    """Load a Piper voice model"""
    if voice_name in voice_models:
        return voice_models[voice_name]
    
    # Look for model files
    model_path = Path(MODELS_DIR) / f"{voice_name}.onnx"
    config_path = Path(MODELS_DIR) / f"{voice_name}.onnx.json"
    
    if not model_path.exists() or not config_path.exists():
        raise HTTPException(
            status_code=404, 
            detail=f"Voice model {voice_name} not found. Please ensure the model files exist in the models directory."
        )
    
    try:
        # Load the model
        voice = PiperVoice.load(str(model_path), str(config_path))
        voice_models[voice_name] = voice
        logger.info(f"Loaded voice model: {voice_name}")
        return voice
    except Exception as e:
        logger.error(f"Failed to load voice model {voice_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to load voice model: {str(e)}"
        )

def generate_cache_key(text: str, voice: str, user_id: Optional[str] = None, question_type: Optional[str] = None) -> str:
    """Generate a cache key for the TTS request"""
    key_parts = [text, voice]
    if user_id:
        key_parts.append(user_id)
    if question_type:
        key_parts.append(question_type)
    return ":".join(key_parts)

def check_cache(cache_key: str) -> Optional[str]:
    """Check if audio is cached"""
    # Check Redis cache if available
    if redis_client:
        cached_path = redis_client.get(cache_key)
        if cached_path:
            cached_path = cached_path.decode('utf-8')
            audio_path = Path(cached_path)
            if audio_path.exists():
                logger.info(f"Cache hit for key: {cache_key}")
                return cached_path
    
    # Check file system cache
    cache_filename = f"{hash(cache_key)}.wav"
    audio_path = Path(AUDIO_OUTPUT_DIR) / cache_filename
    if audio_path.exists():
        # If Redis is available, update it
        if redis_client:
            redis_client.setex(cache_key, CACHE_EXPIRATION, str(audio_path))
        logger.info(f"File system cache hit for key: {cache_key}")
        return str(audio_path)
    
    return None

def save_to_cache(cache_key: str, audio_path: str):
    """Save audio path to cache"""
    if redis_client:
        redis_client.setex(cache_key, CACHE_EXPIRATION, audio_path)
        logger.info(f"Saved to Redis cache: {cache_key}")

def synthesize_speech(text: str, voice_name: str, output_format: str = "wav") -> tuple:
    """Synthesize speech from text using Piper
    
    Args:
        text: The text to synthesize
        voice_name: The voice model to use
        output_format: The output format (wav or mp3)
        
    Returns:
        tuple: (file_path, duration)
    """
    start_time = time.time()
    
    # Check if Piper is available
    if not PIPER_AVAILABLE:
        raise HTTPException(
            status_code=501,
            detail="Text-to-speech functionality is not available. Please install piper-tts."
        )
    
    # Load the voice model
    voice = load_voice_model(voice_name)
    
    try:
        # Create a temporary file path for WAV output
        temp_wav_path = os.path.join(AUDIO_OUTPUT_DIR, f"temp_{uuid.uuid4()}.wav")
        
        # Get the sample rate - try different attribute paths based on Piper version
        sample_rate = 22050  # Default sample rate
        try:
            if hasattr(voice, 'config') and hasattr(voice.config, 'audio'):
                sample_rate = voice.config.audio.sample_rate
            elif hasattr(voice, 'sample_rate'):
                sample_rate = voice.sample_rate
            elif hasattr(voice, 'config') and hasattr(voice.config, 'sample_rate'):
                sample_rate = voice.config.sample_rate
            logger.info(f"Using sample rate: {sample_rate}")
        except Exception as e:
            logger.warning(f"Could not determine sample rate from model, using default: {e}")
        
        # Create a WAV file and pass it directly to Piper's synthesize method
        with wave.open(temp_wav_path, 'wb') as wav_file:
            # Configure the WAV file parameters
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)  # Set sample rate explicitly
            
            # Synthesize directly to the WAV file
            voice.synthesize(text, wav_file)
        
        # Read the audio data from the temporary file
        audio_array, _ = sf.read(temp_wav_path)
        
        # Calculate the duration of the audio in seconds
        duration = len(audio_array) / sample_rate
        
        # Convert to MP3 if requested
        if output_format.lower() == "mp3":
            from pydub import AudioSegment
            temp_mp3_path = os.path.join(AUDIO_OUTPUT_DIR, f"temp_{uuid.uuid4()}.mp3")
            sound = AudioSegment.from_wav(temp_wav_path)
            sound.export(temp_mp3_path, format="mp3")
            
            # Clean up the WAV file
            if os.path.exists(temp_wav_path):
                os.remove(temp_wav_path)
                
            logger.info(f"Speech synthesis completed in {time.time() - start_time:.2f} seconds. Audio duration: {duration:.2f} seconds. Format: MP3")
            return temp_mp3_path, duration
        
        logger.info(f"Speech synthesis completed in {time.time() - start_time:.2f} seconds. Audio duration: {duration:.2f} seconds. Format: WAV")
        return temp_wav_path, duration
        
        return audio_array, sample_rate, duration_ms
    except Exception as e:
        logger.error(f"Speech synthesis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Speech synthesis failed: {str(e)}"
        )

@app.get("/")
async def root():
    return {"message": "Piper TTS API is running"}

@app.get("/voices")
async def list_voices():
    """List available voice models"""
    voices = []
    
    # Check models directory
    for file in Path(MODELS_DIR).glob("*.onnx"):
        config_file = Path(str(file) + ".json")
        if config_file.exists():
            voice_name = file.stem
            
            # Try to load config to get language info
            try:
                with open(config_file, "r") as f:
                    config = json.load(f)
                    
                voice_info = {
                    "name": voice_name,
                    "language": config.get("language", {}).get("code", "unknown"),
                    "sample_rate": config.get("audio", {}).get("sample_rate", 22050),
                    "quality": config.get("audio", {}).get("quality", "medium"),
                }
                voices.append(voice_info)
            except Exception as e:
                logger.error(f"Failed to load voice config for {voice_name}: {e}")
                voices.append({"name": voice_name, "language": "unknown"})
    
    return {"voices": voices}

def convert_audio_format(wav_path: str, output_format: AudioFormat) -> str:
    """Convert WAV file to the specified format"""
    if output_format == AudioFormat.WAV:
        return wav_path
    
    # Generate output path
    output_path = wav_path.replace(".wav", f".{output_format.lower()}")
    
    # Load WAV file
    audio = AudioSegment.from_wav(wav_path)
    
    # Export to desired format
    if output_format == AudioFormat.MP3:
        audio.export(output_path, format="mp3", bitrate="128k")
    elif output_format == AudioFormat.OGG:
        audio.export(output_path, format="ogg", codec="libvorbis", bitrate="128k")
    
    return output_path

@app.post("/tts", response_model=TTSResponse)
@app.get("/tts", response_model=TTSResponse)
async def text_to_speech(request: Request, text: str = Query(None), voice: str = Query(DEFAULT_VOICE), format: str = Query("mp3")):
    """Convert text to speech and return audio file URL"""
    try:
        # Check if Piper TTS is available
        if not PIPER_AVAILABLE:
            raise HTTPException(
                status_code=503,
                detail="Text-to-speech functionality is not available. Please install piper-tts and piper-phonemize. See error logs for details."
            )
            
        # Handle both GET and POST requests
        if request.method == "POST":
            # For POST, parse the request body
            try:
                request_data = await request.json()
                text = request_data.get("text")
                voice = request_data.get("voice", DEFAULT_VOICE)
                format = request_data.get("format", "mp3")
            except Exception as e:
                logger.error(f"Error parsing request body: {e}")
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid request body: {str(e)}"
                )
        
        # Validate required parameters
        if not text:
            raise HTTPException(
                status_code=400,
                detail="Text parameter is required"
            )
        
        # Convert format string to enum
        try:
            audio_format = AudioFormat(format.lower())
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid format: {format}. Supported formats: {[f.value for f in AudioFormat]}"
            )
        
        # Generate cache key
        user_id = None
        question_type = None
        if request.method == "POST":
            try:
                request_data = await request.json()
                user_id = request_data.get("user_id")
                question_type = request_data.get("question_type")
            except:
                pass
        
        cache_key = generate_cache_key(text, voice, user_id, question_type)
        
        # Check cache
        cached_path = check_cache(cache_key)
        if cached_path:
            # If cached file is not in the requested format, convert it
            if not cached_path.endswith(f".{audio_format.value}"):
                cached_path = convert_audio_format(cached_path, audio_format)
            
            # Get duration
            audio = AudioSegment.from_file(cached_path)
            duration = len(audio) / 1000.0  # Convert to seconds
            
            return TTSResponse(
                audio_url=f"/audio/{os.path.basename(cached_path)}",
                duration_ms=duration * 1000,  # Convert to milliseconds
                cached=True,
                format=str(audio_format)
            )
        
        # Synthesize speech
        wav_path, duration = synthesize_speech(text, voice)
        
        # Convert to requested format if needed
        if audio_format != AudioFormat.WAV:
            output_path = convert_audio_format(wav_path, audio_format)
            
            # Save to cache
            save_to_cache(cache_key, output_path)
            
            return TTSResponse(
                audio_url=f"/audio/{os.path.basename(output_path)}",
                duration_ms=duration * 1000,  # Convert to milliseconds
                cached=False,
                format=str(audio_format)
            )
        else:
            # Save WAV to cache
            save_to_cache(cache_key, wav_path)
            
            return TTSResponse(
                audio_url=f"/audio/{os.path.basename(wav_path)}",
                duration_ms=duration * 1000,  # Convert to milliseconds
                cached=False,
                format=AudioFormat.WAV.value
            )
    except Exception as e:
        logger.error(f"Error in TTS endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"TTS processing failed: {str(e)}"
        )

@app.get("/audio/{filename}")
async def get_audio(filename: str):
    """Serve audio file"""
    file_path = Path(AUDIO_OUTPUT_DIR) / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    
    # Determine media type based on file extension
    media_type = "audio/wav"
    if filename.endswith(".mp3"):
        media_type = "audio/mpeg"
    elif filename.endswith(".ogg"):
        media_type = "audio/ogg"
    
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=filename
    )

@app.post("/tts/stream")
async def stream_tts(request: TTSRequest):
    """Stream audio directly without saving to disk (for real-time applications)"""
    # Synthesize speech
    audio_array, sample_rate, _ = synthesize_speech(request.text, request.voice)
    
    # For WAV format, stream directly
    if request.format == AudioFormat.WAV:
        # Convert to WAV format in memory
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes((audio_array * 32767).astype(np.int16).tobytes())
        
        wav_buffer.seek(0)
        
        # Stream the audio
        return StreamingResponse(
            content=wav_buffer,
            media_type="audio/wav"
        )
    
    # For other formats, we need to convert in memory
    try:
        # First create a temporary WAV file
        temp_wav = io.BytesIO()
        with wave.open(temp_wav, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes((audio_array * 32767).astype(np.int16).tobytes())
        
        temp_wav.seek(0)
        
        # Convert using pydub
        audio = AudioSegment.from_wav(temp_wav)
        
        # Export to desired format in memory
        output_buffer = io.BytesIO()
        if request.format == AudioFormat.MP3:
            audio.export(output_buffer, format="mp3", bitrate="128k")
            media_type = "audio/mpeg"
        elif request.format == AudioFormat.OGG:
            audio.export(output_buffer, format="ogg", codec="libvorbis", bitrate="128k")
            media_type = "audio/ogg"
        
        output_buffer.seek(0)
        
        # Stream the converted audio
        return StreamingResponse(
            content=output_buffer,
            media_type=media_type
        )
    except Exception as e:
        logger.error(f"Error converting audio for streaming: {e}")
        # Fall back to WAV if conversion fails
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes((audio_array * 32767).astype(np.int16).tobytes())
        
        wav_buffer.seek(0)
        
        return StreamingResponse(
            content=wav_buffer,
            media_type="audio/wav"
        )

@app.post("/tts/rtp")
async def rtp_tts(request: TTSRequest):
    """RTP streaming endpoint for real-time TTS using aiortc"""
    try:
        from aiortc import RTCPeerConnection, RTCSessionDescription, MediaStreamTrack
        from aiortc.contrib.media import MediaPlayer, MediaRelay
        import asyncio
        
        # Synthesize speech
        audio_array, sample_rate, _ = synthesize_speech(request.text, request.voice)
        
        # Convert to WAV format in memory
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes((audio_array * 32767).astype(np.int16).tobytes())
        
        wav_buffer.seek(0)
        
        # Create a temporary file for the media player
        temp_wav_path = str(Path(AUDIO_OUTPUT_DIR) / f"{uuid.uuid4()}.wav")
        with open(temp_wav_path, "wb") as f:
            f.write(wav_buffer.getvalue())
        
        # Create a media player from the WAV file
        player = MediaPlayer(temp_wav_path)
        
        # Create a peer connection
        pc = RTCPeerConnection()
        
        # Add the audio track to the peer connection
        pc.addTrack(player.audio)
        
        # Create an offer
        offer = await pc.createOffer()
        await pc.setLocalDescription(offer)
        
        # Clean up the temporary file after a delay
        async def cleanup():
            await asyncio.sleep(60)  # Wait for 60 seconds
            if os.path.exists(temp_wav_path):
                os.remove(temp_wav_path)
        
        asyncio.create_task(cleanup())
        
        # Return the session description
        return {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}
    except ImportError:
        raise HTTPException(
            status_code=501,
            detail="RTP streaming requires aiortc package"
        )
    except Exception as e:
        logger.error(f"Error setting up RTP stream: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to set up RTP stream: {str(e)}"
        )

@app.post("/stt", response_model=STTResponse)
async def speech_to_text(
    request: Request,
    model: str = Form(DEFAULT_WHISPER_MODEL),
    language: Optional[str] = Form(None),
    task: str = Form("transcribe"),
    audio_file: UploadFile = File(...)
):
    """Convert speech to text using Whisper"""
    if not WHISPER_AVAILABLE:
        raise HTTPException(
            status_code=501,
            detail="Speech-to-text functionality is not available. Please install the required dependencies."
        )
    
    try:
        # Log request information
        logger.info(f"Received STT request with model={model}, language={language}, task={task}, file={audio_file.filename}")
        
        # Read the audio file
        audio_data = await audio_file.read()
        logger.info(f"Read audio file of size {len(audio_data)} bytes")
        
        # Save to a temporary file and load with soundfile to avoid FFmpeg issues
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        temp_file.write(audio_data)
        temp_file.close()
        
        try:
            # Load audio with soundfile
            audio_array, sample_rate = sf.read(temp_file.name)
            logger.info(f"Loaded audio with shape {audio_array.shape} and sample rate {sample_rate}")
            
            # Convert to mono if stereo
            if len(audio_array.shape) > 1 and audio_array.shape[1] > 1:
                audio_array = audio_array.mean(axis=1)
            
            # Convert to float32 if needed
            if audio_array.dtype != np.float32:
                audio_array = audio_array.astype(np.float32)
            
            # Transcribe the audio with numpy array directly
            import whisper
            model_obj = load_whisper_model(model)
            
            # Transcribe using the model directly
            options = {"task": task, "verbose": False}
            if language:
                options["language"] = language
                
            start_time = time.time()
            result = model_obj.transcribe(audio_array, **options)
            processing_time = time.time() - start_time
            
            # Add processing time
            result["processing_time"] = processing_time
            
            logger.info(f"Transcription completed in {processing_time:.2f} seconds")
            
            # Return the transcription result
            return STTResponse(
                text=result["text"],
                language=result["language"],
                segments=result["segments"],
                processing_time=result["processing_time"]
            )
        finally:
            # Clean up the temporary file
            if os.path.exists(temp_file.name):
                os.unlink(temp_file.name)
    
    except Exception as e:
        logger.error(f"Error in STT endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Speech-to-text processing failed: {str(e)}"
        )

@app.get("/stt", response_model=STTResponse)
async def speech_to_text_get(
    request: Request,
    model: str = Query(DEFAULT_WHISPER_MODEL),
    language: Optional[str] = Query(None),
    task: str = Query("transcribe"),
    audio_url: str = Query(...)
):
    """Convert speech to text using Whisper (GET method)"""
    if not WHISPER_AVAILABLE:
        raise HTTPException(
            status_code=501,
            detail="Speech-to-text functionality is not available. Please install the required dependencies."
        )
    
    try:
        # Download the audio file
        import requests
        response = requests.get(audio_url)
        if response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to download audio from URL: {audio_url}"
            )
        
        audio_data = response.content
        
        # Transcribe the audio
        result = transcribe_audio(
            audio_data=audio_data,
            model_name=model,
            language=language,
            task=task
        )
        
        # Return the transcription result
        return STTResponse(
            text=result["text"],
            language=result["language"],
            segments=result["segments"],
            processing_time=result["processing_time"]
        )
    
    except Exception as e:
        logger.error(f"Error in STT endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Speech-to-text processing failed: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
