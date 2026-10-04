# Phase map

Mirrors the project overview (v1.0). Phases 1-5 are committed before 1 Dec 2026; 6-8 are roadmap.

| Phase | Window | Owner | Code lives in |
|---|---|---|---|
| P1 Foundation | Oct 5-18 | both | `ingest/`, `config.py` |
| P2 Parser + B0 | Oct 12-25 | Ninad | `parse/` (planned) |
| P3 Null model + B1 | Oct 19-Nov 1 | Ninad | `baselines/` (planned) |
| P4 FLOOR: classifier + held-out-signal eval | Oct 26-Nov 8 | Walker | `eval/` (planned) |
| P5 WalletLM | Nov 2-22 | Ninad | `llm/` (planned) |

## Rules

- No real-world identity attribution; link wallets to wallets only.
- Pseudonymise influencer handles (KOL_017) at ingestion.
- No private keys anywhere. No signing or transaction-building tools in agents.
- Data is never committed (see `.gitignore`); each machine points at its own copy via `.env`.
- MELT is CC BY-NC 4.0: non-commercial research use only.
