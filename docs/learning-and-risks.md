# Learning — honest layers, and the risks

## What "learn" means here (implemented)

1. **Within a run:** bots share the structured transcript.
2. **Long-term memory:** SQLite stores runs, tickets, leads, approvals, feedback.
3. **Lessons with evidence:** Memory-Keeper proposes lessons tied to a source run id (required — no evidence, no lesson). Lessons are **inactive until a human approves them**.
4. **Retrieval that changes behaviour:** approved lessons whose trigger keywords match a new message are injected into that run, can override routing (`route_hint`), and add guidance to the answer. This is covered by an automated test (inactive before approval → active after).
5. **Feedback loop:** human 1–5 ratings are stored; low ratings create a **strategy suggestion** for human review.
6. **Strategy/prompt updates:** suggestions only, status `pending`, **never auto-applied**.

## Roadmap only (not implemented, not claimed)

- Live LLM generation via the adapter interface.
- Fine-tuning a model on cluster data. Later, expensive, hard to undo — deliberately not a starting point.

## Risks and guards

| Risk | Guard in this build |
|---|---|
| Drift (bots wander from roles) | Fixed bot contracts; deterministic engine; critic on every draft |
| Echo chamber (bots reinforce each other's errors) | Answers must cite a KB entry; unknown = escalate, never guess |
| False memory | Lessons need evidence run id + human approval; rejected lessons never retrieve |
| Runaway cost/loops | Hard turn cap + token-estimate cap per run, recorded stop reason |
| Invented claims/prices | Critic blocks non-config prices, certification/compliance claims, traction, pressure tactics; blocked drafts cannot be approved without an edit |
| Sensitive data | Redaction of password/ID/card patterns before storage; visitor warning; no sensitive collection by design |
