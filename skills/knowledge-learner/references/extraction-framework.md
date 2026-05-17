# Extraction Framework

## The Extraction Protocol

Your goal is to read a transcript or document and extract every distinct, actionable claim the author makes — then ruthlessly discard everything else.

---

## Step-by-Step Process

### Step 1: Full Read
Read the entire transcript/document without extracting anything. Get the full picture first. Note:
- What is the author's main thesis?
- What is their credibility basis? (experience, data, case studies)
- What is the overall quality level? (original research vs. regurgitated advice)

### Step 2: Claim Extraction Pass
Go through the material again, this time pulling out every distinct claim. Ask for each potential claim:

1. **Is this actionable?** Can someone do something differently based on this? If no → discard.
2. **Is this specific?** Does it include enough detail to act on? "Write good subject lines" → discard. "Use curiosity gaps in subject lines by stating an unexpected outcome without revealing how" → keep.
3. **Is this the author's actual insight or common knowledge?** If you've seen this exact advice in 10 other places with no additional depth → discard.
4. **Does this have reasoning behind it?** Claims with "because X" are more valuable than bare assertions.

### Step 3: Classification
Classify each claim using the schema in `claim-schema.md`. Pay special attention to:
- **Principles vs. Tactics** — Principles explain WHY something works. Tactics explain WHAT to do. A principle ages well. A tactic might not.
- **Contrarian claims** — Anything that contradicts mainstream advice. These are high-value because they're either wrong (filter out in synthesis) or they represent an edge (worth testing).

### Step 4: Junk Filtering
Be aggressive. A good extraction from a 60-minute course should yield 15-40 claims, not 100. If you're keeping everything, you're not filtering hard enough.

**Red flags that something is junk:**
- The author repeats the same point in slightly different words (keep the best version only)
- "In my experience..." with no specifics about what the experience was
- Advice that applies to everything and therefore means nothing
- The author is clearly selling their next product/course/service
- Theoretical claims with zero evidence ("I believe that...")
- Analogies and stories — extract the lesson, discard the story itself

### Step 5: Quality Assessment
At the end of each extraction, rate the source:

```markdown
## Source Quality Assessment
- **Signal-to-noise ratio:** high | medium | low
- **Originality:** high (novel insights) | medium (good synthesis) | low (recycled)
- **Evidence quality:** data-backed | experience-backed | opinion-only
- **Recommended for synthesis:** yes | no (if too low quality, flag it)
```

---

## Extraction Examples

### Good Extraction
Source says: "We tested 47 different subject line formats across 2.3M emails. Curiosity-gap subject lines had a 34% higher open rate than benefit-driven subject lines, but benefit-driven subject lines had 12% higher click-through rates. The takeaway: use curiosity for opens, benefit for clicks."

**Claim:** Curiosity-gap subject lines drive ~34% higher open rates than benefit-driven subject lines, but benefit-driven lines drive ~12% higher click-through rates — optimize subject line style based on whether you're optimizing for opens or clicks.
- **Type:** principle
- **Confidence:** medium (single source but data-backed with large sample)
- **Evidence:** Test of 47 formats across 2.3M emails

### Bad Extraction (Don't Do This)
Source says: "Email marketing is one of the most powerful tools in your arsenal. I've been doing this for 15 years and I can tell you, if you're not sending emails, you're leaving money on the table."

This is filler. There is no extractable claim. Discard entirely.

---

## Output
Save the completed claims file to `knowledge-base/claims/[source-name]-claims.md` following the format in `claim-schema.md`.
