# Validation Framework

## Purpose

Knowledge without validation is just theory. This framework turns extracted principles and outliers into testable hypotheses, designs experiments, and tracks results to determine what actually works in your specific context.

---

## Validation Tiers

### Tier 1: Auto-Test (Low Risk)
These experiments can be run by department agents without human approval:
- The test involves normal work the department already does (e.g., trying a different subject line format)
- Failure has no significant cost (a slightly worse email, a lower-performing post)
- The experiment is bounded and reversible
- Results can be measured by the Scorecard agent

**Process:** Learner writes the experiment → passes to Strategist for awareness → department agents execute as part of normal workflow → Scorecard reports results → Learner updates confidence scores

### Tier 2: Manual Review (High Risk)
These require human sign-off before testing:
- The test involves spending money (ad budgets, tools, services)
- The test affects client-facing work or brand reputation
- The test requires a significant change to existing processes
- Failure could have meaningful negative consequences

**Process:** Learner writes the experiment → flags for human review → human approves/modifies/rejects → if approved, department agents execute → Scorecard reports results → Learner updates confidence scores

---

## Experiment Design Template

Save each experiment in `knowledge-base/experiments/`:

```markdown
# Experiment: [Descriptive Name]
**Date Proposed:** [YYYY-MM-DD]
**Status:** proposed | approved | running | completed | rejected
**Risk Tier:** auto-test | manual-review
**Related Claim:** [Link to claim in claims/ or synthesis/]

## Hypothesis
[Clear statement: "If we [do X], then [Y will happen], because [reasoning from extracted knowledge]"]

## What We're Testing
[The specific principle, tactic, or outlier being validated]

## Test Design
- **What changes:** [Exactly what the department agents will do differently]
- **Control:** [What stays the same for comparison]
- **Sample size / duration:** [How much data or how long to run]
- **Success metric:** [Specific, measurable outcome]
- **Success threshold:** [What number/result confirms the hypothesis?]

## Execution
- **Assigned to:** [Which department agent(s) run this]
- **Start date:** [YYYY-MM-DD]
- **End date:** [YYYY-MM-DD]
- **Checkpoints:** [Any mid-experiment review points]

## Results
- **Outcome:** confirmed | rejected | inconclusive
- **Data:** [Actual results/metrics]
- **Confidence update:** [New confidence level for the claim]
- **Learnings:** [What we now know that we didn't before]
- **Action:** [What changes based on this result — update guides, create skill, discard claim, etc.]
```

---

## Experiment Design Rules

1. **One variable at a time.** Don't test a new subject line format AND a new send time in the same experiment. You won't know what caused the result.
2. **Define success before you start.** If you set the success metric after seeing results, you're just rationalizing.
3. **Set a time limit.** Every experiment has a hard end date. Inconclusive after that? Log it and move on.
4. **Minimum viable test.** Don't over-engineer. The smallest test that could validate or invalidate the hypothesis is the right one.
5. **Kill fast.** If early data clearly shows the hypothesis is wrong, stop the experiment. Don't wait for the end date.

---

## Results Processing

When an experiment completes:

1. **Update the claim's confidence score** in the relevant claims file and synthesis report
   - Confirmed → confidence moves up one level (low → medium, medium → high)
   - Rejected → remove from first principles, move to "disproven" log
   - Inconclusive → no change, propose a redesigned experiment or discard

2. **Update operational guides** if a principle is now validated at high confidence
3. **Create a skill** if the validated knowledge describes a repeatable process
4. **Brief the department** — write a short update for the Strategist and Researcher
5. **Update MEMORY.md** with the validated learning

---

## Experiment Tracker

Maintain a running tracker in `knowledge-base/experiments/tracker.md`:

```markdown
# Experiment Tracker

| # | Experiment | Status | Risk Tier | Start | End | Outcome |
|---|-----------|--------|-----------|-------|-----|---------|
| 1 | Curiosity vs benefit subject lines | completed | auto-test | 2025-03-01 | 2025-03-15 | confirmed |
| 2 | Long-form vs short-form for high-ticket | running | manual-review | 2025-03-10 | 2025-03-24 | — |
```
