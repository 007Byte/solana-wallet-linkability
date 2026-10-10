# Umbrella technical document

`Solana_Wallet_Linkability_Technical_Document.docx` is the single technical document of the project
"Do Separate Wallets Mean Separate Identities? Evidence from Solana". It reflects the repository at
commit `117acf5` (10 Oct 2026). A PDF rendering (LibreOffice) sits beside it.

Every number in the document comes from `numbers.json`, which is extracted from repository files
(`results/`, `docs/`, the run logs, git metadata). Nothing is typed by hand. The checks that were run
and their outcomes are in `VERIFICATION_REPORT.md`.

## Regenerate (from the repository root)

```
python docs/technical_document/extract_numbers.py        # repository files -> numbers.json
python docs/technical_document/figures/make_figures.py   # numbers.json -> figures/ (PNG, SVG, manifest.json)
python docs/technical_document/build.py                  # -> .docx, .pdf, build_info.json
python docs/technical_document/audit.py                  # quality gates -> VERIFICATION_REPORT.md
```

Needs: Python 3.11+, `python-docx`, `matplotlib`, Graphviz (`dot`), pandoc, LibreOffice (`soffice`), `pdftoppm`.
None of these scripts reads `data/` or `private/`, and none runs a producing script or touches any window.
`extract_numbers.py` stops if a result anchor (for example the validation primary cell) does not match.

## Files

| File | What it is |
|---|---|
| `extract_numbers.py`, `numbers.json` | extraction script and the extracted numbers with source file and status |
| `figures/` | figure script, Graphviz sources (`src/`), PNG and SVG outputs, `manifest.json` (caption, sources, alt text) |
| `tdlib.py`, `build.py` | Word helpers and the document content |
| `audit.py`, `VERIFICATION_REPORT.md` | quality gates and their report |
| `build_info.json` | page, figure and table counts and the source list per figure and table |

After opening the .docx in Word, press Ctrl+A then F9 once to refresh the table of contents and page numbers.
