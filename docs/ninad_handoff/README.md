# Hand-off folder for Ninad (2 Nov 2026; tasks W1-09 and W2-30)

**SENSITIVE. This folder exists in the private repository only because Walker overrode the project's hard rule on 2 Nov 2026 (decision D65, deviation X-41).** It holds the KOL seed lists (wallet addresses, `kol_id` registry) and wallet-level data of the locked-test window.
Do not copy it out of this repository, do not paste or email any of it, do not make the repository public, do not add collaborators or forks, and never print an address from it into a document, a result file or a message.

## What to do
1. `git pull` on `main`.
2. Copy `seed_files/*` into `<your clone>/private/` (create the folder; it is git-ignored). Then `pytest` runs the seed-leak guard on your machine instead of skipping it.
3. Copy `locked_test_artifacts/*` into `<your clone>/data/derived/` (git-ignored). They are what `python scripts/verify_rqa_locked_test_run.py --window test` and `python scripts/verify_rqa_test_prep.py` read. The locked test cannot be rerun as a new result, so they cannot be regenerated.
4. Check your copies against `MANIFEST_sha256.txt` (sha256; the E-034 hashes are also in `docs/milestones/M08_rqa_confirmatory.md`).
5. Do not edit or delete the tracked copies here; tell Walker when you have your own copies so this folder can be removed from the tip of `main` (it stays in the git history).

## What is NOT here (needed to run the verifiers end to end)
- The rest of `data/derived` (about 1.3 GB) and `data/parquet/pre_migration_tx` (about 3 GB): "Route B" in `docs/GETTING_STARTED.md`; too large for GitHub, shared by OneDrive.
- The E-036 secondary-analysis artefacts (`verify_rqa_sec_*`, about 500 MB): ask Walker.

## Context
`docs/STATUS.md` (one page), `docs/milestones/M08_rqa_confirmatory.md`, `docs/TASKS.md` rows W1-09 and W2-30, `docs/DEVIATIONS.md` X-41.
