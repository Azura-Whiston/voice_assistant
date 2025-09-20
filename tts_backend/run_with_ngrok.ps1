# Define the port to use (can be changed if needed)
$port = 8000

# Check if port is already in use by a Docker container
Write-Host "Checking for existing containers on port $port..."
$existingContainer = docker ps -q --filter "publish=$port"

if ($existingContainer) {
    Write-Host "Found existing container using port $port. Stopping it..."
    docker stop $existingContainer
    Start-Sleep -Seconds 2
}

# Also check for any container with our specific name
$namedContainer = docker ps -a -q --filter "name=piper-tts-container-ngrok"
if ($namedContainer) {
    Write-Host "Found existing container with name 'piper-tts-container-ngrok'. Removing it..."
    docker rm -f $namedContainer
    Start-Sleep -Seconds 2
}

# Run the Docker container in the background
Write-Host "Starting Docker container on port $port..."
docker run -d -p "${port}:8000" -v "$(pwd)/models:/app/models" -v "$(pwd)/audio_cache:/app/audio_cache" --name piper-tts-container-ngrok --rm piper-tts-backend

# Wait for the container to start
Start-Sleep -Seconds 5

# Check if container is running
$containerRunning = docker ps | Select-String "piper-tts-container-ngrok"
if (-not $containerRunning) {
    Write-Host "Error: Docker container failed to start. Check Docker logs."
    exit 1
}

Write-Host "Docker container started successfully on port $port"
Write-Host "Starting ngrok tunnel..."

# Set the path to ngrok.exe - update this to your actual installation path
$ngrokPath = "D:\voice_assistant_app\tts_backend\ngrok\ngrokv3stable\ngrok.exe"
if (Test-Path ".\ngrok\ngrok.exe") {
    $ngrokPath = ".\ngrok\ngrok.exe"
} elseif (Test-Path ".\ngrok.exe") {
    $ngrokPath = ".\ngrok.exe"
}

# Start ngrok tunnel
Start-Process -FilePath $ngrokPath -ArgumentList "http", "$port", "--log=stdout"

Write-Host "Ngrok tunnel started. Check the ngrok window for your public URL."
Write-Host "Use that URL to access your TTS API from any device."
Write-Host "Example: YOUR_NGROK_URL/tts?text=Hello%20world&format=mp3"
Write-Host ""
Write-Host "Press Ctrl+C to stop the Docker container when done."

# Keep the script running to maintain the Docker container
try {
    while ($true) {
        Start-Sleep -Seconds 10
    }
} finally {
    # Clean up when the script is interrupted
    Write-Host "Stopping Docker container..."
    docker stop piper-tts-container-ngrok
    Write-Host "Done."
}
