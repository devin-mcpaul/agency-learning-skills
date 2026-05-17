# Ingestion Guide

## Format Handling

### YouTube Videos
1. Check if a `links.md` or `.url` file exists in `courses/` containing YouTube URLs
2. Use the **YouTube Transcript Skill** at `skills/youtube-transcript/SKILL.md` to process all YouTube URLs. It handles single videos, batches, error logging, and transcript cleaning.
3. Transcripts are saved to `transcripts/[video-title].txt` with source headers
4. If a video fails (private, no captions), the transcript skill logs it and skips — no manual intervention needed

### Local Video Files (.mp4, .mov, .webm, .mkv, .avi)
1. **Check** if a matching `.txt` transcript already exists in `transcripts/`
2. If transcript exists → proceed to extraction
3. If no transcript exists → notify the user to run the Whisper transcription script on their Mac:
   - Single learner: `python3 "skills/knowledge-learner/scripts/transcribe.py" <learner-folder>`
   - All learners at once: `python3 "skills/knowledge-learner/scripts/transcribe-all.py"` (from Agency root)
4. Log the file as "awaiting transcription" and continue processing other materials — never block the pipeline
5. Expected transcript location: `transcripts/[filename-slugified].txt`

### Local Audio Files (.mp3, .wav, .m4a, .aac, .ogg)
1. Same flow as video files — check for existing `.txt` transcript in `transcripts/`
2. If transcript exists → proceed to extraction
3. If no transcript exists → same process: user runs the transcription script on their Mac. Log as "awaiting transcription" and continue

### PDFs
1. Read the full PDF content
2. Extract all text — preserve section headers and structure where possible
3. For scanned PDFs (image-based), note as "scanned — may need OCR" and attempt extraction anyway
4. Save extracted text as `transcripts/[filename].txt`

### Text Files (.txt, .md)
1. These are already in readable format
2. Copy to `transcripts/` if not already there, or reference directly during extraction
3. No processing needed

### Blog Posts / Articles
1. If provided as URLs in a `links.md` file, fetch and extract the main content
2. Strip navigation, ads, sidebars — extract the article body only
3. Save as `transcripts/[article-title].txt`

---

## Ingestion Log Format

Create `knowledge-base/ingestion-log.md` with this structure:

```markdown
# Ingestion Log

| # | Source File | Type | Date Processed | Status | Transcript File |
|---|-----------|------|---------------|--------|----------------|
| 1 | email-mastery-course.mp4 | video | 2025-03-22 | complete | email-mastery-course.txt |
| 2 | advanced-sequences.pdf | pdf | 2025-03-22 | complete | advanced-sequences.txt |
| 3 | private-webinar.mp4 | video | 2025-03-22 | failed — no transcript | — |
```

---

## Pre-Processing Checklist

Before starting ingestion:
- [ ] Verify `courses/` folder has new materials to process
- [ ] Check `ingestion-log.md` for already-processed files — never re-process
- [ ] Ensure `transcripts/` folder exists
- [ ] Confirm TranscriptAPI MCP is connected (check ENV.md for API key)

## Local Transcription via Whisper

Local video and audio files are automatically transcribed using OpenAI's Whisper model running on the user's Mac. No API calls, no cost.

**Automatic mode (recommended):** If the user has run `setup-transcriber.sh`, a background watcher runs on their Mac. New media files dropped into any `courses/` folder are transcribed automatically. Transcripts will appear in `transcripts/` within minutes — just check if the transcript exists before proceeding to extraction.

**Manual mode:** If no watcher is running, tell the user to run:
```bash
bash "skills/knowledge-learner/scripts/setup-transcriber.sh"
```
This is a one-time setup that installs Whisper, downloads the model, and starts the background watcher. It also configures auto-start on login.

**Model options** (edit `WHISPER_MODEL` in any transcribe script):
- `base.en` — Default. Good accuracy, ~7x realtime speed
- `small.en` — Better accuracy, ~4x realtime
- `medium.en` — High accuracy, ~2x realtime

If transcripts are found alongside source files in `courses/`, move them to `transcripts/` for consistency.

## Folder Naming Convention

- Transcript filenames match the source filename but with `.txt` extension
- Replace spaces with hyphens, lowercase everything
- Remove special characters
- Example: `Alex Hormozi - Email Marketing Secrets.mp4` → `alex-hormozi-email-marketing-secrets.txt`
