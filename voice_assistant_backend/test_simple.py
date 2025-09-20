#!/usr/bin/env python3
"""
Simple test server to verify FastAPI setup
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Create simple FastAPI app
app = FastAPI(title="Simple Test Server")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Simple test server is running"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "Simple Test Server"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001) 