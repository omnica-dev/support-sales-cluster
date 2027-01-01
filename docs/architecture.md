# Architecture

```
Visitor ──> Intake/Router ──> Orchestrator ──┬─> Support ────────┐
                                             ├─> Sales Qualifier ┤
                                             │                   v
   Memory-Keeper (approved lessons) ─────────┤        Follow-up Drafter
                                             │                   v
                                             └──────────> Claims Critic
                                                                 v
                                              Human approval queue (approve/edit/reject)
                                                                 v
                                              Simulated send = export draft text only
```

- **Structured messages:** every hop is `{sender, recipient, kind, content, meta}` and is written to the SQLite audit transcript (`messages` table), so any run can be replayed bot-by-bot in the UI.
- **Deterministic local engine:** routing + KB keyword scoring + pricing rules over `config/knowledge_base.json`. Same input, same output. No network, no API key.
- **LLM adapter (roadmap):** `llm_adapter.py` defines the interface; the shipped `OfflineAdapter` refuses with a clear error. A future live adapter must sit behind the Claims Critic and the approval queue, never around them.
- **Limits:** hard turn cap and token-estimate cap from config (`limits`), enforced every run; `stopped_reason` records `completed`, `turn-limit`, or `cost-limit`. Token estimate = words × 1.3 — a budgeting guardrail, not a billing meter.
- **Persistence:** SQLite (`data/cluster.db` by default): runs, messages, tickets, leads, approvals, feedback, lessons, strategy suggestions.
- **UI:** stdlib `http.server` on 127.0.0.1, no auth (warned in-page), JSON endpoints under `/api/`.
- **Module map:** `orchestrator.py` (bots+routing), `critic.py` (claims), `store.py` (SQLite), `server.py` (UI), `cli.py`, `llm_adapter.py`.
