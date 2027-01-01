# Sellability audit — pilot-sellable now vs paid-sellable blockers

Verdict: **pilot-sellable now** as a local, human-supervised support/sales assistant demo-pilot. **Not yet paid-sellable** as a hosted multi-customer product until the blockers below close. Zero customers/traction claimed.

## Pilot-sellable now (verified by tests + demo)

- Six-bot orchestrated runs with audit transcript, turn/cost caps, stop reasons
- KB answers with source citations; unknown questions escalate honestly
- Exact published pricing quotes; local lead capture; local tickets with severity
- Claims Critic blocking bad claims/prices/pressure; approval gate enforced in code
- Feedback, evidence-backed lessons with human approval, retrieval that changes later runs
- Local watch-it-work UI + CLI + exports; labeled, removable demo data

## Paid-sellable blockers

| # | Blocker | Severity | Owner | Fix |
|---|---|---|---|---|
| 1 | No auth / multi-tenancy; UI is localhost no-auth | High | Alonza + build | Accounts, first-admin bootstrap, password/MFA recovery, per-tenant data separation |
| 2 | No live LLM (deterministic KB engine only) | Medium | Build | Implement adapter behind Critic + approval queue; cost caps per tenant; eval set before launch |
| 3 | No email/CRM integration; sends simulated | High | Build | Approved-provider email + CRM sync, only after exact-text approval flow is preserved end-to-end |
| 4 | No payments/Stripe | Medium | Alonza | Link Stripe account, checkout + webhooks, invoicing path |
| 5 | No TLS/hosting story | High | Alonza + build | Hosted deployment with TLS, domain, uptime monitoring; never expose the no-auth UI |
| 6 | Terms/privacy not counsel-reviewed | High | Alonza + counsel | Counsel-reviewed terms, privacy policy, data-retention rules before charging |
| 7 | Backup/restore unproven | Medium | Build | Automated backups + a restore drill on Alonza's host |
| 8 | Support channel/hours undefined | Medium | Alonza | Named support email + hours in the pilot offer; ticket SLA wording |
| 9 | KB is Omnica-seeded only | Low | Alonza | Per-client KB onboarding checklist; reskin config per pilot |

Nothing in the pilot may be marketed as a live AI model, compliance certification, or proven revenue tool. Pricing in `pitch/` is a labeled hypothesis.
