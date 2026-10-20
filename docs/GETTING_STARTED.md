# Getting started (for a second machine, e.g. Ninad's Mac)

Goal: from a fresh clone to the same verified state Walker has, using the expected numbers below as the check.
Read first, in this order: `CLAUDE.md` (rules and routine), `docs/STATUS.md` (where we are and what is next; `results/README.md` indexes the results), `docs/TEAM_BRIEF.pdf` (2 pages), `docs/LEDGER.md` (current state), `docs/PLAN_v3.md`, `docs/EVAL_SPEC.md`,
`docs/PREREGISTRATION.md`, `docs/DATA_NOTES.md`, `docs/WORKING_AGREEMENT.md`, then the task board `docs/TASKS.md`.
The original plan documents (overview v1 and detailed plan v2, Word files) are in `docs/plan-documents/`. The repo copies are
now the master; read that folder's README before editing a Word file.

## 1. Code (about 5 minutes, no data needed)

```bash
git clone https://github.com/007Byte/solana-wallet-linkability.git
cd solana-wallet-linkability
python3 -m venv .venv                      # Python 3.11 or newer
source .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
pytest                                     # expect: 93 passed (20 Oct 2026; the number grows with the project)
cp .env.example .env                       # then edit the paths (section 2)
```

`pytest` needs no data. Code is syntax-checked for Python 3.11 but has so far only been run on 3.14 (Windows); tell Walker
if anything fails on your Python.

## 2. Data (not in git: it is public MELT data, 96 GB raw, 23 GB converted)

Data never goes in git. Pick one route.

**Route B, fastest (about 5 GB on disk): copy Walker's converted files.** Copy these into the repo's `data/` folder:
`data/derived/` (1.3 GB: PnL table, edge tables, wallet ids) and `data/parquet/pre_migration_tx/` (3.0 GB). Optional:
`data/parquet/post_migration_tx_1hour/` (20 GB, only needed for the signal gate and the post-migration checks). Then skip to
section 4.

**Route A, rebuild from the public download.** Layout (keep this folder outside the git repo; names matter):

```
<MELT>/                         e.g. ~/MELT
  repo/                         git clone https://github.com/git-disl/MELT.git repo   (labels, metadata, sol_hourly.txt)
  downloads/                    feature.pkl (needed only for validate_data and reproduce_melt_features)
  data/
    tx/pre_migration_tx/        *.jsonl   from pre_migration_tx.zip  (4 GB zip, 13 GB unzipped)
    tx/post_migration_tx_1hour/ *.jsonl   from post_migration_tx.zip (27.6 GB zip, 82.5 GB unzipped; optional)
    bundle/                     bundle2sig_filtered.pkl, exchange_account.txt, first_sig_signer.jsonl (from bundle.zip)
```

Download links are in the MELT README (https://github.com/git-disl/MELT). On 4 Oct the public Google Drive link for the large
post-migration zip hit its download quota; use Drive's "Make a copy" into your own Drive, or get it from Walker.
In `.env` set `MELT_RAW_DIR=<MELT>/data` and leave `PARQUET_DIR=data/parquet`.

**Never unpickle a MELT `.pkl` with plain `pickle.load`.** Use the allow-listed loader in `scripts/validate_data.py`
(`load_pickle`); the repo's scripts already do.

## 3. Build the tables (Route A only), with expected results

| Step | Command | Time | Expect |
|---|---|---|---|
| Convert launch phase | `python -m wallet_linking.ingest.to_parquet --stage pre` | about 1 min | `45609 files -> 30,833,764 rows` |
| Convert first hour after migration (optional) | `python -m wallet_linking.ingest.to_parquet --stage post` | about 2 min | `45792 files -> 187,697,213 rows` |
| PnL table | `python -m wallet_linking.parse.pnl` | about 2 min | `11,116,218 wallet x token rows` |
| Edge tables (and the signal gate) | `python scripts/signal_gate.py` | about 3 min (needs the post-migration Parquet) | pairs: funder 5,663,461, bundle 805,332, swap 741,479, transfer 1,498,846; verdict PASS (sampled rates vary slightly) |

## 4. Verify your copy matches (all read-only)

**Route B (no raw files):** the commands below need the raw MELT files, so run this quick check instead. Save it as a file
and run it from the repo root:

```python
import duckdb
c = duckdb.connect()
print(c.execute("select count(*) from read_parquet('data/parquet/pre_migration_tx/*.parquet')").fetchone())      # (30833764,)
print(c.execute("select count(*) from read_parquet('data/derived/wallet_token_pnl_pre.parquet')").fetchone())    # (11116218,)
for nm in ("funder", "bundle", "swap", "transfer"):
    print(nm, c.execute(f"select count(*) from read_parquet('data/derived/edges_{nm}.parquet')").fetchone())    # 5663461, 805332, 741479, 1498846
```

**Route A (with raw files):**

| Command | Time | Expect |
|---|---|---|
| `python scripts/verify_pnl.py` | a few min | SOL conservation PASS on 45,589 tokens; independent recompute: 0 mismatches |
| `python scripts/verify_edges.py --skip-bundle-reverse` | about 3 min | `ALL PASS (bundle reverse skipped)` |
| `python scripts/validate_data.py` | 15-25 min | `SUMMARY {'PASS': 19, 'WARN': 2, 'FAIL': 0, ...}`; the 2 warnings are the one duplicated token (see DATA_NOTES) |
| `python scripts/reproduce_melt_features.py --n 300` | about 5 min | 282 of 311 tokens identical (the rest differ only in top-N PnL features) |

If a number differs, stop and tell Walker before building on it; do not adjust the expectation.

## 5. Where things are

- `src/wallet_linking/`: library (see README layout). `scripts/`: runnable checks and analyses. `tests/`: pytest.
- `data/` (git-ignored): `parquet/` converted trades, `derived/` PnL and edge tables, `tmp/` scratch.
- `private/` (git-ignored): KOL seed lists (addresses only) and the id registry `kol_registry.csv`. Not in git on purpose; Walker shares them
  directly (see `docs/KOL_SEEDS.md`). Never commit them.
- `results/`: small result files written only by scripts. Do not edit by hand.

## 5b. Rebuild the behaviour-only results (needs the Section 3 tables; run in this order)

These produce the files in `results/` for the behaviour-only linkability work. Each script writes its own result file and refuses the locked
test window. Run from the repo root with the venv active. Times are from Walker's Windows laptop (8 GB DuckDB limit, 4 threads).

| Step | Command | Time | Writes | Check |
|---|---|---|---|---|
| 1 | `python scripts/build_denylist.py` | about 6 min | `data/derived/denylist_dev.parquet`, `denylist_val.parquet`, `results/denylist_summary.md` | `python scripts/verify_denylist.py` prints PASS (7 swap and 477 transfer hubs in validation) |
| 2 | `python scripts/build_template_filter.py` | about 10 min | `data/derived/templates_dev.parquet`, `templates_val.parquet`, `results/template_filter_v2_summary.md` | flags exactly 10% of wallets (1,481 of 14,806 in validation). `--rule v1` reproduces the failed v1 (95% flagged) |
| 3 | `python scripts/pseudopair_linkability.py` | about 5 min | `results/pseudopair_linkability.md` | `python scripts/verify_pseudopair_inputs.py` prints PASS |
| 4 | `python scripts/pseudopair_transfer.py` (add `--denylist`, then `--denylist --templates`) | about 8 min each | `results/pseudopair_transfer*.md` | `python scripts/verify_pseudopair_transfer.py` prints PASS (748 swap, 2,596 transfer pairs, plain run) |
| 5 | `python scripts/feature_ablation.py` | about 10 min | `results/feature_ablation.md` | full-model row equals the `--denylist --templates` transfer numbers |
| 6 | `python scripts/dataset_summary.py` | a few min | `results/dataset_summary.md` | token, wallet, window and KOL counts (KOL section needs `private/`) |
| 7 | `python scripts/early_entry_profile.py` | about 10 min | `results/early_entry_profile.md` | needs `private/` seeds; descriptive counts only, before any null model |

Steps 1 and 2 must run before the flags in step 4 and 5. Outputs are deterministic (fixed seeds, hash-ordered samples): a second run must give
identical tables. `private/` (KOL seeds) is NOT needed for steps 1 to 5; step 7 and the KOL section of step 6 need it.

## 6. Mac notes

LLM work later uses MLX (Apple silicon only). Keep the Mac copy small (Route B, about 5 GB). Heavy DuckDB jobs run fine on
the Windows laptop; the Mac is for the LLM steps.
