from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

# Import API routers
from app.api.v1 import stt, tts, plugins, auth

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Voice Assistant Backend",
    description="A FastAPI-based backend server providing Speech-to-Text (STT), Text-to-Speech (TTS), and API plugin capabilities",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(stt.router, prefix="/api/v1")
app.include_router(tts.router, prefix="/api/v1")
app.include_router(plugins.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")

@app.get("/")
def read_root():
    """Root endpoint."""
    return {
        "message": "Voice Assistant Backend is running",
        "version": "1.0.0",
        "services": ["STT", "TTS", "Plugins"],
        "docs": "/docs"
    }

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Voice Assistant Backend",
        "version": "1.0.0"
    }

@app.on_event("startup")
async def startup_event():
    """Application startup event."""
    logger.info("Voice Assistant Backend starting up...")

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event."""
    logger.info("Voice Assistant Backend shutting down...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001) 