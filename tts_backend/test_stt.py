import requests
import json
import os
import traceback

# Test STT endpoint with a sample audio file
def test_stt():
    # URL of the STT endpoint
    url = "http://localhost:8000/stt"
    
    # Path to a sample audio file provided by the user
    audio_file_path = "audio_cache/temp_6dce4194-6a21-4815-9e29-bef1ae1d5ad2.wav"
    
    # Check if the audio file exists
    if not os.path.exists(audio_file_path):
        print(f"Audio file {audio_file_path} not found.")
        return
    else:
        print(f"Found audio file: {audio_file_path}")
        print(f"File size: {os.path.getsize(audio_file_path)} bytes")
    
    # Open the audio file in binary mode
    with open(audio_file_path, "rb") as f:
        # Create a multipart form-data request
        files = {"audio_file": f}
        data = {"model": "small.en"}
        
        # Send the request
        try:
            print("Sending request to STT endpoint...")
            print(f"URL: {url}")
            print(f"Data: {data}")
            print(f"Files: {files}")
            
            response = requests.post(url, files=files, data=data)
            
            # Print the response
            print(f"Status code: {response.status_code}")
            print(f"Response headers: {response.headers}")
            print(f"Response: {response.text}")
            
            # If the response is successful, print the transcription
            if response.status_code == 200:
                result = json.loads(response.text)
                print(f"Transcription: {result.get('text', '')}")
            else:
                print(f"Error response: {response.text}")
        except Exception as e:
            print(f"Error: {e}")
            traceback.print_exc()

if __name__ == "__main__":
    test_stt()
