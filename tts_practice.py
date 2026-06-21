#!/usr/bin/env python3
"""Offline text-to-speech practice generator for kids (spellings + times tables).

Uses Piper (https://github.com/OHF-Voice/piper1-gpl) for fully local, no-API
speech synthesis and ffmpeg to export MP3 files.

Examples
--------
Spellings (one combined MP3):
    python tts_practice.py spellings --words "apple, table, water" -o spellings.mp3

Spellings (a separate MP3 per word, into a folder):
    python tts_practice.py spellings --words-file words.txt --separate -o out/

Times tables (2, 5 and 12 up to x12, one MP3 each):
    python tts_practice.py tables --tables "2,5,12" --up-to 12 -o tables/
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

try:
    from piper import PiperVoice
    from piper.config import SynthesisConfig
except ImportError:  # pragma: no cover - friendly message
    sys.exit(
        "Piper is not installed. Run:  pip install -r requirements.txt\n"
        "See the README for full setup instructions."
    )

ONES = [
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
    "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
    "sixteen", "seventeen", "eighteen", "nineteen",
]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
        "eighty", "ninety"]


def number_to_words(n: int) -> str:
    """Convert an integer (0-9999) to English words, e.g. 24 -> 'twenty four'."""
    if n < 0:
        return "minus " + number_to_words(-n)
    if n < 20:
        return ONES[n]
    if n < 100:
        return (TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")).strip()
    if n < 1000:
        rest = n % 100
        return (ONES[n // 100] + " hundred"
                + (" " + number_to_words(rest) if rest else "")).strip()
    rest = n % 1000
    return (number_to_words(n // 1000) + " thousand"
            + (" " + number_to_words(rest) if rest else "")).strip()


def load_voice(voice_path: str) -> PiperVoice:
    path = Path(voice_path)
    if not path.exists():
        sys.exit(
            f"Voice model not found: {path}\n"
            "Download one first, e.g.:\n"
            "  python -m piper.download_voices en_US-lessac-medium "
            "--download-dir voices"
        )
    return PiperVoice.load(str(path))


def synth(voice: PiperVoice, text: str, cfg: SynthesisConfig) -> np.ndarray:
    """Synthesize text to a mono int16 numpy array."""
    parts = [chunk.audio_int16_array for chunk in voice.synthesize(text, cfg)]
    if not parts:
        return np.zeros(0, dtype=np.int16)
    return np.concatenate(parts)


def silence(seconds: float, sample_rate: int) -> np.ndarray:
    return np.zeros(int(seconds * sample_rate), dtype=np.int16)


def write_mp3(audio: np.ndarray, sample_rate: int, out_path: Path) -> None:
    """Write int16 audio to MP3 via a temp WAV piped through ffmpeg."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_path.with_suffix(".tmp.wav")
    with wave.open(str(tmp_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_wav),
             "-codec:a", "libmp3lame", "-qscale:a", "2", str(out_path)],
            check=True,
        )
    except FileNotFoundError:
        tmp_wav.rename(out_path.with_suffix(".wav"))
        sys.exit(
            "ffmpeg not found, so I saved a .wav instead of .mp3.\n"
            "Install ffmpeg and re-run to get MP3 output (see README)."
        )
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink()


def slugify(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_").lower() or "audio"


def make_config(args) -> SynthesisConfig:
    # length_scale > 1.0 = slower speech (clearer for kids).
    return SynthesisConfig(length_scale=args.speed, volume=args.volume)


def build_spelling_audio(voice, cfg, word, args, sr) -> np.ndarray:
    segs: list[np.ndarray] = []
    word = word.strip()
    if not word:
        return np.zeros(0, dtype=np.int16)
    # Say the whole word.
    segs.append(synth(voice, word, cfg))
    segs.append(silence(args.word_gap, sr))
    # Spell it letter by letter.
    for ch in word:
        if ch.isalnum():
            segs.append(synth(voice, ch.upper() + ".", cfg))
            segs.append(silence(args.letter_gap, sr))
    # Say the whole word again to reinforce.
    if args.repeat_word:
        segs.append(silence(args.word_gap, sr))
        segs.append(synth(voice, word, cfg))
    segs.append(silence(args.item_gap, sr))
    return np.concatenate(segs) if segs else np.zeros(0, dtype=np.int16)


def cmd_spellings(args) -> None:
    voice = load_voice(args.voice)
    sr = voice.config.sample_rate
    cfg = make_config(args)

    words = collect_words(args)
    if not words:
        sys.exit("No words given. Use --words or --words-file.")

    out = Path(args.output)
    if args.separate:
        out.mkdir(parents=True, exist_ok=True)
        for word in words:
            audio = build_spelling_audio(voice, cfg, word, args, sr)
            target = out / f"{slugify(word)}.mp3"
            write_mp3(audio, sr, target)
            print(f"  wrote {target}")
        print(f"Done. {len(words)} file(s) in {out}/")
    else:
        all_audio = [build_spelling_audio(voice, cfg, w, args, sr) for w in words]
        audio = np.concatenate(all_audio) if all_audio else np.zeros(0, np.int16)
        write_mp3(audio, sr, out)
        print(f"Done. Wrote {out} ({len(words)} word(s)).")


def collect_words(args) -> list[str]:
    words: list[str] = []
    if args.words:
        words += [w.strip() for w in re.split(r"[,\n]", args.words) if w.strip()]
    if args.words_file:
        text = Path(args.words_file).read_text(encoding="utf-8")
        words += [w.strip() for w in re.split(r"[,\n]", text) if w.strip()]
    return words


def build_table_audio(voice, cfg, n, args, sr) -> np.ndarray:
    segs: list[np.ndarray] = []
    if args.announce:
        segs.append(synth(voice, f"The {number_to_words(n)} times table.", cfg))
        segs.append(silence(args.item_gap, sr))
    for i in range(args.start, args.up_to + 1):
        product = n * i
        line = (f"{number_to_words(n)} times {number_to_words(i)} "
                f"is {number_to_words(product)}.")
        segs.append(synth(voice, line, cfg))
        segs.append(silence(args.line_gap, sr))
    segs.append(silence(args.item_gap, sr))
    return np.concatenate(segs) if segs else np.zeros(0, dtype=np.int16)


def cmd_tables(args) -> None:
    voice = load_voice(args.voice)
    sr = voice.config.sample_rate
    cfg = make_config(args)

    tables = [int(x) for x in re.split(r"[,\s]+", args.tables) if x.strip()]
    if not tables:
        sys.exit("No tables given. Use --tables, e.g. --tables \"2,5,12\".")

    out = Path(args.output)
    if args.separate:
        out.mkdir(parents=True, exist_ok=True)
        for n in tables:
            audio = build_table_audio(voice, cfg, n, args, sr)
            target = out / f"table_{n}.mp3"
            write_mp3(audio, sr, target)
            print(f"  wrote {target}")
        print(f"Done. {len(tables)} file(s) in {out}/")
    else:
        all_audio = [build_table_audio(voice, cfg, n, args, sr) for n in tables]
        audio = np.concatenate(all_audio) if all_audio else np.zeros(0, np.int16)
        write_mp3(audio, sr, out)
        print(f"Done. Wrote {out} ({len(tables)} table(s)).")


def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--voice", default="voices/en_US-lessac-medium.onnx",
                   help="Path to the Piper .onnx voice model.")
    p.add_argument("--speed", type=float, default=1.15,
                   help="Speech length scale; >1 is slower/clearer (default 1.15).")
    p.add_argument("--volume", type=float, default=1.0,
                   help="Output volume multiplier (default 1.0).")
    p.add_argument("--item-gap", type=float, default=0.8,
                   help="Silence (s) between items (default 0.8).")
    p.add_argument("-o", "--output", required=True,
                   help="Output MP3 file, or folder when using --separate.")
    p.add_argument("--separate", action="store_true",
                   help="Write one MP3 per word/table into the output folder.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Offline TTS practice generator (spellings + tables).")
    sub = parser.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("spellings", help="Generate spelling practice audio.")
    sp.add_argument("--words", help="Comma/newline separated words.")
    sp.add_argument("--words-file", help="Text file of comma/newline words.")
    sp.add_argument("--letter-gap", type=float, default=0.45,
                    help="Silence (s) between spelled letters (default 0.45).")
    sp.add_argument("--word-gap", type=float, default=0.5,
                    help="Silence (s) around the spoken word (default 0.5).")
    sp.add_argument("--no-repeat-word", dest="repeat_word", action="store_false",
                    help="Do not say the word again after spelling it.")
    sp.set_defaults(repeat_word=True)
    add_common(sp)
    sp.set_defaults(func=cmd_spellings)

    tb = sub.add_parser("tables", help="Generate times-table practice audio.")
    tb.add_argument("--tables", required=True,
                    help="Which tables, e.g. \"2,5,12\".")
    tb.add_argument("--up-to", type=int, default=12,
                    help="Highest multiplier (default 12).")
    tb.add_argument("--start", type=int, default=1,
                    help="Lowest multiplier (default 1).")
    tb.add_argument("--line-gap", type=float, default=0.55,
                    help="Silence (s) between table lines (default 0.55).")
    tb.add_argument("--no-announce", dest="announce", action="store_false",
                    help="Do not announce 'The N times table.'")
    tb.set_defaults(announce=True)
    add_common(tb)
    tb.set_defaults(func=cmd_tables)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
