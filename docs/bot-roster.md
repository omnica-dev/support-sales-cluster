# Bot roster & contracts

| Bot | Job | May do | May never do |
|---|---|---|---|
| Intake/Router | Classify support / sales / unknown; redact sensitive text; warn visitor | Route, escalate unknowns | Guess an answer |
| Support | Answer from KB with `[Source: kb:<id>]`; open local ticket with severity; escalate | Cite KB, create ticket | Invent fixes, collect passwords/medical/financial details |
| Sales Qualifier | Capture business type, need, timeline, optional budget band; recommend only catalog/pricing in config; quote exact totals; capture lead locally | Quote published prices | Discount, invent products, pressure |
| Claims Critic | Check every outbound draft vs KB/pricing | Block unsupported claims, price deviations, compliance/certification language, invented traction/testimonials, pressure tactics | Approve its own blocks — blocked drafts need a human edit + re-check |
| Memory-Keeper | Propose lessons (with evidence run id); retrieve **approved** lessons into later runs | Suggest | Activate its own lessons |
| Follow-up Drafter | Draft the follow-up message | Draft | Send — drafts go to the human approval queue; send is simulated |

**Human (Alonza):** approves/edits/rejects every draft, approves/rejects lessons and strategy suggestions, rates answers. Exact-text approval is the only path to a (simulated) send.
