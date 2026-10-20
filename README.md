# Do Separate Wallets Mean Separate Identities? Evidence from Solana

CS 6983 Data-Driven Security and Privacy, Fall 2026 (Prof. Mohit Singhal).
Walker Yturbides and Ninad Rao.

A privacy measurement: how well does public on-chain behaviour alone identify Solana wallets under common control, and what does that cost an adversary? The adversary is an ordinary person with a laptop and a free API key.

This is a measurement, not an exposé. We link wallets to wallets, never to real-world identities.

## Research questions

| ID | Question | Produces |
|---|---|---|
| RQ-b (primary, hypothesis H1) | Do the same wallets, or groups of wallets, enter tokens before a documented KOL more often than chance predicts, and how far ahead? Three stages: recurrence, group consistency, lead time | Excess early-entry rate, group persistence, lead-time distribution |
| RQ-a (method validation) | How well does behaviour alone recover links shown by independent on-chain evidence (shared funder, bundle, transfer), and which signals carry the evidence? | Precision and recall per evidence tier |
| RQ-c (evasion) | Which wallet practices measurably break these links, and which only appear to? | Effect size per practice |

## Approach

1. **Baselines first, models second.** A graph heuristic and a feature classifier are measured before any language model. WalletLM has to beat them where hard evidence is absent, and if it does not, we report that.
2. **Leakage-controlled evaluation.** Labels and test evidence come from the same family of signals (shared funders, co-signed transactions, shared bundles), so we hold out one signal source at a time and strip its edges from the model input.
3. **Co-movement is evidence, not a conclusion.** We report tiered evidence and a measured false-positive rate, never a verdict about a person.

**Scope.** In one semester this project proves the phenomenon and the building blocks of a later live system on historical data, and, as stretch work, four small feasibility checks of the collector. The blocks are derived from the live architecture in `docs/LIVE_ARCHITECTURE.md`; continuous live collection is the next step and is not part of this project (`docs/PLAN_v3.md` section 0).

Primary result: the outcome of H1 (strong, partial or none, against a base-rate null with matched controls and placebo anchors), with RQ-a precision and recall per evidence tier under the held-out-signal protocol; a negative H1 is a finding about wallet separation. The language-model comparison and the collector checks are stretch work.

**Proposal.** The 3-page proposal for the professor and the detailed 9-page version are in `docs/proposal/` (complete; not to be edited).

**How the research is documented:** `docs/RECORD_KEEPING_STANDARD.md`, `docs/RESEARCH_PLAN.md`, `docs/ROADMAP.md`, `docs/EXPERIMENT_REGISTER.md`.

**Where we are (20 Oct 2026).** Read `docs/STATUS.md` first (what was done, the results register with each result's status, what is next); `results/README.md` indexes every result file. **RQ-b / H1 (primary result):** no support; at equal size, KOL anchors have *fewer* recurrers than matched placebos on the pre-registered validation window (-0.193, 95% interval -0.265 to -0.125, tier none, robust; the window had earlier been inspected by exploratory tests, see `docs/DEVIATIONS.md` X-01) and in the never-inspected locked test (-0.230, underpowered, grid-dependent): three windows agree. **RQ-a / H2:** a strong label-free baseline (similarity of activity and trade size) sets the bar; on the locked test, run once on 20 Oct under a protocol tagged before any score (`docs/RQA_LOCKED_TEST_PROTOCOL.md`, E-034), a gradient-boosting model on behavioural pair features beat that baseline for **transfer-linked pairs only** (AUPRC difference +0.604, Holm-adjusted p 0.021) and did **not** do so for funder-linked (+0.278, adjusted p 0.322) or bundle-linked (+0.168, 0.275) pairs. Secondary analyses (E-036): transfer is stable across the activity floor, the template filter and the negative sampler; funder and bundle are positive but fragile. Labels are public-signal links, a proxy for common control, not owners. **Next:** RQ-c evasion simulation (M9, 15 Nov), freeze and clean-checkout regeneration (M10, 20 Nov), report wording. Records: experiment register E-001 to E-036, deviations X-01 to X-33, decisions D1 to D58, 93 tests.

**More:** where our data comes from now and later: `docs/DATA_SOURCES.md`; lessons from prior work: `docs/PRIOR_WORK.md`; dataset counts: `results/dataset_summary.md`.

## Repository layout

```
src/wallet_linking/
  config.py        machine-specific paths (.env)
  ingest/          MELT JSONL -> Parquet                          (P1, done)
  parse/pnl.py     per-wallet, per-token PnL and entry order      (P2, done)
  signals/edges.py funder, bundle, swap and transfer wallet-pair edges, built point-in-time (P2, done)
  seeds/           KOL seed import from saved leaderboard pages and stable KOL_nnn ids (addresses are NOT in git)
  ledger.py        team ledger helper: recent entries, who is working on what, new entry
  parse/           deny-list, co-occurrence graph                 (P2, planned)
  baselines/       B0, B1 (graph heuristic), B2 (gradient boosting), pseudo-pair matcher (done); null model (planned)
  eval/splits.py   dev / validation / locked-test windows on event time (done)
  eval/lookahead_audit.py  injects future data and checks nothing changes (done)
  eval/            pair sets, pair features, held-out configurations, metrics, exploration log (done)
  llm/             WalletLM, QLoRA, inference                     (P5, planned)
tests/             pytest suite (93 tests)
scripts/
  validate_data.py           completeness, integrity and alignment checks on the converted data
  reproduce_melt_features.py runs MELT's own feature code on our data and compares to its published features
  verify_pnl.py              independent recompute of the PnL table from raw files
  whale_case_studies.py      who entered before the biggest winners, with a permutation null
  signal_gate.py             size, agreement and known-negative checks for the four linking signals
  verify_edges.py            independent check of the saved wallet-pair edge tables
  kol_overlap.py             cross-references public KOL leaderboard lists with our data (counts and pseudonymous ids only)
  threshold_sweep.py         RQ-b stage 1 (H1); --window val / test are the single guarded confirmatory runs (done, do not rerun)
  rqa_*.py, model_*_read.py  RQ-a: baselines, features, B1 and B2 reads, robustness; rqa_locked_test_run.py is the single guarded locked-test run (E-034, done 20 Oct)
  verify_*.py                an independent recomputation for every table and result (each shown to fail on corrupted input)
notebooks/         exploration
configs/           experiment configs
results/           small result files and logs (index: results/README.md)
CLAUDE.md, AGENTS.md  read first, people and coding agents: start and end of session routine, hard rules, reuse map
docs/TEAM_BRIEF.docx / .pdf  two-page brief for the team: scope, milestones, resources, risks, next steps (start here)
docs/PLAN_v3.md    approved scope, architecture, schedule and gates (full detail)
docs/EVAL_SPEC.md and docs/PREREGISTRATION.md  evaluation design and decision rules (drafts, need agreement by both of us)
docs/ONLINE_RESOURCES.md  the websites the project uses, each with a one-line purpose
docs/plan-documents/  the original plan documents (Word): detailed plan v2 and project overview v1; shared master copies
docs/GETTING_STARTED.md  set up a second machine and check it matches
docs/WORKING_AGREEMENT.md  who owns what, hand-off interfaces, git workflow
docs/TASKS.md      task board: owners, due dates, done-when
docs/LEDGER.md and docs/ledger/entries/  who is working on what now, the state snapshot, and a handoff entry for each piece of work
docs/PHASES.md     phase map, gates, decisions log, ground rules
docs/DATA_NOTES.md data rules and traps found in MELT (read before writing a parser)
```

## Data and signal checks (verified 7 Oct 2026; the current status is in `docs/STATUS.md`)

Verified: the MELT data is converted to Parquet (30.8M pre-migration and 187.7M post-migration trades, 7.0M wallets) and
passes 19 integrity and alignment checks with 0 failures (2 warnings, both explained in `docs/DATA_NOTES.md`). MELT's own feature code reproduces its published features
for 282 of 311 sampled tokens from both the raw and the converted data (the remaining 29 differ only in top-N PnL
features, apparently a sort tie-breaking difference). Per-wallet PnL conserves SOL exactly and matches an independent
recompute.

Signal gate (`results/signal_gate.md`): four wallet-linking signals (shared funder, same bundle, multi-wallet swap, token
transfer) have 0.7M to 5.7M pairs each and agree far beyond chance; same-funder pairs are linked by the other signals
about 1,500x more often than same-exchange pairs (known unrelated) and about 4x more often than wallets that merely
bought the same token within 30 seconds. Only about 12% of wallets have any bundle/swap/transfer link, and that population looks
bot-heavy (not yet characterized), so results describe it and not wallets in general.

Not established: there is no ground truth for "same owner", so we measure how consistently public signals recover each
other. A first test of the influencer premise (nine top-gain wallets, who entered before them) found no group of
identical wallets recurring beyond chance, with low power; the linked-wallet version of that test is next.

Exploratory KOL-anchored test (`results/kol_anchored_test.md`, development and validation windows; the locked test was not run): wallets linked to KOL
anchors do not enter before them more often than matched controls, and KOL anchors look no different from placebo anchors.

KOL seeds (`results/kol_overlap.md`): 175 distinct wallets from four public leaderboard lists (today's page and three archived pages
from Feb-Mar 2025); 142 are in our data and 80 meet the per-wallet activity rule (gate G-KOL needs 30). 114 of the 115 wallets on the
20 Feb 2025 board are in our data. The addresses are kept out of git (see `docs/KOL_SEEDS.md`); results show only pseudonymous ids.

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
