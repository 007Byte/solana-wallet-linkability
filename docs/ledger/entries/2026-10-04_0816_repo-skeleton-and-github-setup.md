# Repo skeleton and GitHub setup

- **When:** 2026-10-04 08:16
- **Who:** Walker + Claude Code
- **Task:** setup
- **Commits:** a66e87f

## What changed
- Private GitHub repo with a package layout (`src/wallet_linking`), `.gitignore` (data, secrets, models), `.gitattributes` (LF line endings; docx and pdf kept binary), `requirements.txt`, `pyproject.toml`, `.env.example` for per-machine paths.
- First module: `ingest/to_parquet.py` (MELT JSONL to Parquet with DuckDB).
- On 5 Oct the repo was renamed `solana-wallet-linkability` (owner 007Byte; Ninad is a collaborator with write access).

## How it was verified
- `pytest`; a 50-token smoke conversion gave 16,828 rows, equal to the raw line count.

## State left behind
- A clean clone installs and passes tests without any data.

## Handoff: next steps for whoever picks this up
- See `docs/GETTING_STARTED.md` to set up a second machine.

## Do not redo
- The skeleton and repo settings.

## Open questions
- none
