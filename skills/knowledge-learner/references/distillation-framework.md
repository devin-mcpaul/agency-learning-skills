# Distillation Framework

## Purpose

Distillation converts validated knowledge into operational artifacts that department agents can directly execute. The output is not reference material — it's instructions that produce results.

---

## Output Types

### 1. Operational Guides

Guides go in `knowledge-base/guides/` and are the primary way knowledge reaches the department.

**Guide format:**

```markdown
# Guide: [Action-Oriented Title]
**Last Updated:** [YYYY-MM-DD]
**Confidence:** high | medium
**Based On:** [List of validated principles this guide is built from]

## When to Use This
[Specific trigger — when does an agent reach for this guide?]

## The Process
1. [Step 1 — specific, actionable, no ambiguity]
2. [Step 2]
3. [Step 3]
...

## Key Principles Behind This
- [Why step X works — link to the underlying principle]
- [Why step Y matters — prevents agents from blindly following without understanding]

## Common Mistakes
- [What NOT to do and why]

## Examples
[One concrete before/after or good/bad example]
```

**Guide rules:**
- Every guide must be under 150 lines. If it's longer, break it into multiple guides.
- Write in imperative voice. "Do X" not "You should consider doing X."
- Include the WHY behind each step. Agents that understand the principle adapt better than those following blind instructions.
- Only include validated knowledge (medium or high confidence). Never put untested claims in a guide.

### 2. Skills

When a validated process is repeatable and self-contained, create a proper skill in the learner's `skills/` folder following the skill architecture from `guides/skills.md`:
- `skill.md` under 200 lines
- Supporting files in `references/`
- Three-part trigger description
- Progressive disclosure structure

**When to create a skill vs. a guide:**
- **Skill** = A process an agent will run repeatedly with minimal variation (e.g., "analyze email campaign performance")
- **Guide** = Reference knowledge that informs decisions but isn't a single repeatable workflow (e.g., "principles of high-converting subject lines")

### 3. Memory Updates

Push confirmed learnings to `MEMORY.md`:

```markdown
## Learned Context

### Email Subject Lines (validated 2025-03-22)
- Curiosity-gap subject lines drive higher opens, benefit-driven drive higher clicks
- For our audience, curiosity gaps on promotional emails, benefit-driven on nurture sequences
- Source: Synthesis of 5 courses, validated via A/B test (Experiment #1)
```

**Memory rules:**
- Only write HIGH confidence validated learnings to memory
- Keep entries concise — the principle plus context, not the full story
- Replace outdated entries when new validation contradicts old learnings
- Stay under 200 lines total in MEMORY.md

### 4. Department Briefings

After completing a synthesis or validation cycle, write a briefing for the Strategist:

```markdown
# Learner Briefing: [Topic]
**Date:** [YYYY-MM-DD]

## What Was Learned
[2-3 sentence summary of the knowledge extraction cycle]

## Key Findings
[Numbered list of the most important validated principles — max 5]

## What Changed
[Any updates to existing guides, skills, or memory]

## Recommended Actions
[Specific things the Strategist should direct the team to do differently]

## Open Questions
[Anything that needs more testing or human input]
```

---

## Distillation Checklist

After every synthesis or validation cycle:
- [ ] Create or update guides for any newly validated principles
- [ ] Create skills for any repeatable validated processes
- [ ] Update MEMORY.md with high-confidence learnings
- [ ] Write a department briefing for the Strategist
- [ ] Remove or archive any guides based on now-disproven claims
- [ ] Update the synthesis report with new confidence levels

---

## Quality Standard

The test for every distilled artifact: **Could an agent with no prior knowledge of this topic pick up this guide/skill and produce results at or above the level of the person who originally taught it?**

If the answer is no, the guide isn't specific enough. Add more detail, examples, or break it into smaller pieces.
