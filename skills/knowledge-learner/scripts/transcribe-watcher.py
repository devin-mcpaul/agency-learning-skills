#!/usr/bin/env python3
"""
Auto-Transcription Folder Watcher

Watches all learner courses/ folders for new video and audio files.
When a new media file appears, it automatically transcribes it using Whisper
and saves the transcript to the learner's transcripts/ folder.

SETUP (one-time):
    pip install openai-whisper watchdog

USAGE:
    python3 transcribe-watcher.py /path/to/Agency

    # Or run in background:
    nohup python3 transcribe-watcher.py /path/to/Agency &

The watcher runs continuously. Drop files into any learner's courses/ folder
and transcription starts automatically within seconds.

Press Ctrl+C to stop.
"""

import os
import sys
import re
import time
import logging
from pathlib import Path
from datetime import date
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# ─── Configuration ───────────────────────────────────────────────────────────
WHISPER_MODEL = "base.en"
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".wma"}
ALL_MEDIA = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS
SETTLE_TIME = 5  # seconds to wait after file change before transcribing (allows large file copies to finish)
# ─────────────────────────────────────────────────────────────────────────────

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("transcribe-watcher")

# Lazy-load whisper model (only when first transcription is needed)
_model = None


def get_model():
    global _model
    if _model is None:
        log.info(f"Loading Whisper model '{WHISPER_MODEL}' (first use — this takes a moment)...")
        import whisper
        _model = whisper.load_model(WHISPER_MODEL)
        log.info("Model loaded and cached.")
    return _model


def slugify(name: str) -> str:
    name = Path(name).stem
    name = name.lower()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[\s_]+", "-", name)
    name = re.sub(r"-+", "-", name)
    return name.strip("-")


def find_learner_root(file_path: Path) -> Path | None:
    """Walk up from a file in courses/ to find the learner root (has CLAUDE.md)."""
    current = file_path.parent
    for _ in range(10):  # safety limit
        if (current / "CLAUDE.md").exists() and (current / "courses").exists():
            return current
        current = current.parent
        if current == current.parent:
            break
    return None


def get_transcript_path(learner_root: Path, media_file: Path) -> Path:
    transcripts_dir = learner_root / "transcripts"
    transcripts_dir.mkdir(exist_ok=True)
    slug = slugify(media_file.name)
    return transcripts_dir / f"{slug}.txt"


def transcribe_file(media_file: Path, transcript_path: Path) -> bool:
    try:
        model = get_model()
        log.info(f"Transcribing: {media_file.name}")
        start = time.time()

        result = model.transcribe(str(media_file), language="en", verbose=False)

        elapsed = time.time() - start
        duration_min = elapsed / 60

        # Build transcript with header
        header = (
            f"Source: {media_file.name}\n"
            f"Date Transcribed: {date.today().isoformat()}\n"
            f"Model: {WHISPER_MODEL}\n"
            f"Transcription Time: {duration_min:.1f} min\n"
            f"\n---\n\n"
        )

        text = result["text"].strip()
        text = re.sub(r"\[Music\]", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\[Applause\]", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\[Laughter\]", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"  +", " ", text)

        transcript_path.write_text(header + text, encoding="utf-8")
        log.info(f"  Done in {duration_min:.1f} min → {transcript_path.name}")
        return True

    except Exception as e:
        log.error(f"  Failed to transcribe {media_file.name}: {e}")
        return False


class MediaFileHandler(FileSystemEventHandler):
    """Watches for new media files and queues them for transcription."""

    def __init__(self):
        self.pending = {}  # path -> timestamp of last modification
        self.processing = set()

    def on_created(self, event):
        self._handle(event)

    def on_modified(self, event):
        self._handle(event)

    def _handle(self, event):
        if event.is_directory:
            return

        path = Path(event.src_path)

        # Only care about media files in courses/ directories
        if path.suffix.lower() not in ALL_MEDIA:
            return

        # Must be inside a courses/ folder
        if "courses" not in path.parts:
            return

        self.pending[path] = time.time()

    def process_pending(self):
        """Check for files that have settled (no changes for SETTLE_TIME seconds)."""
        now = time.time()
        ready = []

        for path, last_modified in list(self.pending.items()):
            if now - last_modified >= SETTLE_TIME and path not in self.processing:
                ready.append(path)

        for path in ready:
            del self.pending[path]

            if not path.exists():
                continue

            # Find the learner root
            learner_root = find_learner_root(path)
            if not learner_root:
                log.warning(f"Could not find learner root for: {path}")
                continue

            # Check if transcript already exists
            transcript_path = get_transcript_path(learner_root, path)
            if transcript_path.exists():
                log.info(f"Transcript already exists for {path.name}, skipping")
                continue

            # Transcribe
            self.processing.add(path)
            learner_name = learner_root.name
            log.info(f"[{learner_name}] New media file detected: {path.name}")
            transcribe_file(path, transcript_path)
            self.processing.discard(path)


def find_courses_dirs(agency_root: Path) -> list[Path]:
    """Find all courses/ directories in the agency.

    Uses os.walk instead of Path.rglob to avoid macOS Unicode normalization
    issues with special characters (em-dashes, etc.) in folder names.
    """
    courses_dirs = []
    for dirpath, dirnames, _filenames in os.walk(str(agency_root)):
        dir_path = Path(dirpath)
        if dir_path.name == "courses" and dir_path.is_dir():
            parent = dir_path.parent
            # Check for CLAUDE.md (case-insensitive for robustness)
            has_claude = any(
                f.lower() == "claude.md" for f in os.listdir(str(parent)) if os.path.isfile(os.path.join(str(parent), f))
            )
            if has_claude:
                courses_dirs.append(dir_path)
    log.debug(f"Found {len(courses_dirs)} courses/ directories")
    for d in courses_dirs:
        log.debug(f"  → {d}")
    return courses_dirs


def scan_existing(agency_root: Path) -> list[tuple[Path, Path]]:
    """Find all existing media files that don't have transcripts yet."""
    pending = []
    courses_dirs = find_courses_dirs(agency_root)
    if not courses_dirs:
        log.warning("No learner courses/ directories found. Check that Agency root is correct.")
        return pending
    for courses_dir in courses_dirs:
        learner_root = courses_dir.parent
        log.debug(f"Scanning {learner_root.name}/courses/ for media files...")
        media_count = 0
        for dirpath, _dirnames, filenames in os.walk(str(courses_dir)):
            for fname in filenames:
                fpath = Path(dirpath) / fname
                if fpath.suffix.lower() in ALL_MEDIA:
                    media_count += 1
                    transcript_path = get_transcript_path(learner_root, fpath)
                    if not transcript_path.exists():
                        log.info(f"  Needs transcription: {fpath.name} → {transcript_path.name}")
                        pending.append((fpath, transcript_path))
                    else:
                        log.debug(f"  Already transcribed: {fpath.name}")
        log.debug(f"  Found {media_count} media file(s) in {learner_root.name}/courses/")
    return pending


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 transcribe-watcher.py /path/to/Agency [--verbose]")
        sys.exit(1)

    agency_root = Path(sys.argv[1]).resolve()

    # Enable debug logging if --verbose flag is passed
    if "--verbose" in sys.argv:
        logging.getLogger().setLevel(logging.DEBUG)
        log.debug("Verbose logging enabled")

    if not (agency_root / "CLAUDE.md").exists():
        print(f"Warning: {agency_root} doesn't look like the Agency root (no CLAUDE.md)")
        sys.exit(1)

    log.info(f"Agency root: {agency_root}")

    # First, process any existing untranscribed files
    existing = scan_existing(agency_root)
    if existing:
        log.info(f"Found {len(existing)} existing file(s) without transcripts. Processing now...")
        for media_file, transcript_path in existing:
            learner_root = find_learner_root(media_file)
            if learner_root:
                log.info(f"[{learner_root.name}] Processing existing: {media_file.name}")
                transcribe_file(media_file, transcript_path)
        log.info("Existing files processed.")
    else:
        log.info("All existing files already have transcripts.")

    # Now watch for new files
    courses_dirs = find_courses_dirs(agency_root)
    log.info(f"\nWatching {len(courses_dirs)} learner courses/ folder(s) for new media files...")
    for d in courses_dirs:
        log.info(f"  → {d.parent.name}/courses/")

    handler = MediaFileHandler()
    observer = Observer()

    for courses_dir in courses_dirs:
        observer.schedule(handler, str(courses_dir), recursive=True)

    observer.start()
    log.info("\nWatcher running. Drop video/audio files into any courses/ folder.")
    log.info("Press Ctrl+C to stop.\n")

    try:
        while True:
            handler.process_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        log.info("\nStopping watcher...")
        observer.stop()

    observer.join()
    log.info("Watcher stopped.")


if __name__ == "__main__":
    main()
