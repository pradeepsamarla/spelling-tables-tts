# One-time setup for Windows (PowerShell).
# Run from the project folder:  powershell -ExecutionPolicy Bypass -File setup.ps1
$ErrorActionPreference = "Stop"

Write-Host "Creating virtual environment (.venv)..."
python -m venv .venv

Write-Host "Installing Python dependencies..."
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "Downloading Piper voice (en_US-lessac-medium, ~60 MB)..."
.\.venv\Scripts\python.exe -m piper.download_voices en_US-lessac-medium --download-dir voices

Write-Host ""
Write-Host "Setup complete!"
Write-Host "Make sure ffmpeg is installed (winget install Gyan.FFmpeg) and on PATH."
Write-Host ""
Write-Host "Try it:"
Write-Host '  .\.venv\Scripts\python.exe tts_practice.py spellings --words "apple, table, water" -o spellings.mp3'
Write-Host '  .\.venv\Scripts\python.exe tts_practice.py tables --tables "2,5,12" --up-to 12 --separate -o tables'
