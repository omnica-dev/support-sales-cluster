# START HERE — Omnica Support & Sales Chatbot Cluster (Build 1 of 4)

Alonza's directive (2026-12-30): build all four clusters **individually**, support & sales first. This folder is that first build only. The other three are queued, not merged — see `docs/QUEUE-other-clusters.md`.

## Run it in 60 seconds (offline, Python 3 stdlib only, no API keys)

```bash
cd 01-support-sales
python3 run.py demo            # scripted multi-bot run
python3 run.py serve           # watch-it-work UI at http://127.0.0.1:8765
python3 run.py ask "How much is a landing page for my cleaning company?"
python3 -m unittest discover -s tests -v
```

## What it is

Six bots — Intake/Router, Support, Sales Qualifier, Claims Critic, Memory-Keeper, Follow-up Drafter — passing structured messages through an orchestrator, answering only from a configurable knowledge base (`config/knowledge_base.json`) seeded with verified Omnica facts. Every outbound draft waits for human approval. **Nothing is ever sent**; sends are simulated and labeled.

## Honest labels

- **Live/working:** routing, KB answers with source citations, exact published pricing, local tickets/leads, Claims Critic blocking, approval queue, SQLite persistence, feedback, approved-lesson retrieval, turn/cost limits, local UI, CLI, tests.
- **Simulated:** sending (export draft text only), demo seed data (labeled, removable).
- **Roadmap, not live:** live LLM adapter (interface only, no key, no calls), email/CRM integration, auth/multi-tenancy, payments, hosted deployment. See `docs/sellability-audit.md`.

## Read next

`README.md` → `docs/architecture.md` → `docs/bot-roster.md` → `docs/learning-and-risks.md` → `pitch/one-pager.md`
