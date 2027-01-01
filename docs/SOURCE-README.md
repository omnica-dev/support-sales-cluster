# Omnica Support & Sales Chatbot Cluster

A pilot-ready, offline, stdlib-only Python product: a cluster of role-specialized bots that handle support questions and sales qualification for Omnica, with a claims-checking critic and a human approval gate on every outbound draft.

**Bar it was built to:** usable, sellable, pilot-ready, honest labels, sell blockers named plainly, nothing sent to anyone, exact-text approval before any outbound message.

## Contents

| Path | What |
|---|---|
| `00-START-HERE.md` | 60-second start |
| `run.py` | CLI entry point |
| `config/knowledge_base.json` | **Reskin here:** brand, pricing, catalog, KB entries |
| `src/support_sales/orchestrator.py` | Orchestrator, bot behaviours, routing, limits |
| `src/support_sales/critic.py` | Claims Critic |
| `src/support_sales/store.py` | SQLite persistence |
| `src/support_sales/server.py` | Watch-it-work local UI (localhost, no auth) |
| `src/support_sales/cli.py` | demo / ask / chat / serve / stats / export / approvals |
| `src/support_sales/llm_adapter.py` | Pluggable LLM interface — **roadmap, not live** |
| `tests/test_cluster.py` | Test suite |
| `docs/` | Architecture, bot roster, learning/risks, security/privacy, install/run, demo script, sellability audit, queue |
| `pitch/` | One-pager + pilot offer (pricing hypothesis, labeled) |
| `data/` | Local SQLite DB created at runtime (not shipped with data) |

## Commands

```bash
python3 run.py demo
python3 run.py ask "My site is not working, urgent" --name "Sam"
python3 run.py chat
python3 run.py serve --port 8765
python3 run.py stats
python3 run.py export leads --format csv --out leads.csv
python3 run.py export tickets
python3 run.py seed-demo        # labeled demo rows
python3 run.py reset-demo       # remove demo rows
python3 run.py approvals list
python3 run.py approvals approve 1
python3 run.py approvals simulate-send 1   # simulated; exports text only
python3 -m unittest discover -s tests -v
```

Use `--db :memory:` for a throwaway run, or `--db path/to.db` to choose storage.

## Seeded facts (verified, as of 2026-12-30)

Clear no-surprises pricing: Starter Site $499, Business Site $749, Tool/App $999+ scoped in writing, Campaign Landing Page $249 ($149 bundled), Care Plans $49/$79/$99 per month, tools 14-day pilot then $49/mo/location. Catalog: 44 built + 29 roadmap across OmniMed, OmniManu, OmniTrack, OmniSafe, OmniAI, OmniFlow, R&D. Example built products: OmniVisit Clinic/Home Care, AssetCheck, InvoiceChase, Vendor & BAA Tracker, VisitProof, Kept. Contact: asearerdev@gmail.com.

No customers, traction, testimonials, or compliance certification are claimed anywhere. Unknown questions escalate to Alonza instead of being guessed.

## Limitations (plain)

Deterministic keyword/KB engine, not a live AI model. Local single-user tool: no auth, no multi-tenancy, no email/CRM sending, no payments, no hosting/TLS. Full blocker table with owners/fixes: `docs/sellability-audit.md`.
