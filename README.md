# Spelling & Tables TTS (offline, no API)

A tiny, lightweight tool that turns words and times-tables into **MP3 audio** your
kid can listen to for practice. It runs **100% offline on your laptop** — no
internet APIs, no accounts, no per-use cost.

- **Spellings:** says the word, spells it letter-by-letter with pauses, then says
  it again. e.g. *"apple … A … P … P … L … E … apple."*
- **Tables:** reads a times table aloud. e.g. *"Two times one is two. Two times
  two is four …"*

Built on [Piper](https://github.com/OHF-Voice/piper1-gpl) (a small, natural
neural TTS) and [ffmpeg](https://ffmpeg.org/) for MP3 export.

---

## Run with Docker Desktop (recommended, WSL2) 🐳

Everything — Python, the voice model and ffmpeg — is baked into the image, so you
don't install anything except Docker. Your MP3s appear in an `output/` folder
next to the project.

### 1. Get the project
```bash
git clone https://github.com/<you>/spelling-tables-tts.git
cd spelling-tables-tts
```
(Or just unzip the project folder and `cd` into it.)

### 2. Build the image (one time, ~1–2 min)
```bash
docker compose build
```

### 3. Generate audio

Spellings → one combined MP3 (lands in `./output/spellings.mp3`):
```bash
docker compose run --rm tts spellings --words "apple, table, water" -o /data/spellings.mp3
```

Spellings from your weekly list → one MP3 per word in `./output/words/`:
```bash
docker compose run --rm tts spellings --words-file words.txt --separate -o /data/words
```
(Edit `words.txt` on your machine — it's mounted into the container.)

Times tables → one MP3 per table in `./output/tables/`:
```bash
docker compose run --rm tts tables --tables "2,5,12" --up-to 12 --separate -o /data/tables
```

> **Important:** always write output under **`/data`** (e.g. `-o /data/foo.mp3`).
> That path is mapped to the `./output` folder on your laptop. Anything written
> elsewhere stays inside the container and disappears.

That's it. Open the `output` folder in Windows Explorer (or your WSL distro) and
play the MP3s. The same `--speed`, `--letter-gap`, etc. options below all work —
just append them to the `docker compose run` command.

### Running it like a normal command (optional)
After `docker compose build`:
```bash
docker run --rm -v "${PWD}/output:/data" spelling-tables-tts tables --tables "9" -o /data/nine.mp3
```

---

## Windows setup without Docker (one time)

You need three things: **Python**, **ffmpeg**, and this project.

### 1. Install Python 3.10+
Download from <https://www.python.org/downloads/windows/> and **tick "Add
python.exe to PATH"** during install.

### 2. Install ffmpeg
Open PowerShell and run:
```powershell
winget install Gyan.FFmpeg
```
Then **close and reopen** PowerShell so `ffmpeg` is on your PATH. Verify:
```powershell
ffmpeg -version
```
(If you don't have winget, download a build from
<https://www.gyan.dev/ffmpeg/builds/> and add its `bin` folder to PATH.)

### 3. Get this project and run setup
```powershell
git clone https://github.com/pradeepsamarla/spelling-tables-tts.git
cd spelling-tables-tts
powershell -ExecutionPolicy Bypass -File setup.ps1
```
`setup.ps1` creates a virtual environment, installs the dependencies, and
downloads the voice model (~60 MB).

---

## Usage

Run commands with the project's Python. On Windows that's
`.\.venv\Scripts\python.exe`; below it's shortened to `python`.

### Spellings

One combined MP3 from a list:
```powershell
python tts_practice.py spellings --words "apple, table, water" -o spellings.mp3
```

A separate MP3 per word (great for shuffling/quizzing), into a folder:
```powershell
python tts_practice.py spellings --words-file words.txt --separate -o out
```
Edit `words.txt` to add your kid's weekly spelling list (one word per line, or
comma-separated).

### Times tables

The 2, 5 and 12 tables up to ×12, one MP3 each:
```powershell
python tts_practice.py tables --tables "2,5,12" --up-to 12 --separate -o tables
```

All tables 2–12 in a single file:
```powershell
python tts_practice.py tables --tables "2,3,4,5,6,7,8,9,10,11,12" -o all_tables.mp3
```

---

## Handy options (flexibility)

Common to both modes:

| Option | What it does | Default |
| --- | --- | --- |
| `--speed` | Speech pace; **higher = slower/clearer** for kids | `1.15` |
| `--volume` | Output volume multiplier | `1.0` |
| `--item-gap` | Pause (seconds) between words/tables | `0.8` |
| `--separate` | One MP3 per word/table instead of one combined file | off |
| `--voice` | Path to a different Piper voice `.onnx` | lessac |
| `-o, --output` | Output `.mp3` file, or folder when using `--separate` | required |

Spellings only:

| Option | What it does | Default |
| --- | --- | --- |
| `--letter-gap` | Pause between spelled letters | `0.45` |
| `--word-gap` | Pause around the spoken word | `0.5` |
| `--no-repeat-word` | Don't repeat the word after spelling | off |

Tables only:

| Option | What it does | Default |
| --- | --- | --- |
| `--up-to` | Highest multiplier | `12` |
| `--start` | Lowest multiplier | `1` |
| `--line-gap` | Pause between lines | `0.55` |
| `--no-announce` | Skip the "The N times table." intro | off |

Example — slower, with longer pauses for a young learner:
```powershell
python tts_practice.py spellings --words-file words.txt --speed 1.4 --letter-gap 0.8 -o spellings.mp3
```

---

## Using a different / different-accent voice

Browse voices at <https://github.com/OHF-Voice/piper1-gpl/blob/main/VOICES.md>
and download one, e.g. a British voice:
```powershell
python -m piper.download_voices en_GB-alba-medium --download-dir voices
python tts_practice.py spellings --words "colour, favourite" --voice voices/en_GB-alba-medium.onnx -o spellings.mp3
```

---

## Troubleshooting

- **"ffmpeg not found"** — install it (step 2) and reopen your terminal. The tool
  will fall back to writing a `.wav` if ffmpeg is missing.
- **"Voice model not found"** — run the `download_voices` command (setup step 3
  does this for you).
- **A letter is read as a word** — letters are spelled using their letter name
  (A→"ay", W→"double-u"), which is the intended behaviour.

## How it works

`tts_practice.py` builds each phrase, synthesizes audio with Piper into a NumPy
buffer, inserts silence for pauses, writes a temporary WAV, and pipes it through
ffmpeg to produce the final MP3. Everything runs locally.
