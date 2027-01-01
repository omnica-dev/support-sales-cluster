# Install, run & demo script

## Install

Nothing to install. Python 3.10+ standard library only; works offline; no API keys.

## Run

```bash
cd 01-support-sales
python3 run.py demo                 # scripted sales + support + unknown run
python3 run.py serve                # http://127.0.0.1:8765 (local-only, no auth)
python3 run.py ask "How much is a starter website?"
python3 run.py chat
python3 run.py stats
python3 run.py export leads --format csv --out leads.csv
python3 run.py seed-demo            # labeled demo rows
python3 run.py reset-demo           # remove demo rows
python3 -m unittest discover -s tests -v
```

Data lives in `data/cluster.db` (created on first run). `--db :memory:` for throwaway runs.

## 3-minute demo script

1. `python3 run.py serve`, open the UI. Point at the local-only/no-auth warning and "no live AI model" label — honesty first.
2. Ask: *"How much is a landing page for my cleaning company this month?"* → Sales Qualifier quotes exactly $249 from published pricing, lead captured locally, follow-up draft lands in the approval queue. Nothing sent.
3. Click **Try a support question** → ticket created with severity, KB answer with source citation.
4. Click **Try an unknown question** → honest "I don't know," escalated to Alonza, pending lesson proposed (inactive until approved).
5. Approve a draft, then **Simulate send** → labeled simulated, text exported only. Try simulate-send on a pending draft → refused.
6. Approve the pending lesson, ask a matching question → watch Memory-Keeper inject it into the transcript.
7. Show counters (turns, token estimate) and `reset-demo` removing labeled demo data.
