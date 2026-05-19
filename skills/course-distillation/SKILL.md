
---
name: course-distillation
description: >
  Three-way model distillation pipeline for extracting maximum value from courses, books,
  and methodology-dense training materials. Runs Sonnet (strategy), Haiku (execution), and
  Haiku (reference) as independent readers, then synthesizes their outputs into a final
  methodology and skill manifest. Produces higher-quality extractions than any single model
  because each model's comparative advantage targets a different layer of the material.
status: active
---

# Course Distillation

## Trigger
When someone says: "distill this course", "extract the methodology from", "build a skill manifest from", "run three-way distillation on", "process [course name]", or provides transcripts/PDFs for systematic extraction.

## When to Use This vs. Knowledge Learner
- **Knowledge Learner** → raw ingestion of mixed materials into a claims database + Pinecone/Supabase vectorization. Best for ongoing learning loops.
- **Course Distillation** → deep methodology extraction from a single course or cohesive body of material, producing a final-methodology.md + skill-manifest.md ready for skill builds. Best when you want to build executable skills from a course.

These are complementary. Run Course Distillation first for rich methodology, then Knowledge Learner to vectorize the claims for retrieval.

status: active
---

## Inputs Required

| Input | Required | Notes |
|-------|----------|-------|
| `course_content_json` | Yes | Path to `course-content.json` produced by `course-intake`. **Must exist before distillation begins.** |
| `output_dir` | Yes | Where to write distillation files — must be `knowledge-base/[course-slug]/` |
| `course_context` | Optional | 1-2 sentences on what the course teaches and who made it (auto-populated from JSON if present) |
| `target_skills` | Optional | If you already know which skill domains to prioritize |

> **REQUIRED upstream step:** `course-intake` MUST run before distillation starts. Do not bypass it by running Whisper manually, writing transcripts to /tmp, or reading raw MP4 folders directly. The intake script produces `course-content.json` inside the course folder and organizes all source files into `av/` and `misc/`. Distillation agents read from that JSON — not from loose txt files, not from /tmp. If `course-content.json` does not exist, stop and run `course-intake` first.

status: active
---

## Prerequisites

- `course_dir` exists and contains course materials in any format
- `scripts/course-intake.py` has been run and `course-content.json` exists in the course folder
- `output_dir` (`knowledge-base/[course-slug]/`) exists or can be created

status: active
---

## Execution Steps

### Step 0: Run course-intake (MANDATORY — never skip)

**This step is not optional.** Before doing anything else, verify `course-content.json` exists in the course folder:

```bash
ls "[course_dir]/course-content.json"
```

**If it does NOT exist**, run intake now:

```bash
python3 ./scripts/course-intake.py "[course_dir]" \
  --course-name "[Course Name]" \
  --course-slug [course-slug] \
  --whisper-model base.en
```

> **IMPORTANT:** Do NOT pass `--delete-originals`. Originals are kept by default. The flag exists but should never be used during normal intake — source files are irreplaceable.

Wait for it to finish. It will create:
- `[course_dir]/course-content.json` — structured transcript + metadata for all files
- `[course_dir]/intake-log.md` — processing log
- `[course_dir]/av/` — organized video/audio originals
- `[course_dir]/misc/` — organized document originals

**Do NOT proceed until `course-content.json` exists.** Do not substitute /tmp transcripts, loose txt files, or manual Whisper runs. The JSON is the canonical source of truth for all downstream agents.

**After intake completes**, also copy the transcript content into `output_dir/transcripts/` for permanent storage alongside the distillation outputs:

```bash
mkdir -p "[output_dir]/transcripts"
# Extract transcripts from JSON if needed, or note that course-content.json is the source
```

Then proceed to Step 1.

If starting from a raw folder, everything in `course_dir` must be converted to readable text first. Process every file type:

**Inventory first** — glob the full `course_dir` recursively and categorize every file:

| Type | Extensions | Action |
|------|-----------|--------|
| Text (ready) | `.txt`, `.md` | Use directly |
| PDF | `.pdf` | Read and extract text with Read tool. Save as `[filename].txt` in `output_dir/transcripts/` |
| Word/Docs | `.docx`, `.doc` | Extract text via Bash: `python3 -c "import docx; print('\n'.join([p.text for p in docx.Document('[path]').paragraphs]))"`. Save as `.txt` |
| Slides | `.pptx`, `.ppt` | Extract text via Bash: `python3 -c "from pptx import Presentation; [print(s.text) for slide in Presentation('[path]').slides for s in slide.shapes if s.has_text_frame]"`. Save as `.txt` |
| Video/Audio | `.mp4`, `.mov`, `.webm`, `.mp3`, `.wav`, `.m4a` | Check for existing `.txt` transcript in `output_dir/transcripts/`. If none exists, run: `python3 ./skills/knowledge-learner/scripts/transcribe.py [course_dir]`. Log as "awaiting transcription" and continue with other files if Whisper is unavailable |
| YouTube links | `.url`, `links.md`, `links.txt` | Run `skills/youtube-transcript/SKILL.md` on each URL. Save transcripts as `.txt` in `output_dir/transcripts/` |
| Images | `.png`, `.jpg`, `.gif` | Read visually using the Read tool — extract any text, diagrams, frameworks, or slide content visible in the image. Save extracted content as `.txt` |
| Spreadsheets | `.xlsx`, `.csv` | Read directly. Extract headers, data, and any embedded notes |
| HTML/web | `.html` | Strip tags, extract body text |
| Unknown | anything else | Attempt to read as text. Log if unreadable |

After processing, create `output_dir/ingestion-log.md`:
```markdown
# Ingestion Log — [course_name]
Date: [date]

| File | Type | Status | Notes |
|------|------|--------|-------|
| lesson-01.mp4 | video | ✓ transcribed | 45 min |
| workbook.pdf | pdf | ✓ extracted | 12 pages |
| slides.pptx | slides | ✓ extracted | 34 slides |
| bonus-swipe.docx | doc | ✓ extracted | |
| links.md | youtube | ✓ 3/3 transcribed | |
```

At the end of ingestion, you have a flat list of normalized `.txt` files in `output_dir/transcripts/`. These are what the three distillation agents read.

status: active
---

### Step 1: Inventory & Context Prep

After ingestion, read a representative sample of the normalized files and document:
1. List all ready-to-read files by path and estimated size
2. Note the course author(s), main thesis, and any stated frameworks or named methodologies
3. Write a 3-5 sentence **briefing block** that all three agents will receive as context. Include:
   - Who made it and their credentials
   - What problem the course solves
   - The audience it was made for
   - Any named frameworks or proprietary terminology
   - File types in the source material (e.g., "includes video transcripts, a PDF workbook, and slide decks")

Save this briefing block — you'll inject it into all three agent prompts.

status: active
---

### Step 2: Launch Three Parallel Distillation Agents

Spawn all three agents simultaneously. Each reads the same source material but through a different lens. Give each agent:
- The briefing block from Step 1
- The full list of transcript paths
- Their specific extraction lens (below)
- The output path for their distillation file

**Do not let the agents see each other's output at this stage.** Independence is the point.

Each agent receives:
- The briefing block from Step 1
- **If `course-content.json` exists:** the path to the JSON — instruct them to read it and iterate over `sources[].content` for each source. The JSON contains `course_name`, `source_type`, `original_filename`, and `content` for every file.
- **If no JSON:** the path to `output_dir/transcripts/` — instruct them to glob and read ALL `.txt` files in that directory
- Their specific extraction lens

status: active
---

#### Agent A — Sonnet (Strategy Lens)

**Model:** `claude-sonnet-4-6`
**Output file:** `[output_dir]/distillation-sonnet.md`

**Prompt to use:**

```
You are reading [course_name] by [author]. Your job is NOT to summarize — it is to extract strategic understanding.

BRIEFING: [inject briefing block]

Read the course content from: [course-content.json path]
Parse the `sources` array. For each entry, read `content` (full transcript or extracted text), `source_type` (video/audio/pdf/pptx/docx/etc.), and `original_filename`. Process ALL sources — video transcripts, PDF text, slide decks, workbooks, and any misc files are all present in this single JSON.

Extract across these dimensions:

1. CORE THESIS — What is the single most important claim this course makes? What does the author believe that most people get wrong?

2. THEORETICAL FRAMEWORKS — What mental models or frameworks does the course introduce? For each: name it, describe its structure, explain why it works, and note where it breaks down or has limitations.

3. PARADIGM SHIFTS — What does understanding this course change about how you see the problem? List 3-5 reframes that are non-obvious and wouldn't be found in a generic summary.

4. CRITICAL ANALYSIS — Where is the methodology strong? Where is it weak, incomplete, or context-dependent? What assumptions does it make that might not hold? What did the author probably NOT teach that you'd need to make this work in practice?

5. UNIQUE INSIGHTS — What insights from this course are genuinely non-obvious and not found in typical internet content on this topic?

6. CROSS-SYSTEM CONNECTIONS — How does this methodology connect to or amplify other marketing/copy/growth disciplines?

7. 10X VISION — If someone mastered this methodology and then built the ideal AI-powered system around it, what would that system look like? What would it automate, what would remain human?

8. LIMITATIONS & RISKS — What are the honest failure modes of this methodology? What conditions would make it underperform?

Be self-critical. If something in the course is vague or incomplete, say so. If a framework requires information the course doesn't teach you how to get, flag it. Your output will be compared against two other models, so surface what's genuinely insightful, not just what's comprehensive.

Write your distillation in clean markdown with the sections above as headers.
```

status: active
---

#### Agent B — Haiku 4.5 (Execution Lens)

**Model:** `claude-haiku-4-5-20251001`
**Output file:** `[output_dir]/distillation-execution.md`

**Prompt to use:**

```
You are reading [course_name]. Your job is to extract everything needed to BUILD and EXECUTE a system based on this methodology.

BRIEFING: [inject briefing block]

Read the course content from: [course-content.json path]
Parse the `sources` array. For each entry, read `content` (full transcript or extracted text), `source_type` (video/audio/pdf/pptx/docx/etc.), and `original_filename`. Process ALL sources — video transcripts, PDF text, slide decks, workbooks, and any misc files are all present in this single JSON.

Extract across these dimensions:

1. STEP-BY-STEP PROCESS — What is the exact sequence of steps to apply this methodology? Number every step. Be specific enough that someone with no prior knowledge could execute.

2. VERBATIM PROMPTS & SCRIPTS — Extract every prompt, script, template, or exact phrasing the author provides. Copy verbatim where possible. Label each with its purpose and where in the process it belongs.

3. DECISION RULES — What are the if/then rules embedded in this methodology? (e.g., "if the market is at sophistication level 3, then use X approach"). Extract all decision points.

4. TOOLS & INPUTS REQUIRED — What information, data, tools, or preconditions does each step require? Create a complete dependency map.

5. AUTOMATION MAP — For each step, classify: FULLY_AUTO (AI can do it alone), HUMAN_REVIEW (AI drafts, human approves), or HUMAN_REQUIRED (needs human judgment or data only humans have). Justify each classification.

6. SKILL CANDIDATES — Based on the methodology, list every discrete, reusable operation that could become a standalone skill. For each candidate: name it (kebab-case with course prefix), describe what it does in one sentence, list its inputs, and list what it feeds into. **Every skill must be prefixed with this course's slug — even if a generic version of the skill (headlines, hooks, outreach, email sequences) exists elsewhere. Each course teaches a different method for the same tasks.**

7. IMPLEMENTATION ROADMAP — If building this as an agency system, what's the Phase 1 (minimum viable), Phase 2 (full system), Phase 3 (scaled/automated) build sequence?

8. GOTCHAS & FAILURE MODES — What are the most common ways practitioners get this wrong? What are the non-obvious prerequisites that the course assumes but doesn't always make explicit?

Be exhaustive on the operational details. Your output will be compared against two other models, so the value you add is precision and executability — not analysis.

Write your distillation in clean markdown with the sections above as headers.
```

status: active
---

#### Agent C — Haiku (Reference Lens)

**Model:** `claude-haiku-4-5-20251001`
**Output file:** `[output_dir]/distillation-haiku.md`

**Prompt to use:**

```
You are reading [course_name]. Your job is to create the most comprehensive reference document possible — the thing someone would reach for when they need to look something up mid-execution.

BRIEFING: [inject briefing block]

Read the course content from: [course-content.json path]
Parse the `sources` array. For each entry, read `content` (full transcript or extracted text), `source_type` (video/audio/pdf/pptx/docx/etc.), and `original_filename`. Process ALL sources — video transcripts, PDF text, slide decks, workbooks, and any misc files are all present in this single JSON.

Extract across these dimensions:

1. COMPLETE CONCEPT GLOSSARY — Every term, concept, framework, or named methodology the course introduces. For each: definition, context, and how it's used.

2. ALL FRAMEWORKS (EXHAUSTIVE) — Every framework mentioned, even briefly. Name, structure, use case, and example application.

3. EXAMPLE WALKTHROUGHS — Extract every concrete example, case study, or worked scenario the author provides. For each: what the example illustrates, the before/after, and the key lesson.

4. RULES & HEURISTICS — Every "always do X", "never do Y", "when Z happens, do W" statement. Build a lookup table of rules.

5. SKILL TABLE — For every distinct operation the methodology requires, create a row: | Skill Name | What It Does | Required Inputs | Output | Automation Level |
   **All skill names must be prefixed with this course's slug. Do not omit or share slugs with other courses — even if the domain (headlines, outreach, email) overlaps. This course's methodology is distinct.**

6. FREQUENTLY CONFUSED CONCEPTS — What concepts in this course are commonly misunderstood or conflated? Clarify the distinctions.

7. QUICK REFERENCE CARD — A 1-page summary someone could print and refer to while executing. Prioritize the most-reached-for information.

8. CROSS-REFERENCES — Where does this course reference or depend on concepts from other disciplines? (copywriting, psychology, SEO, etc.) List the connection points.

Be comprehensive. Volume is a feature here — this is a reference document, not a summary. If in doubt, include it. Your output will be compared against two other models, so the value you add is coverage and lookup-ability.

Write your distillation in clean markdown with the sections above as headers.
```

status: active
---

### Step 3: Synthesis — The Debate

Once all three distillation files are written, run a **Synthesis Agent** (use Sonnet for this step).

Read all three distillation files, then produce `[output_dir]/final-methodology.md` using this prompt:

```
You have three independent distillations of [course_name] from three different AI models, each reading through a different lens:
- distillation-sonnet.md → strategic depth, critical analysis, paradigm shifts
- distillation-execution.md → operational execution, verbatim prompts, step-by-step process
- distillation-haiku.md → comprehensive reference, glossary, example walkthroughs

Your job: synthesize these into the definitive final methodology document.

SYNTHESIS PROTOCOL:

1. WHERE ALL THREE AGREE → This is high-confidence canonical methodology. Include as established fact.

2. WHERE TWO AGREE, ONE DIFFERS → Note the majority view as primary, include the minority view as a "practitioner note" if it adds value. Discard if it's just a framing difference.

3. WHERE ALL THREE DIFFER → This is a genuine ambiguity in the course material. Surface it explicitly as a "methodology gap" with your recommendation for how a practitioner should resolve it.

4. UNIQUE INSIGHTS FROM EACH MODEL → The execution distillation may have verbatim prompts Sonnet summarized. Sonnet may have paradigm shifts the execution lens missed. Haiku may have examples neither captured. Pull the best unique contribution from each.

5. CRITICAL SYNTHESIS → Don't just merge — evaluate. What is the single strongest insight from this course? What is its most important limitation? What does a practitioner absolutely need to know to avoid failing with this methodology?

OUTPUT STRUCTURE:

# [Course Name] — Final Methodology

## Core Thesis (1 paragraph)
## Key Frameworks (with structure, use, and limitations)
## Step-by-Step Execution Process (numbered, complete)
## Decision Rules (if/then lookup table)
## Verbatim Prompts & Scripts (from execution distillation)
## Paradigm Shifts (from Sonnet's analysis)
## Methodology Gaps & Honest Limitations
## Practitioner Notes (edge cases, gotchas, context-dependencies)
## Quick Reference Card (from Haiku's extraction)
## 10x Vision (what the ideal AI system built on this looks like)

Be direct. If the course has a weak section, say so. If one model captured something the others missed, include it with attribution (e.g., "[Sonnet noted:]"). The goal is a document that makes any prior reading of the individual distillations unnecessary.
```

status: active
---

### Step 4: Skill Manifest Generation

After `final-methodology.md` is written, run a **Manifest Agent** (use Sonnet) to produce `[output_dir]/skill-manifest.md`:

```
Based on the final methodology for [course_name], generate a complete skill manifest.

Read: [output_dir]/final-methodology.md

For each discrete, reusable operation in the methodology, create a skill specification:

| Field | Description |
|-------|-------------|
| slug | kebab-case, unique across the agency |
| name | Human-readable skill name |
| description | 2 sentences: what it does + what it produces |
| trigger | When should an agent invoke this skill? |
| inputs | Required inputs (bullet list) |
| outputs | What it produces (bullet list) |
| automation_level | FULLY_AUTO / HUMAN_REVIEW / HUMAN_REQUIRED |
| feeds_into | Which downstream skills consume its output |
| priority | P1 (build first) / P2 / P3 |

NAMING RULES:
- **ALWAYS prefix every skill with the course slug** (e.g., `substack-` for The Substack System, `ba-` for Breakthrough Advertising, `ghost-` for Ghostwriter). No exceptions.
- **Do NOT defer to existing generic skills.** Every course produces its own prefixed versions of universal skill domains — headlines, hooks, outreach, guest posts, content repurposing, email sequences, etc. — because each course teaches a *different methodology* for the same task. A `substack-headline-writer` is not the same as `ba-headline-generator` even if they both write headlines.
- **Treat "already covered by another skill" as irrelevant.** Overlap in purpose does not mean overlap in method. Each course's skills encode that course's specific frameworks, prompts, and decision rules.
- Skills should be atomic — one clear job each
- Prefer 10 focused skills over 5 bloated ones

OUTPUT FORMAT:
# [Course Name] — Skill Manifest

## Skill Count: [N]

## Priority 1 Skills (Foundation — build first)
[table]

## Priority 2 Skills (Full System)
[table]

## Priority 3 Skills (Scale & Automation)
[table]

## Pipeline Map
[ASCII diagram showing how skills chain together]

## Recommended Build Order
[numbered list with rationale]
```

status: active
---

### Step 5: Publish to ClickUp (course-to-clickup)

Once `final-methodology.md` and `skill-manifest.md` exist (along with any `modules/`, `book-build/`, or flat top-level `.md` files), publish the knowledge base into ClickUp as a navigable doc tree using the `course-to-clickup` skill.

```bash
python3 ./skills/course-to-clickup/publish.py \
  --kb [course-slug] \
  --doc https://app.clickup.com/<workspace>/docs/<doc_id> \
  --dry-run
```

Review the printed plan, then re-run without `--dry-run` to create pages.

The publisher auto-discovers KB layout (modules, book-build masters, sections, flat methodology files), normalizes markdown for ClickUp's parser (tables, continuation lines), splits long master notes by `^## Chapter`, and verifies the final tree — see `skills/course-to-clickup/SKILL.md` for full behavior and gotchas. The skill is idempotent by page name, so re-runs are safe.

Skipped automatically: `distillation-{sonnet,kimi,haiku,execution}.md` (intermediates), transcripts, agent-packets, JSON.

status: active
---

### Step 6: Quality Check

Before marking complete, verify:

- [ ] `course-content.json` exists inside the original course folder (intake ran properly)
- [ ] `intake-log.md` exists alongside `course-content.json` (confirms intake completed)
- [ ] Transcripts are stored permanently — either inside the course folder (via intake) or copied to `output_dir/transcripts/`. Nothing critical lives only in /tmp.
- [ ] All 3 distillation files exist in `output_dir` and are non-empty
- [ ] `final-methodology.md` includes sections from all three models
- [ ] `skill-manifest.md` has at least one P1 skill
- [ ] Methodology gaps are explicitly called out (not papered over)
- [ ] Every skill slug uses the course prefix (e.g., `substack-`, `ba-`, `ghost-`)
- [ ] No two skills in this manifest share the same slug (within-course uniqueness only — cross-course overlap is expected and intentional)
- [ ] Verbatim prompts from the execution distillation made it into the final methodology

If any check fails, re-run the relevant agent or patch the output directly.

status: active
---

## Output

```
[output_dir]/
├── transcripts/               ← All source material normalized to .txt
│   ├── lesson-01.txt          (from video via Whisper)
│   ├── workbook.txt           (from PDF extraction)
│   ├── slides.txt             (from .pptx extraction)
│   └── ...
├── ingestion-log.md           ← File inventory with type, status, and notes
├── distillation-sonnet.md     ← Strategic depth, paradigm shifts, critical analysis
├── distillation-execution.md  ← Execution steps, verbatim prompts, automation map
├── distillation-haiku.md      ← Comprehensive reference, glossary, examples
├── final-methodology.md       ← Synthesized canonical methodology
└── skill-manifest.md          ← Skill specs with slugs, priorities, and pipeline map
```

status: active
---

## Model Roles (Why Each Model)

| Model | Lens | Comparative Advantage |
|-------|------|-----------------------|
| **Sonnet** | Strategy | Critical analysis, paradigm reframes, honest limitations, cross-system connections. Surfaces what's *genuinely* insightful vs. just comprehensive. |
| **Haiku 4.5 (Execution)** | Execution | Verbatim prompts, operational precision, automation classification, phased roadmaps. Best at turning methodology into buildable systems. |
| **Haiku 4.5 (Reference)** | Reference | Maximum coverage, complete glossaries, example walkthroughs, lookup tables. Volume is a feature — this is the document you reach for mid-execution. |

**Read Sonnet first** (understand the strategy). **Use execution distillation for implementation** (execute the tactic). **Use Haiku reference for lookup** (reference mid-run).

status: active
---

## Automation Level
HUMAN_REVIEW — synthesis step requires judgment on methodology gaps and conflicting model outputs.

## Cadence
On-demand. Run once per course. Re-run if significant new course material is added.

## Feeds Into
- `skills/course-to-clickup/SKILL.md` — publish the distilled KB folder into a ClickUp doc tree for browsing and ClickUp AI Q&A
- `skills/system-build-workflow/SKILL.md` — use skill manifest to drive the build queue
- `knowledge-learner` — vectorize the final methodology claims to Pinecone
- Any skill build that requires course-grounded methodology (point agents at `final-methodology.md`)
