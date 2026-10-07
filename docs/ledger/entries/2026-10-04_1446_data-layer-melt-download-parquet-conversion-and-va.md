# Data layer: MELT download, Parquet conversion and validation

- **When:** 2026-10-04 14:46
- **Who:** Walker + Claude Code
- **Task:** P1
- **Commits:** 66987a9 (also 340d043)

## What changed
- Downloaded MELT: launch-phase trades (4.0 GB zip, 13.15 GB unzipped, 45,609 tokens), first hour after migration (27.6 GB zip, 82.5 GB unzipped, 45,792 tokens), bundle files, and `feature.pkl` (loaded only through the allow-listed unpickler). Layout on Walker's machine: OneDrive `Initial/MELT/{data,downloads,repo}`.
- Converted to Parquet: 30,833,764 and 187,697,213 rows (3.0 GB and 20 GB), in about 1 and 2 minutes.
- `scripts/validate_data.py`, `scripts/reproduce_melt_features.py`, `docs/DATA_NOTES.md`, `results/data_validation.txt`.
- Traps found and documented in DATA_NOTES: one token has every row duplicated; `signature` is not unique across tokens; nulls on non-swap rows are structural; dust trades carry quantized prices; transfers distort per-wallet PnL; the MELT `creator` field is one constant value; post-migration files are unsorted; our trade total is 261 rows above the published count (immaterial, unexplained).

## How it was verified
- Per-token row counts vs raw files: 0 mismatches. 6,000 sampled raw records match field by field. Zip manifests: every extracted file present with the right size.
- 19 checks pass, 2 warnings (the duplicated token), 0 failures. MELT's own feature code reproduces 282 of 311 sampled tokens from both raw and Parquet; the 29 differences are only top-N PnL features (sort tie-breaking in the authors' code; not proven).

## State left behind
- Parquet in `data/parquet/` (not in git). Rebuild commands and expected numbers: `docs/GETTING_STARTED.md`.

## Handoff: next steps for whoever picks this up
- Nothing pending on the data layer.

## Do not redo
- Conversions, validation, the 261-row gap (investigated, immaterial). Never unpickle MELT files with plain `pickle.load`.

## Open questions
- none
