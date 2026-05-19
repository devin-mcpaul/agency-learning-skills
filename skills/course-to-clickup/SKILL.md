---
name: course-to-clickup
description: >
  Publish a distilled course from `knowledge-base/<slug>/` into a ClickUp doc
  as a navigable page tree optimized for ClickUp AI Q&A. Auto-discovers the
  course layout (modules/, book-build/, flat methodology files), normalizes
  markdown so ClickUp accepts it, splits long files by chapter, and verifies
  the final tree.
  Triggers on: "publish this course to ClickUp", "put the distilled course in
  ClickUp", "create ClickUp pages from knowledge-base/<slug>".
status: active
---

# Course → ClickUp

> Turn `knowledge-base/<course-slug>/` into a ClickUp doc tree that ClickUp AI can answer questions against.

## When to use
- A course has been processed through `course-intake.py` and distilled (modules, methodology, manifest, master note — any combo).
- The user wants to read, search, or ask ClickUp AI questions about it inside ClickUp.

## When NOT to use
- The course hasn't been distilled yet — run the distillation pipeline first.
- The user just wants a one-page summary (paste manually).

## Required inputs
1. **Course slug** — folder name under `knowledge-base/<slug>/` (override base with `AGENCY_KB_ROOT` env var)
2. **ClickUp doc URL** — `https://app.clickup.com/<workspace>/docs/<doc_id>`
   - The doc must already exist with at least one root page; the skill creates children under that root.
3. `AGENCY_CLICKUP_API_KEY` in `.env` (already there).

Ask before running if either is missing.

## How it works

```
python3 publish.py --kb <slug> --doc <clickup-url> [--root-page <page_id>] [--dry-run]
```

The script:
1. Discovers what's in the KB folder (see Layout Discovery below).
2. Builds a page plan (a list of `{name, content_path, parent}` records).
3. Prints the plan and stops if `--dry-run`.
4. Otherwise creates pages in two waves: top-level parents first, then children, capturing IDs as it goes.
5. Normalizes markdown before sending (table fixer in `lib/md_normalize.py`).
6. After creation: lists the doc tree, flags any orphaned/auto-archived pages, and reparents them.

## Layout Discovery (auto-applied, in priority order)

| If KB has… | Skill creates… |
|---|---|
| `modules/<NN>-<slug>-methodology.md` + matching `-reference.md` | One parent page per module (methodology as content) with Reference as child |
| `book-build/final/*master*.md` | "📖 Field Guide" parent; split by `^## Chapter` into child pages |
| `skill-manifest.md` | "🎯 How to Apply" page |
| `final-methodology.md` | "🧭 Cross-Module Synthesis" page |
| `_briefing.md` | Prepended to Field Guide intro (or own page if no master note) |
| Flat top-level `*.md` (no `modules/`) | One page per file, alphabetized |
| `distillation-{sonnet,kimi,haiku}.md` | Skipped — these are intermediates, not user-facing |

Anything else in the KB folder (transcripts, drafts, agent-packets, JSON) is **ignored** — it's source material, not reading material.

## Non-obvious gotchas (all baked into `publish.py`)

1. ClickUp create returns **HTTP 201**, not 200. Accept both.
2. ClickUp's table parser rejects rows with mismatched column counts (400). The normalizer:
   - Pads short rows, truncates long ones to match header column count.
   - Collapses continuation lines (non-`|` lines inside a table block) into the previous row's last cell.
   - Escapes any embedded `|` in continuation text as `\|`.
3. Pages >200kb sometimes fail or render slowly. Split master notes by `^## Chapter` heading.
4. ClickUp occasionally auto-archives a page on creation with no error. Always verify and unarchive + reparent at the end.
5. **DELETE is not supported** (405). To remove a page, `PUT {"archived": true}`.
6. Auth header is `Authorization: <token>` — no `Bearer` prefix.
7. Build parents-then-children to keep recovery clean. A 400 on a child should never orphan a parent.
8. The skill is **idempotent by name**: re-running checks existing page names under the root and skips matches. Safe to retry.

## Outputs

- Print live progress (`✓ <name> → <page_id>`).
- Print a final tree.
- Return the doc URL so the user can click straight in.

## Tested on
- `josh-braun-sales-dna` (full module layout) — 47 pages, ~1MB.
- Run `--dry-run` first on any new course to confirm the discovered plan looks right.
