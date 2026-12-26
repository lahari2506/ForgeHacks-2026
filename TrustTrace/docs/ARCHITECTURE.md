# Architecture

```
React (Vite) --/api--> FastAPI routes --> pipeline.py
                                           1 sanitizer + redactor
                                           2 message_analyzer   (rules)
                                           3 ai_analyzer        (optional LLM, additive)
                                           4 domain_analyzer    (url_guard, DNS, TLS, RDAP, reputation)
                                           5 identity_analyzer  (email/link vs company)
                                           6 evidence_engine    (merge, correlate, graph)
                                           7 risk_engine        (score, category, actions)
                                           8 SQLite
```

## Evidence Correlation Engine
Pure functions with no I/O, tested on their own.
- **Merge:** text indicators merge by type, identity and URL indicators by type and domain. Agreement between modules raises confidence (`1-(1-a)(1-0.5b)`) and keeps both sources.
- **Chains** (direct evidence only):
  - Impersonation: claimed company + bad sender domain + bad link domain
  - Advance fee: payment request + urgency
  - Harvesting: suspicious domain + sensitive request + urgency
- **Graph:** `{nodes, edges}`; relations are CLAIMS_TO_REPRESENT, UNVERIFIED, USES_ADDRESS, LINKS_TO, MATCHES, MISMATCHES, TRIGGERS, CORROBORATES.

## Scoring (config.py)
- Each indicator type counts once.
- Identity signals are capped at 45, URL signals at 45, chain synergy at 15, total at 100.
- A blocklisted URL scores at least 50.
- INCONCLUSIVE: score below 50, no high-severity finding, no email and no URL.

## Data
`investigations`, `extracted_entities`, `findings`, `evidence_graphs`, `integration_logs`, linked with cascade delete. SQLAlchemy 2.0 models; set `DATABASE_URL` for another database (PostgreSQL needs a driver and has not been tested).
