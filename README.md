# Support & Sales Cluster

![Preview](docs/preview.svg)

> Part of **Omnica** by Alonza Searer — *omni: we can build anything.*
> Department: **OmniAI** · Status: **Prototype** · Visibility: **public**

Six-bot support/sales cluster with orchestrator, SQLite memory, and human approval queue. Sending is simulated; live LLM/email/auth/payments are roadmap.

## Features

- Six specialized bots + orchestrator
- SQLite memory
- Approval queue — nothing sends without a human

## Status & honest labels

This repository is labeled **Prototype**. Prototype/Demo/simulated
behavior means exactly that: demo data is labeled, sending/payments/AI
are simulated where noted, and nothing here claims customers, revenue,
traction, testimonials, or compliance certification. Compliance wording
is "compliance-ready / HIPAA-aligned" where applicable — never
"HIPAA certified."

Code was copied from existing Omnica packages for this GitHub repackage.

## Tech stack

Python (standard library, offline)

## Quick start

Run the entry point documented in `docs/` / source README; no network needed.

## Usage

Start from the quick start above, then see `docs/STATUS.md` and any
source documentation under `docs/` (including `docs/SOURCE-README.md`
where the original package README was preserved).

## Project structure

- `.gitignore`
- `00-START-HERE.md`
- `LICENSE-GUIDANCE.md`
- `MANIFEST.sha256`
- `config/`
- `data/`
- `docs/`
- `pitch/`
- `run.py`
- `src/`
- `tests/`
- `README.md` — this file
- `docs/STATUS.md` — status and honest-label notes
- `LICENSE-GUIDANCE.md` — license choice still needed (see below)

## Roadmap

- Verify run/build on the owner host and fix any environment gaps.
- Pilot with a real user only after scrub checklist passes.
- Promote status label only when the work demonstrably earns it.

## Contributing

This is an Omnica company repository. Issues and suggestions are welcome
via the contact below; please do not submit secrets, customer data, or
private links in issues or pull requests. Defensive/authorized use only
for security tooling.

## License

No license chosen yet — see `LICENSE-GUIDANCE.md`. All rights reserved
until the owner adds a LICENSE file.

## Contact

- Email: asearerdev@gmail.com
- CodePen: https://codepen.io/asearer
- GitHub: https://github.com/omnica-dev · https://github.com/asearer-dev · https://github.com/asearer
- Pricing in the open: landing pages $249, sites from $499, Care Plans
  from $49/mo, tool pilots 14 days then $49/mo/location.
  Don't see what you need? Ask us.
