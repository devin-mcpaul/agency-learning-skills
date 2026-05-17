#!/usr/bin/env python3
"""
Batch Transcription Script — transcribes all pending media across ALL learners.

Run this from the Agency root folder. It finds every learner's courses/ folder,
checks for untranscribed video/audio files, and processes them all in one pass.

USAGE (from the Agency folder):
    python3 "skills/knowledge-learner/scripts/transcribe-all.py"

Or from anywhere:
    python3 transcribe-all.py /path/to/Agency

This is the "set it and forget it" version — run it after dropping course
materials into any learner's courses/ folder and it handles everything.
"""

import os
import sys
import subprocess
from pathlib import Path

# Media extensions to look for
MEDIA_EXTENSIONS = {
    ".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v",
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".wma",
}


def find_learner_folders(agency_root: Path) -> list[Path]:
    """Find all folders that contain a courses/ subfolder (these are learners)."""
    learners = []
    for path in sorted(agency_root.rglob("courses")):
        if path.is_dir() and (path.parent / "CLAUDE.md").exists():
            learners.append(path.parent)
    return learners


def has_pending_media(learner: Path) -> list[Path]:
    """Check if a learner has media files without transcripts."""
    courses = learner / "courses"
    transcripts = learner / "transcripts"

    pending = []
    for f in courses.rglob("*"):
        if f.is_file() and f.suffix.lower() in MEDIA_EXTENSIONS:
            # Check if transcript exists
            slug = f.stem.lower().replace(" ", "-")
            expected = transcripts / f"{slug}.txt"
            if not expected.exists():
                pending.append(f)
    return pending


def main():
    # Determine agency root
    if len(sys.argv) > 1:
        agency_root = Path(sys.argv[1]).resolve()
    else:
        agency_root = Path.cwd()

    if not (agency_root / "CLAUDE.md").exists():
        print(f"Warning: {agency_root} doesn't look like the Agency root (no CLAUDE.md)")
        print("Pass the Agency path as an argument, or run from the Agency folder.")
        sys.exit(1)

    print(f"Scanning for learners in: {agency_root}\n")

    learners = find_learner_folders(agency_root)
    print(f"Found {len(learners)} learner(s)\n")

    # Find learners with pending work
    work_queue = []
    for learner in learners:
        pending = has_pending_media(learner)
        if pending:
            work_queue.append((learner, pending))
            print(f"  {learner.name}: {len(pending)} file(s) to transcribe")
        else:
            print(f"  {learner.name}: up to date")

    if not work_queue:
        print("\nAll learners are up to date. Nothing to transcribe.")
        sys.exit(0)

    total_files = sum(len(p) for _, p in work_queue)
    print(f"\nTotal: {total_files} file(s) to transcribe across {len(work_queue)} learner(s)")
    print("Starting transcription...\n")

    # Run transcribe.py for each learner with pending work
    script_path = Path(__file__).parent / "transcribe.py"

    for learner, pending in work_queue:
        print(f"\n{'='*60}")
        print(f"Processing: {learner.name}")
        print(f"{'='*60}")
        subprocess.run(
            [sys.executable, str(script_path), str(learner)],
            check=False,
        )

    print(f"\n{'='*60}")
    print("All learners processed.")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
