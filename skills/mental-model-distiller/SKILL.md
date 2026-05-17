---
name: mental-model-distiller
description: >
  Interview the user about a mental model, philosophy, or operating principle
  they want to teach the team, then distill it into a short, memorable written
  guide (~2 min read) saved to guides/. Output combines a sticky frame/name,
  3-4 punchy paragraphs, a contrast table of concrete domain examples, and a
  closing one-line test. Triggers on: "mental model", "operating principle",
  "team philosophy", "turn this into a guide", "build a guide for the team",
  "distill this into a guide", "explainer for the team".
status: active
---

# Mental Model Distiller

> **Purpose:** Turn a mental model the user holds in their head into a sticky, share-ready guide the team can read in under 2 minutes and quote back to each other.

## When to Use

User wants to teach the team how to *think* about something — not how to execute a task. Signals:
- "I want to write a guide on how we think about X"
- "Help me explain X to the team"
- "Turn this philosophy into something I can share"
- "Build a mental model around X"

## When NOT to Use

- Tactical SOPs or step-by-step workflows → use a normal skill template
- Technical documentation → use system-build-workflow
- Long-form essays or thought leadership → this skill optimizes for *short and sticky*, not deep

## The Flow

**Interview → Draft → Frame → Table → Finalize → Save.**

### 1. Interview (sharp, ≤6 questions)

Do not start writing until you understand the model. Ask focused clarifying questions in a single message. Tailor the questions to the model — the list below is a starting palette, not a script.

- **Trigger phrase.** What's the *exact* question you want a team member asking themselves before they start work? (The line that should echo in their head.)
- **Threshold.** When does this principle apply vs not? Is there a rule for the edge case?
- **What it covers.** Is this tool-agnostic or do you want to push toward a specific hierarchy/preference?
- **Failure mode.** What does the team currently do that makes you say "stop"? Concrete examples sharpen the guide more than abstractions.
- **Audience + tone.** Who reads this? Marketers, ops, engineers? Motivational manifesto or operational checklist?
- **Existing language.** Do you already have a name, metaphor, or phrase for this? (Often the user's own words become the frame.)

Bullet-fragment answers are fine. Do not over-interview — six tight questions is enough.

### 2. Draft (short, opinionated, ~2 min read)

Write 3-4 paragraphs max. Structure is flexible — let the model dictate the shape — but every guide should have:

- **A one-sentence subline** under the title that captures the whole idea.
- **A "shift" or "core idea" paragraph** that names the change in thinking.
- **A "workflow" or "how it works" paragraph** if the model has a process.
- **A "mindset we're killing" paragraph** that names the failure mode in the user's own words.
- **A "bar" or "why now" paragraph** if there's a reason this is possible/urgent today.

Voice: punchy, second-person ("you"), short sentences, bold the lines you want quoted back. Cut filler. No throat-clearing intros.

### 3. Frame (find the sticky name)

Before finalizing, propose 3-5 candidate names/frames for the model and recommend one. Good frames are:
- Concrete and visual (verbs/nouns, tasks/assets, labor/leverage)
- Short enough to repeat in Slack
- Teachable in one sentence ("Stop writing emails. Build the email machine.")

Surface the user's own phrasing first — they often gave you the frame in the interview without realizing it.

### 4. Table (contrast + concrete examples)

Most mental models benefit from a two-column contrast table: ❌ Old way / ✅ New way, or Before / After, or Wrong question / Right question. Pull ~5 examples from the user's actual domain (look at their CLAUDE.md, recent work, or ask) — add more only if the model genuinely needs them. Examples must be specific to the team's daily work — generic examples kill stickiness.

Skip the table only if the model genuinely doesn't have a binary contrast.

### 5. Finalize

Close with **a one-line test** the reader can apply tomorrow. ("Before you start any task this week, ask: is this a verb or a noun?")

### 6. Save

Write to `guides/<frame-slug>.md` (e.g. `guides/verbs-to-nouns.md`). After saving, paste the full guide back inline so the user can copy/share immediately without opening the file.

## Length Budget

- Total reading time: **under 2 minutes** (~400-600 words of prose + ~5-row table).
- Paragraphs: 3-5 max.
- Sentences: short. If a sentence runs over two lines on screen, break it.
- Cut anything that doesn't earn its place.

## Quality Bar

A finished guide should pass these checks:
- A team member could read it once and explain it back in their own words.
- At least one line is quotable — the kind of thing that ends up on a Slack pin.
- Examples are from the team's *actual* work, not generic.
- The frame/name is memorable enough to use as shorthand ("is that a verb or a noun?").
- No filler, no hedging, no "in conclusion."

## Reference Example

See `guides/verbs-to-nouns.md` — the canonical output of this skill. Match its rhythm and density when in doubt.
