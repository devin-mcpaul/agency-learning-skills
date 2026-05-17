# Claim Schema

Every extracted claim follows this structure. This is the atomic unit of knowledge in the system.

---

## Claim Structure

```markdown
### Claim: [One-sentence statement of the claim]

- **Type:** principle | tactic | framework | metric | contrarian
- **Confidence:** low | medium | high
- **Source:** [Author/Course name]
- **Source File:** [transcript filename]
- **Context:** [1-2 sentences on when/where this applies]
- **Evidence:** [What reasoning or data the author provided to support this]
- **Testable:** yes | no
- **Test Idea:** [If testable, how would you validate this?]
```

---

## Claim Types

**Principle** — A fundamental truth that holds across contexts and time. These are the first principles you're hunting for. Example: "Email subject lines that create curiosity gaps consistently outperform descriptive subject lines across industries."

**Tactic** — A specific technique that works now but may be context-dependent or temporary. Example: "Using the word 'update' in subject lines currently bypasses most spam filters."

**Framework** — A mental model or decision-making structure for approaching a category of problems. Example: "The AIDA framework (Attention, Interest, Desire, Action) for structuring email sequences."

**Metric** — A specific benchmark, number, or measurement the author cites. Example: "Cold email sequences should have 4-7 touches over 14-21 days for optimal response rates."

**Contrarian** — A claim that directly contradicts conventional wisdom or what most other sources say. These are your outliers. Example: "Long-form emails outperform short emails for high-ticket offers, contrary to the 'keep it short' advice."

---

## Confidence Levels

**Low** — Single source, no supporting evidence, or pure opinion. Keep but flag for validation.

**Medium** — Multiple sources agree, or single source with strong evidence/data. Worth acting on but track results.

**High** — Validated through your own testing or department results. This is now operational truth.

---

## What Gets Discarded (Not a Claim)

- Motivational filler ("You can do this!" / "Most people fail because they don't try")
- Self-promotion ("In my course..." / "My students have...")
- Obvious statements that aren't actionable ("Email marketing is important")
- Anecdotes used purely for entertainment without an extractable lesson
- Platform-specific UI instructions that will change ("Click the button in the top right")
- Recycled common knowledge presented as insight ("Segment your email list" with no specifics on how or why)

---

## Claim File Format

Each source gets one claims file saved in `knowledge-base/claims/`:

```markdown
# Claims: [Source Title]
**Author:** [Name]
**Source File:** [transcript filename]
**Date Extracted:** [YYYY-MM-DD]
**Total Claims Extracted:** [number]
**Junk Discarded:** [number of items filtered out]

---

### Claim 1: [statement]
- **Type:** principle
- **Confidence:** low
...

### Claim 2: [statement]
- **Type:** tactic
- **Confidence:** low
...
```
