"""
ChatGPT utilities for natural language processing.
This module provides functions for interacting with the OpenAI ChatGPT API.
"""

import os
import time
import logging
from typing import Dict, List, Optional, Any, Union

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Default configuration
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", None)

def get_chatgpt_response(
    prompt: str,
    model: str = DEFAULT_MODEL,
    system_message: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 1000,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Get a response from ChatGPT for the given prompt.
    
    Args:
        prompt: The user prompt to send to ChatGPT
        model: The OpenAI model to use
        system_message: Optional system message to set context
        temperature: Controls randomness (0.0 to 1.0)
        max_tokens: Maximum number of tokens to generate
        api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
        
    Returns:
        Dict containing the ChatGPT response
    """
    start_time = time.time()
    
    # Use provided API key or fall back to environment variable
    api_key = api_key or OPENAI_API_KEY
    
    if not api_key:
        logger.error("OpenAI API key not provided")
        raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or provide api_key parameter.")
    
    try:
        import openai
        
        # Configure the client
        client = openai.OpenAI(api_key=api_key)
        
        # Prepare messages
        messages = []
        
        # Add system message if provided
        if system_message:
            messages.append({"role": "system", "content": system_message})
        
        # Add user message
        messages.append({"role": "user", "content": prompt})
        
        # Call the API
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        
        # Extract the response text
        response_text = response.choices[0].message.content
        
        # Calculate processing time
        processing_time = time.time() - start_time
        logger.info(f"ChatGPT response generated in {processing_time:.2f} seconds")
        
        return {
            "text": response_text,
            "model": model,
            "processing_time": processing_time,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }
        }
    
    except ImportError:
        logger.error("OpenAI package not installed")
        raise ImportError("OpenAI package not installed. Install with 'pip install openai'")
    
    except Exception as e:
        logger.error(f"Error getting ChatGPT response: {e}")
        raise
