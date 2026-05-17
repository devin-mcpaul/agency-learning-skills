# agency-learning-skills

A set of Claude Code [skills](https://docs.claude.com/en/docs/claude-code/skills) for turning courses, books, and training materials into structured, executable knowledge.

The pipeline:

```
raw course folder
   │
   ▼  course-intake     ── transcribes A/V, extracts docs → course-content.json
   ▼  course-distillation ── 3-model deep read → final-methodology.md + skill-manifest.md
   ▼  knowledge-learner ── 5-phase pipeline → claims DB, guides, hypotheses
```

## Skills

| Skill | Purpose |
|---|---|
| [`course-intake`](skills/course-intake/SKILL.md) | Reorganize a raw course folder, transcribe audio/video with Whisper locally, convert all docs to text, emit a structured `course-content.json`. |
| [`course-distillation`](skills/course-distillation/SKILL.md) | Three-way model distillation (Sonnet strategist + 2× Haiku readers) → final methodology + skill manifest ready to build from. |
| [`knowledge-learner`](skills/knowledge-learner/SKILL.md) | Full 5-phase pipeline (Ingestion → Extraction → Synthesis → Validation → Distillation) for ongoing learning loops. |
| [`create-learner`](skills/create-learner/SKILL.md) | Scaffold a new Learner agent (folder structure + wiring) for a new domain or department. |
| [`mental-model-distiller`](skills/mental-model-distiller/SKILL.md) | Interview a teammate about a mental model and produce a ~2-min sticky guide for the team. |

## Install

1. Clone this repo somewhere on your machine.
   ```bash
   git clone https://github.com/devinmcpaulgit/agency-learning-skills.git
   cd agency-learning-skills
   ```
2. Symlink (or copy) the skills into your Claude Code skills directory:
   ```bash
   ln -s "$PWD/skills/"* ~/.claude/skills/
   ```
   Or add this repo's `skills/` to a project's `.claude/` so the team picks them up automatically.

3. For `course-intake`, set up the Python env once:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install openai-whisper pdfplumber python-docx python-pptx openpyxl Pillow beautifulsoup4
   ```

## Usage

In Claude Code, just describe what you want:

- "Intake this course folder: `~/Downloads/some-course`"
- "Distill this course"
- "Learn from these materials and build a knowledge base"

Claude will pick the right skill and follow the workflow.

## Notes for teammates

- Skills reference repo-relative paths (`./scripts/course-intake.py`, `./skills/...`). If you move things, update those.
- `course-intake.py` deletes nothing by default — originals are preserved.
- Whisper runs locally on your Mac. No cloud transcription costs.
