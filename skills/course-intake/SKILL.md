
---
name: course-intake
description: >
  Automated course intake pipeline. Takes any raw course folder, reorganizes into av/ and misc/
  subfolders, transcribes audio/video locally via Whisper, converts all document formats to plain text,
  preserves originals in organized folders, and outputs structured course-content.json ready for
  course-distillation skill. Full pipeline runs locally on your Mac — no cloud costs.
status: active
---

## Trigger Phrases

- "intake this course"
- "process this course folder"
- "prepare [folder name] for distillation"
- "transcribe and extract [course name]"
- "organize and structure [folder]"

## Inputs

### Required

- **Course Folder Path** — Absolute path to raw course materials
  - Example: `./knowledge-base/breakthrough-advertising`
  - Can contain any mix of video, audio, PDFs, documents, images, etc.
  - Script recursively finds all files

### Optional

- **--course-name "Display Name"** — Override auto-detected course name
  - Default: Derived from folder name (spaces + title case)
  - Example: `--course-name "Breakthrough Advertising Bootcamp 2025"`

- **--course-slug course-slug** — Override auto-detected slug
  - Default: Folder name converted to URL-friendly format
  - Example: `--course-slug breakthrough-ads`
  - Must be lowercase, hyphenated, no spaces

- **--whisper-model MODEL** — Transcription model size (choose based on Mac specs + needs)
  - Default: `base.en`
  - Options: `tiny.en`, `base.en`, `small.en`, `medium.en`, `large`
  - See **Whisper Model Guidance** table below for speed/accuracy tradeoffs

## Setup

### One-Time Installation

macOS with Homebrew Python requires a virtual environment (PEP 668). Run once:

```bash
# Create a dedicated virtualenv for this script
python3 -m venv <REPO_ROOT>/scripts/course-intake-env

# Activate and install dependencies
source <REPO_ROOT>/scripts/course-intake-env/bin/activate
pip install openai-whisper pdfplumber python-docx python-pptx openpyxl Pillow beautifulsoup4

# Install ffmpeg (required by Whisper for audio decoding)
brew install ffmpeg

# Verify
python3 -c "import whisper; print('Whisper OK')"

# Deactivate — the script uses the venv Python directly via its shebang
deactivate
```

The script's shebang points directly to the venv Python, so you never need to activate it manually — just run the script normally.

**System Dependencies** (if missing):
- **ffmpeg** — For audio/video processing
  - macOS: `brew install ffmpeg`
  - Already present on most Macs
- **tesseract-ocr** (optional) — For OCR on images without text
  - macOS: `brew install tesseract`
  - Optional; script works without it

## Execution

### Run the Script

```bash
cd <REPO_ROOT>

# Basic usage (uses folder name for course-name and course-slug)
python3 scripts/course-intake.py /path/to/course/folder

# With custom metadata
python3 scripts/course-intake.py /path/to/course \
  --course-name "My Course" \
  --course-slug my-course \
  --whisper-model medium.en
```

### What Happens

1. **Validation** — Checks folder exists, scans for files
2. **Reorganization** — Moves files into `av/` and `misc/` subfolders
3. **Transcription** — Whisper processes all video/audio files
   - Shows progress: `[1/23] Transcribing: Module 1.mp4...`
   - Outputs transcripts to JSON (not separate .txt files)
4. **Extraction** — Converts documents to plain text
   - PDFs → pdfplumber
   - Word docs → python-docx
   - PowerPoint → python-pptx
   - Excel → openpyxl
   - Images → EXIF metadata + note visual content
   - CSVs → parsed with proper delimiter handling
   - HTML → tag-stripped with BeautifulSoup (or regex fallback)
5. **Output Generation**
   - Creates `course-content.json` — Full structured metadata + content
   - Creates `intake-log.md` — Human-readable log of all processing
   - Organizes originals in `av/` and `misc/` (deleted if using `--delete-originals` flag)

### Error Handling

- **Missing dependencies** — Script tells you exactly which to install
- **Bad files** — Logs errors per file, continues processing others
- **Encoding issues** — Tries UTF-8, falls back to latin-1
- **Corrupt documents** — Logs gracefully, doesn't crash pipeline
- **Whisper timeout** — Consider smaller model (base.en vs medium.en)

## Output

### course-content.json Structure

```json
{
  "course_slug": "breakthrough-advertising",
  "course_name": "Breakthrough Advertising Bootcamp 2025",
  "intake_date": "2026-04-11",
  "source_dir": "/absolute/path/to/folder",
  "whisper_model": "base.en",
  "total_sources": 25,
  "total_words": 87432,
  "av_count": 18,
  "misc_count": 7,
  "sources": [
    {
      "id": "001-module-1-core-concepts",
      "original_filename": "Module 1 - Core Concepts.mp4",
      "source_type": "video",
      "category": "av",
      "duration_seconds": 2145,
      "content": "Welcome to Module 1. Today we'll cover the core concepts of...",
      "word_count": 4521,
      "processed_at": "2026-04-11T14:23:00",
      "deleted_original": false
    },
    {
      "id": "002-course-workbook",
      "original_filename": "Course Workbook.pdf",
      "source_type": "pdf",
      "category": "misc",
      "pages": 45,
      "content": "Breakthrough Advertising Workbook\n\nModule 1: Foundations...",
      "word_count": 12000,
      "processed_at": "2026-04-11T14:23:00",
      "deleted_original": false
    }
  ],
  "failed": [
    {
      "filename": "bonus-video.mp4",
      "error": "Whisper transcription failed: CUDA out of memory",
      "deleted_original": false
    }
  ],
  "intake_log": "intake-log.md"
}
```

### intake-log.md

Human-readable log with timestamps:

```markdown
# Course Intake Log

**Course:** Breakthrough Advertising Bootcamp 2025
**Slug:** breakthrough-advertising
**Date:** 2026-04-11
**Folder:** /path/to/folder

## Processing Log

[14:23:01] TRANSCRIBED: Module 1 - Core Concepts.mp4 (4521 words, 35.8 min)
[14:28:45] TRANSCRIBED: Module 2 - Strategy.mp4 (5234 words, 39.2 min)
[14:29:12] EXTRACTED: Course Workbook.pdf (12000 words, pages=45)
[14:29:15] EXTRACTED: Bonus Content.docx (3421 words, paragraphs=89)
[14:29:20] FAILED: broken-video.mp4 (Whisper failed: file corrupted)

## Summary

- Total sources: 25
- AV files: 18
- Misc files: 7
- Total words: 87,432
- Failed: 1
```

### Folder Structure After Processing

```
/path/to/course/
├── av/
│   ├── 001-module-1-core-concepts.mp4
│   ├── 002-module-2-strategy.mp4
│   ├── 003-bonus-interview.mp3
│   └── ...
├── misc/
│   ├── Course_Workbook.pdf
│   ├── Bonus_Content.docx
│   ├── Reference_Spreadsheet.xlsx
│   └── ...
├── course-content.json       (all content + metadata)
├── intake-log.md             (processing log)
└── [original files moved into av/ or misc/]
```

## Chaining to course-distillation

After intake completes:

1. **Load course-content.json** in your system prompt or via file reference
2. **Skip the transcripts globbing** — You already have structured data
3. **Point course-distillation at JSON directly**

Instead of:
```
Point the skill at: ./knowledge-base/email-marketing/transcripts/
```

Do this:
```
Load: ./knowledge-base/my-course/course-content.json

The three agents read:
- sources[].content      (transcript or extracted text)
- sources[].word_count   (for summary stats)
- sources[].source_type  (to handle video vs. PDF context)
- sources[].id           (for unique source reference)
```

**Advantage:** Single JSON file with all metadata, no globbing needed, sources already sorted by filename.

## Whisper Model Guidance

Choose model based on your Mac and accuracy needs. All times are approximate for a 60-minute source.

| Model | Speed (1hr) | Accuracy | RAM | Notes |
|-------|-----------|----------|-----|-------|
| `tiny.en` | 6 min | Fair | 1 GB | Fastest; use for quick previews or low-quality sources |
| `base.en` | 15–20 min | Good | 1 GB | **DEFAULT**; best balance for most courses |
| `small.en` | 30–40 min | Very Good | 2 GB | M1/M2 Macs; noticeably better accuracy than base |
| `medium.en` | 60–90 min | Excellent | 5 GB | M1 Pro/Max; best quality; slow on base M1 |
| `large` | 120+ min | Best | 10 GB | Best accuracy; requires M2 Pro/Max or 32GB+ RAM |

**Recommendations:**

- **M1 MacBook Air** → `base.en` (base or small if you have time)
- **M1 Pro/Max** → `small.en` or `medium.en`
- **M2 Pro/Max** → `medium.en` or `large`
- **For quick intake** → `tiny.en` or `base.en`
- **For publication-quality** → `medium.en` or `large`

## Space Savings & Originals

**File Handling:**

- Original files moved into `av/` and `misc/` subdirectories (not deleted)
- If you want to delete originals after confirmation, modify script line ~500 (marked with `deleted_original` field)
- JSON includes full transcripts/extracted text — originals preserved for reference

**Typical Sizes:**

- 100-hour course → ~300 MB transcripts in JSON
- PDF workbooks → ~100 KB per page extracted
- Complete JSON for 100-hour course → ~50–100 MB file size

## Automation Level

**FULLY_AUTO** — Once dependencies installed, no human intervention needed.

```bash
# Set as cron job (example: daily at 6 AM)
0 6 * * * cd <REPO_ROOT> && python3 scripts/course-intake.py /path/to/new-course \
  --course-name "New Course" --course-slug new-course

# Or Keyboard Maestro macro for instant intake on demand
```

## Troubleshooting

### "Whisper not installed"

```bash
pip3 install openai-whisper
# If that fails, try conda:
conda install -c conda-forge openai-whisper
```

### Transcription stalls or slow

- Use smaller model: `--whisper-model base.en` instead of `medium.en`
- Close other apps to free RAM
- Process one file at a time if you hit memory limits

### "pdfplumber not installed"

```bash
pip3 install pdfplumber python-docx python-pptx openpyxl beautifulsoup4 Pillow
```

### Encoding errors on Windows/older files

- Script automatically tries UTF-8, latin-1, cp1252
- If text looks garbled, check `intake-log.md` for encoding notes

### Course name/slug derivation wrong

- Use `--course-name` and `--course-slug` flags to override
- Slug must be lowercase, hyphenated, no special chars

## See Also

- **course-distillation** — Next step after intake
- **knowledge-learner** (`transcribe.py`) — Older script for transcripts-only (superseded by course-intake)
