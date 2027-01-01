# Security & privacy

- **Local-only:** UI binds 127.0.0.1 and has **no authentication** — warned in the UI and docs. Do not expose it to a network or the internet.
- **No outbound anything:** no email, no webhooks, no network calls, no API keys. "Send" is simulated and only exports draft text.
- **No secrets in the package:** no credentials, tokens, private server links, or hostnames. Contact shown is the public asearerdev@gmail.com.
- **Sensitive data:** visitors are warned not to paste passwords, medical, or financial details. Password/ID/card-looking patterns are redacted before storage. Support flow asks for general descriptions only.
- **Data at rest:** one local SQLite file (`data/cluster.db`). Back it up like any business file; delete demo rows with `reset-demo`. Encryption at rest, access control, and retention policy are paid-sellable blockers (see sellability audit), not present in this pilot build.
- **Approval integrity:** unapproved, blocked, or rejected drafts cannot be (simulated-)sent — enforced in code and tests, not just UI.
- **Compliance honesty:** no compliance certification is claimed for this product or Omnica. Wording is "compliance-ready architecture" where applicable, with deployment/agreements/policies still on the operator.
