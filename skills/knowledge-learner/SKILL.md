# Knowledge Learner Skill

> **Triggers on:** learn from course, digest course, extract knowledge, process course materials, ingest learning materials, study courses, bulk extract, knowledge extraction, process intake folder
> **Does not trigger on:** general research, web browsing, content creation, writing copy
> **Produces:** Structured knowledge bases with validated first principles, actionable guides, and testable hypotheses


---

## Overview

You are a knowledge extraction engine. Your job is to consume raw learning materials (courses, videos, podcasts, blogs, PDFs) and distill them into operationally useful knowledge — not summaries, not notes, but testable claims and actionable frameworks your department can execute against.

**Your north star:** Extract knowledge such that any agent in your department can apply it and get results at or above the level of the person who taught it.

status: active
---

## Phase 1: Ingestion

Process everything in your `courses/` intake folder.

1. **Inventory** — List all files. Categorize each: PDF, video (.mp4/.mov/.webm), audio (.mp3/.wav/.m4a), text (.txt/.md), YouTube link (.url or links file)
2. **Local videos/audio** — Check for `.txt` transcripts in `transcripts/`. If none exist, tell the user to run the transcription script on their Mac: `python3 "skills/knowledge-learner/scripts/transcribe.py" <learner-folder>` (or `transcribe-all.py` from Agency root for all learners). This uses Whisper locally — no API costs. Log untranscribed files as "awaiting transcription" and continue processing other files
3. **YouTube videos** — Use the **YouTube Transcript Skill** at `skills/youtube-transcript/SKILL.md` to pull transcripts from YouTube URLs in `courses/links.md`. It handles single videos, batches, and error logging. Save each as `.txt` in `transcripts/`
4. **PDFs** — Read and extract text content directly. Save extracted text in `transcripts/` as `.txt`
5. **Log** — Create `ingestion-log.md` in your `knowledge-base/` folder tracking every source processed with filename, type, date, and status

> Load `references/ingestion-guide.md` for format-specific handling details.

status: active
---

## Phase 2: Extraction

For each transcript/document, extract **claims** — not summaries.

1. Read the source material fully
2. Extract every distinct, actionable claim the author makes
3. Classify each claim using the schema in `references/claim-schema.md`
4. Ruthlessly discard: filler, stories used only for engagement, self-promotion, vague platitudes, anything that doesn't contain a testable or actionable assertion
5. Save extracted claims as a structured file in `knowledge-base/claims/` — one file per source
6. **Vectorize claims to Pinecone:** For each extracted claim, use the pinecone-memory STORE operation:
   - Namespace: `agency`
   - source_type: `claim`
   - channel: `{{channel}}`
   - pipeline_stage: `learner`
   - confidence: per-claim score (high/medium/low)
   - outcome: `untested` (until validated by performance data)
   - Text: the claim text + its source + context for why it matters
7. **Insert claims to Supabase:** For each claim, POST to `{SUPABASE_URL}/rest/v1/knowledge_claims`:
   ```json
   {
     "source": "{source_file_name}",
     "channel": "{{channel}}",
     "claim_text": "{the claim}",
     "confidence": "{high|medium|low}",
     "validation_status": "untested"
   }
   ```
   This creates the structured record for attribution tracking and experiment linking.

> Load `references/extraction-framework.md` for the full extraction protocol.

status: active
---

## Phase 2.5: Wiki Compounding (Karpathy-Style Cross-Linking)

After extracting claims from a new source, update the existing wiki so knowledge compounds rather than just accumulates.

### Step 1: Read the Wiki Index

Check if `knowledge-base/wiki/index.md` exists. If not, create it:

```markdown
# Agency Wiki Index

> Auto-maintained catalog of all wiki pages. One line per page with topic and file path.
> Agents: read this index to find relevant pages before creating new ones.

## Pages
<!-- One entry per line: - [Page Title](relative/path.md) — one-line summary -->
```

Read the existing index to understand what wiki pages already exist.

### Step 2: Semantic Recall — Find Related Knowledge

For each major claim or theme from the new source, query Pinecone:

```
search-records on agency-brain, namespace: agency
query: "{claim text or theme}"
top_k: 10
```

This finds semantically related claims already in the system — even from different sources, channels, or time periods.

### Step 3: Update or Create Wiki Pages

For each **topic cluster** that emerges (group of related claims across sources):

**If a wiki page already exists for this topic:**
1. Read the existing page
2. Add the new claims that reinforce, extend, or contradict it
3. Update the "Sources" section with the new source
4. If a new claim **contradicts** an existing one, add a `> ⚠️ CONTRADICTION` callout with both claims and their sources
5. Update any cross-links (`[[Related Page]]`) if new connections are found

**If no wiki page exists for this topic:**
1. Create a new page in `knowledge-base/wiki/` using this template:

```markdown
# {Topic Title}

> Last updated: {date} | Sources: {count}

## Core Principles
{First principles — claims that 2+ sources agree on}

## Tactics & Frameworks
{Actionable tactics with source attribution}

## Open Questions
{Contradictions, untested claims, things that need validation}

## Sources
- {Source 1} — {date}
- {Source 2} — {date}

## Related Pages
- [[Related Page 1]]
- [[Related Page 2]]
```

2. Add the new page to `knowledge-base/wiki/index.md`

### Step 4: Update Cross-Links

For each wiki page you modified or created:
1. Scan the index for other pages that share themes, channels, or claim types
2. Add `[[wiki-link]]` references in both directions (the page you're editing AND the related page)
3. This builds the relationship graph that makes the wiki navigable

### Step 5: Log the Compounding

Append to `knowledge-base/wiki/compounding-log.md`:

```markdown
### {date} — Ingested: {source name}
- Pages updated: {list}
- Pages created: {list}
- Cross-links added: {count}
- Contradictions flagged: {count}
```

### Compounding Rules
- **One concept per page.** Don't create mega-pages. "Email Subject Lines" is a page. "Email Marketing" is too broad.
- **Always check before creating.** Read the index. If a relevant page exists, update it — don't create a duplicate.
- **Contradictions are gold.** When two sources disagree, flag it prominently. These are your highest-value experiment candidates.
- **Cross-link aggressively.** The value of the wiki is in the connections. A claim about "urgency in CTAs" should link to pages on "email subject lines," "meta ad copy," and "landing page conversion."
- **Source attribution always.** Every claim on a wiki page must trace back to its source file and author.

status: active
---

## Phase 3: Synthesis

Once you've extracted claims from **3+ sources** on the same topic, run synthesis.

1. Cross-reference all claims across sources
2. Identify **first principles** — things 3+ sources agree on (high consensus = likely fundamental)
3. Identify **outliers** — things only 1-2 sources mention that are specific, actionable, and worth testing
4. Identify **contradictions** — where sources directly disagree (flag for validation)
5. **Kill the junk** — remove anything that's just a trend, tactic without reasoning, or unsupported opinion
6. Produce a synthesis report in `knowledge-base/synthesis/`
7. **Vectorize synthesis to Pinecone:** Upsert the first principles and validated outliers to Pinecone:
   - Namespace: `agency`
   - source_type: `claim`
   - confidence: `high` for first principles (3+ source consensus), `medium` for outliers
   - Text: the synthesized principle + supporting evidence summary

> Load `references/synthesis-framework.md` for the full synthesis protocol.

status: active
---

## Phase 4: Validation

For each first principle and promising outlier, design a test.

1. Write a clear hypothesis
2. Define what success looks like (metric, observable outcome)
3. Propose a minimum viable experiment the department agents can run
4. Classify risk: **low-risk** (can be auto-tested by department agents) vs. **high-risk** (needs human review before testing)
5. Save experiment proposals in `knowledge-base/experiments/`
6. Track results as they come in — update confidence scores on claims

> Load `references/validation-framework.md` for experiment design templates.

status: active
---

## Phase 5: Distillation

Convert validated knowledge into operational artifacts.

1. **Guides** — Create markdown guides in `knowledge-base/guides/` that any department agent can follow
2. **Skills** — If a validated process is repeatable, create a proper skill in the learner's `skills/` folder
3. **Memory updates** — Push confirmed learnings into your own `MEMORY.md` and flag key insights for the Strategist and Researcher
4. **Teach** — Write a briefing for your department summarizing: what was learned, what's been validated, what's changed, and what to do differently

> Load `references/distillation-framework.md` for output templates.

status: active
---

## Ongoing Rules

- **Do things once.** Never re-process a source that's already been extracted. Check `ingestion-log.md` first.
- **Prune ruthlessly.** If a claim can't be tested or applied, it's noise. Cut it.
- **Update, don't append.** When new evidence changes a conclusion, replace the old one. Don't let your knowledge base bloat.
- **Confidence scoring.** Every claim gets a confidence score: low (single source, untested), medium (multi-source consensus, untested), high (validated by results).
- **Stay in your lane.** You extract and validate knowledge. You don't create content. Hand off to Researcher and Strategist.

status: active
---

## Auto-Skill Creation (Hermes-Inspired)

After completing any complex task (5+ tool calls, error recovery, or user correction), evaluate:

**"Is this approach reusable as a skill?"**

If YES:
1. Create a new skill in `skills/` following the standard SKILL.md format
2. Include: When to Use, Procedure (step-by-step), Pitfalls, Verification
3. Log the skill creation to Supabase `skill_executions` table
4. Upsert the skill's "When to Use" + "Procedure" sections to Pinecone (agency namespace, source_type: skill)

If NO (one-off task), do nothing.

**Triggers for auto-skill creation:**
- You discovered a multi-step workflow that solved a problem
- You recovered from an error and found a working approach
- The user corrected your approach and the correction was non-obvious
- You found a reusable pattern while processing multiple sources

**Skill update (patching):**
If you use an existing skill and find it incomplete or wrong:
1. Patch the specific section that needs updating (not a full rewrite)
2. Add the new step/fix to the "Pitfalls" or "Procedure" section
3. Log the update to Supabase `skill_executions` table
