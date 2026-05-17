
---
name: create-learner
description: "Scaffolds a new Learner agent for any department. Creates the full folder structure (CLAUDE.md, MEMORY.md, courses/, transcripts/, knowledge-base/, skills/), wired into the Knowledge Learner skill pipeline. Use this whenever someone says 'create a learner', 'add a learner for X', 'new learner', 'set up a learner', 'add a department learner', or mentions expanding the agency with a new learning function. Also trigger when someone asks to 'roll out' or 'spin up' a learner for a new channel, platform, or department."
status: active
---

# Create Learner

This skill scaffolds a fully functional Learner agent inside the agency hierarchy. The new learner arrives ready to accept course materials and run the full 5-phase knowledge pipeline (Ingestion → Extraction → Synthesis → Validation → Distillation) via the shared Knowledge Learner skill at `skills/knowledge-learner/SKILL.md`.

status: active
---

## What You Need From the User

Three things. If the user hasn't specified all three, ask before proceeding:

1. **Domain name** — What the learner covers (e.g., "TikTok", "SEO", "Copywriting", "Facebook Groups")
2. **Strategist** — Which Strategist this learner reports to (e.g., "TikTok Strategist"). If the Strategist doesn't exist yet, confirm with the user whether to create the Strategist folder too.
3. **VP / Parent path** — Which VP or parent folder this sits under (e.g., "VP of Organic"). This determines where in the directory tree the learner lives.

If the user gives you something like "create a learner for TikTok under VP of Organic," you have everything you need — the domain is "TikTok," the strategist is "TikTok Strategist," and the parent is "VP of Organic."

status: active
---

## Build Sequence

### Step 1: Resolve the Full Path

The learner lives at:
```
1 — Marketing/CMO/[VP]/[Strategist]/[Domain] Learner/
```

Check if the VP and Strategist folders already exist. If the Strategist folder doesn't exist, create it (this is common when adding a brand-new channel). If the VP folder doesn't exist, stop and confirm with the user — that's a bigger structural decision.

### Step 2: Create the Folder Structure

Create all of these inside the learner's directory:

```
[Domain] Learner/
├── CLAUDE.md
├── MEMORY.md
├── skills/
├── courses/
│   └── README.md
├── transcripts/
└── knowledge-base/
    ├── claims/
    ├── synthesis/
    ├── experiments/
    └── guides/
```

### Step 3: Write CLAUDE.md

Load the template from `references/claude-template.md`. Fill in these variables:
- `{{DOMAIN_NAME}}` — The domain name (e.g., "TikTok")
- `{{DOMAIN_LOWER}}` — Lowercase version for natural language (e.g., "TikTok", "SEO", "copywriting")
- `{{STRATEGIST_NAME}}` — Full strategist title (e.g., "TikTok Strategist")

### Step 4: Write MEMORY.md

Load the template from `references/memory-template.md`. Fill in `{{DOMAIN_NAME}}`.

### Step 5: Write courses/README.md

Load the template from `references/readme-template.md`. No variables needed — it's universal.

### Step 6: Update the Learner Guide

Open `guides/learner-guide.md` and add a new row to the **Active Learners** table:

```
| [Domain] Learner | [Domain] | [Strategist Name] | [VP]/ |
```

Insert alphabetically by domain name to keep the table organized.

### Step 7: Confirm

Tell the user what was created, where it lives, and that it's ready to accept materials in `courses/`. Remind them:
- Drop PDFs directly into `courses/`
- Add YouTube links to `courses/links.md`
- Local video/audio needs Apple on-device transcription first → place `.txt` files in `transcripts/`

status: active
---

## If the Strategist Is Also New

When the Strategist folder doesn't exist yet, you're creating a new team slot. Create the Strategist folder and note to the user that they'll likely want to populate the rest of the team (Researcher, Copywriter/Ghostwriter, Editor, Manager/Scheduler, Scorecard) at some point. Don't create those roles automatically — that's a separate decision. Just create the Strategist directory as a container for the Learner.

status: active
---

## Edge Cases

- **Learner already exists at that path** — Stop and tell the user. Don't overwrite.
- **Domain name has special characters** — Use the name as-is for the folder name. Keep it readable.
- **User wants a learner outside Marketing** — The path structure still works, just adjust the root (e.g., `2 — Sales/` instead of `1 — Marketing/`). Ask the user to confirm the full parent path.
- **User wants multiple learners at once** — Run the sequence for each one. Create them all, then update the learner guide table once at the end with all new entries.
