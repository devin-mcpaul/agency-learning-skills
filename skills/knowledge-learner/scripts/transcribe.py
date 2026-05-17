#!/usr/bin/env python3
"""
Local Transcription Script — runs on your Mac, not in the Cowork VM.

Automatically transcribes all video and audio files in a learner's courses/ folder
using OpenAI's Whisper model (runs locally, no API costs). Saves transcripts as
clean .txt files in the learner's transcripts/ folder.

FIRST-TIME SETUP (run once in your Mac's terminal):
    pip install openai-whisper

USAGE:
    python3 transcribe.py <path-to-learner-folder>

EXAMPLES:
    python3 transcribe.py "knowledge-base/email-marketing"
    python3 transcribe.py .   # if you're already in a learner folder

The script will:
1. Scan courses/ for video and audio files (.mp4, .mov, .webm, .mkv, .avi, .mp3, .wav, .m4a, .aac, .ogg)
2. Skip any files that already have a transcript in transcripts/
3. Transcribe each file using Whisper (base.en model — fast + accurate for English)
4. Save clean transcripts to transcripts/ with source headers
5. Print a summary of what was processed

MODEL SIZES (change WHISPER_MODEL below to adjust):
    tiny.en   — Fastest, lowest quality (~1GB RAM, ~10x realtime)
    base.en   — Good balance of speed and accuracy (~1GB RAM, ~7x realtime) [DEFAULT]
    small.en  — Better accuracy, slower (~2GB RAM, ~4x realtime)
    medium.en — High accuracy, much slower (~5GB RAM, ~2x realtime)
    large     — Best accuracy, very slow (~10GB RAM, ~1x realtime)

For a 114-minute video on Apple Silicon:
    base.en  → ~15-20 min
    small.en → ~30-40 min
    medium.en → ~60-90 min
"""

import os
import sys
import re
import time
from pathlib import Path
from datetime import date

# ─── Configuration ───────────────────────────────────────────────────────────
WHISPER_MODEL = "base.en"
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".wma"}
ALL_MEDIA = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS
# ─────────────────────────────────────────────────────────────────────────────


def slugify(name: str) -> str:
    """Convert a filename to a clean slug for the transcript filename."""
    name = Path(name).stem  # remove extension
    name = name.lower()
    name = re.sub(r"[^\w\s-]", "", name)  # remove special chars
    name = re.sub(r"[\s_]+", "-", name)   # spaces/underscores to hyphens
    name = re.sub(r"-+", "-", name)        # collapse multiple hyphens
    return name.strip("-")


def find_media_files(courses_dir: Path) -> list[Path]:
    """Recursively find all video and audio files in courses/."""
    media_files = []
    for path in sorted(courses_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() in ALL_MEDIA:
            media_files.append(path)
    return media_files


def get_transcript_path(transcripts_dir: Path, media_file: Path) -> Path:
    """Get the expected transcript path for a media file."""
    slug = slugify(media_file.name)
    return transcripts_dir / f"{slug}.txt"


def transcribe_file(model, media_file: Path, transcript_path: Path) -> bool:
    """Transcribe a single media file and save the transcript."""
    try:
        print(f"  Transcribing: {media_file.name}")
        start = time.time()

        result = model.transcribe(
            str(media_file),
            language="en",
            verbose=False,
        )

        elapsed = time.time() - start
        duration_min = elapsed / 60

        # Build clean transcript with header
        header = (
            f"Source: {media_file.name}\n"
            f"Date Transcribed: {date.today().isoformat()}\n"
            f"Model: {WHISPER_MODEL}\n"
            f"Transcription Time: {duration_min:.1f} min\n"
            f"\n---\n\n"
        )

        # Clean transcript text
        text = result["text"].strip()

        # Remove common artifacts
        text = re.sub(r"\[Music\]", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\[Applause\]", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\[Laughter\]", "", text, flags=re.IGNORECASE)

        # Collapse excessive whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"  +", " ", text)

        transcript_path.write_text(header + text, encoding="utf-8")

        print(f"    ✓ Done in {duration_min:.1f} min → {transcript_path.name}")
        return True

    except Exception as e:
        print(f"    ✗ Failed: {e}")
        return False


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 transcribe.py <path-to-learner-folder>")
        print('Example: python3 transcribe.py "knowledge-base/email-marketing"')
        sys.exit(1)

    learner_dir = Path(sys.argv[1]).resolve()
    courses_dir = learner_dir / "courses"
    transcripts_dir = learner_dir / "transcripts"

    # Validate paths
    if not learner_dir.exists():
        print(f"Error: Learner folder not found: {learner_dir}")
        sys.exit(1)

    if not courses_dir.exists():
        print(f"Error: No courses/ folder in {learner_dir}")
        sys.exit(1)

    transcripts_dir.mkdir(exist_ok=True)

    # Find media files
    media_files = find_media_files(courses_dir)
    if not media_files:
        print("No video or audio files found in courses/. Nothing to transcribe.")
        sys.exit(0)

    # Check which need transcription
    to_transcribe = []
    already_done = []
    for mf in media_files:
        tp = get_transcript_path(transcripts_dir, mf)
        if tp.exists():
            already_done.append(mf)
        else:
            to_transcribe.append((mf, tp))

    print(f"\nFound {len(media_files)} media file(s) in courses/")
    if already_done:
        print(f"  Skipping {len(already_done)} already transcribed:")
        for f in already_done:
            print(f"    - {f.name}")

    if not to_transcribe:
        print("\nAll files already transcribed. Nothing to do.")
        sys.exit(0)

    print(f"\n  Transcribing {len(to_transcribe)} file(s):")
    for mf, _ in to_transcribe:
        print(f"    - {mf.name}")

    # Load Whisper model
    print(f"\nLoading Whisper model '{WHISPER_MODEL}'...")
    import whisper
    model = whisper.load_model(WHISPER_MODEL)
    print("Model loaded.\n")

    # Transcribe each file
    succeeded = 0
    failed = 0
    total_start = time.time()

    for mf, tp in to_transcribe:
        if transcribe_file(model, mf, tp):
            succeeded += 1
        else:
            failed += 1

    total_elapsed = (time.time() - total_start) / 60

    # Summary
    print(f"\n{'='*50}")
    print(f"Transcription complete in {total_elapsed:.1f} min total")
    print(f"  Succeeded: {succeeded}")
    print(f"  Failed:    {failed}")
    print(f"  Skipped:   {len(already_done)}")
    print(f"  Output:    {transcripts_dir}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
