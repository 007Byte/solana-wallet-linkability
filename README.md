# Do Separate Wallets Mean Separate Identities? Evidence from Solana

CS 6983 Data-Driven Security and Privacy, Fall 2026 (Prof. Mohit Singhal).
Walker Yturbides and Ninad Rao.

A privacy measurement: how well does public on-chain behaviour alone identify Solana wallets under common control, and what does that cost an adversary? The adversary is an ordinary person with a laptop and a free API key.

This is a measurement, not an exposé. We link wallets to wallets, never to real-world identities.

## Research questions

| ID | Question | Produces |
|---|---|---|
| RQ-a | How accurately does public on-chain behaviour identify wallets under common control, and which signals carry the evidence? | Precision and recall per evidence tier |
| RQ-b | Do candidate linked wallets enter a token before the influencer more often than matched control wallets, and by how much lead time? | Excess early-entry rate, lead-time distribution |
| RQ-c | Which wallet practices measurably break these links, and which only appear to? | Effect size per practice |

## Approach

1. **Baselines first, models second.** A graph heuristic and a feature classifier are measured before any language model. WalletLM has to beat them where hard evidence is absent, and if it does not, we report that.
2. **Leakage-controlled evaluation.** Labels and test evidence come from the same family of signals (shared funders, co-signed transactions, shared bundles), so we hold out one signal source at a time and strip its edges from the model input.
3. **Co-movement is evidence, not a conclusion.** We report tiered evidence and a measured false-positive rate, never a verdict about a person.

Minimum publishable result: measured precision and recall for behavioural wallet linking under the held-out-signal protocol, on a public dataset, before any language model is involved (Phase 4).

## Repository layout

```
src/wallet_linking/
  config.py        machine-specific paths (.env)
  ingest/          MELT JSONL -> Parquet                    (P1)
  parse/           trade parser, deny-list, co-occurrence   (P2)
  baselines/       null model, graph heuristic, classifier  (P3-P4)
  eval/            held-out-signal evaluation               (P4)
  llm/             WalletLM, QLoRA, inference               (P5)
tests/             pytest suite
notebooks/         exploration
scripts/           one-off and batch (e.g. Slurm) scripts
configs/           experiment configs
results/           small result tables and figures (no raw data)
docs/PHASES.md     phase map, ownership, ground rules
```

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
cp .env.example .env        # edit the paths for this machine
pytest
```

## Data

Not in git. The dataset is [MELT](https://github.com/git-disl/MELT) (CC BY-NC 4.0, non-commercial use only). Download `pre_migration_tx.zip` and `bundle.zip` from its README (about 4.3 GB compressed, 14 GB unzipped). The optional `post_migration_tx_1hour.zip` is 27.6 GB compressed and 82.5 GB unzipped. Unzip, set `MELT_RAW_DIR` in `.env`, then convert to Parquet:

```bash
python -m wallet_linking.ingest.to_parquet --stage pre
```

Trade records carry per-trade wallet addresses in `trader_map`. Do not unpickle the `.pkl` files from an untrusted source without checking them first.

## What we will not do

- No real-world identity attribution, and no named influencer-to-wallet mappings (handles are pseudonymised at ingestion).
- No lookup tool that answers "who is behind this token's early buys?".
- No real-time output; any live analysis runs on a 30-day-plus lag.
- Agents hold no private keys and have no signing or transaction-building tools.

## Timeline

Presentation: Tue 1 Dec 2026. Final report: Tue 15 Dec 2026. See `docs/PHASES.md`.
