# Synthesis Framework

## When to Run Synthesis

Run synthesis when you have claims extracted from **3 or more sources** on the same topic or domain. Never synthesize from fewer than 3 — you don't have enough signal to separate principles from one person's opinion.

---

## The Synthesis Protocol

### Step 1: Claim Inventory
Load all claims files from `knowledge-base/claims/`. Create a working inventory:
- Total sources processed
- Total claims extracted across all sources
- Claims grouped by topic/theme

### Step 2: Pattern Matching — Find First Principles
Compare claims across sources. Look for:

**High Consensus (3+ sources agree):**
These are your candidate first principles. When multiple independent sources, often with different methodologies and audiences, arrive at the same conclusion — that's signal. Document each with:
- The synthesized principle (in your own words, combining the best articulations)
- Which sources support it
- The evidence strength across sources
- Confidence: **medium** (multi-source consensus, not yet validated by your team)

**Moderate Consensus (2 sources agree):**
Worth noting but not yet a principle. Keep in a "watch list" section. If a third source confirms, promote to first principle.

### Step 3: Outlier Identification
Scan for claims that only 1-2 sources make but that meet ALL of these criteria:
- **Specific** — not vague advice but a concrete, detailed technique or framework
- **Reasoned** — the author explains WHY it works, not just that it does
- **Testable** — you could run an experiment to validate it
- **Contrarian** — it challenges or refines something the majority agrees on

These are your high-value outliers. They might represent a genuine edge. Flag them for validation.

**Discard outliers that are:**
- Vague or unsubstantiated
- Clearly context-dependent to the author's specific situation
- Just a different way of saying what everyone else says

### Step 4: Contradiction Resolution
When sources directly disagree:
1. Document both positions clearly
2. Note the evidence quality behind each
3. Check if they're actually talking about different contexts (e.g., "short emails work best" for B2C vs. B2B)
4. If genuinely contradictory, flag for validation — this is where testing will give you the answer

### Step 5: Junk Purge
After synthesis, do a final kill pass. Remove:
- Claims that appeared in only 1 source AND don't meet the outlier criteria
- Tactics without any underlying reasoning
- Anything time-stamped or platform-version-specific that may already be outdated
- Claims that are just the author's preference dressed up as advice
- Anything you can't explain WHY it would work

---

## Synthesis Report Format

Save to `knowledge-base/synthesis/[topic]-synthesis.md`:

```markdown
# Synthesis Report: [Topic]
**Date:** [YYYY-MM-DD]
**Sources Analyzed:** [number]
**Total Claims Processed:** [number]
**Claims Retained:** [number]
**Claims Discarded:** [number]

---

## First Principles (High Consensus)

### 1. [Principle statement]
- **Consensus:** [X] of [Y] sources agree
- **Supporting sources:** [list]
- **Evidence strength:** strong | moderate | weak
- **Confidence:** medium
- **Application:** [How to apply this in our department]

### 2. [Principle statement]
...

---

## Promising Outliers

### 1. [Outlier claim]
- **Source:** [single source]
- **Why it's worth testing:** [reasoning]
- **Risk level:** low | high
- **Proposed test:** [brief description]

---

## Contradictions to Resolve

### 1. [Topic of disagreement]
- **Position A:** [claim] — Source: [x]
- **Position B:** [claim] — Source: [y]
- **Likely explanation:** [context difference, or genuinely unknown]
- **Resolution plan:** [how to test]

---

## Watch List (Moderate Consensus)

### 1. [Claim]
- **Sources:** [2 sources]
- **Needs:** One more confirming source or direct testing

---

## Discarded (Kill List)

[Brief list of claim categories that were filtered out and why, for transparency]
```

---

## Updating Existing Synthesis

When new sources are processed after an initial synthesis:
1. Re-run synthesis incorporating the new claims
2. Check if any watch list items now have enough consensus to promote
3. Check if any first principles are contradicted by new evidence
4. Update confidence scores
5. **Replace** the old synthesis report — don't append. Keep it clean.
