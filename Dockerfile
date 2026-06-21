# Offline TTS practice generator (spellings + times tables).
# Everything is baked in: Python deps, the Piper voice model, and ffmpeg.
FROM python:3.12-slim

# ffmpeg is needed to export MP3.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (better layer caching).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Bake the voice model into the image so the container is fully self-contained.
ARG VOICE=en_US-lessac-medium
RUN python -m piper.download_voices "${VOICE}" --download-dir /app/voices

# App code.
COPY tts_practice.py words.txt ./

# MP3s are written here; mount a host folder to this path to collect them.
VOLUME ["/data"]

ENTRYPOINT ["python", "tts_practice.py"]
CMD ["--help"]
