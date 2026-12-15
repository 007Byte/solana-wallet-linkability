# Paper drafts

**Final: ACM version (15 Dec 2026) in `final_acm/`: `paper_final.pdf`, LaTeX source `main.tex` and `references.bib`, and `figures/` built by `python make_figures_acm.py ../figures figures`.** It supersedes Version 4, kept unchanged in `draft_v4/` (`paper_draft_v4.pdf`, `paper_draft_v4.docx`). Version 3 (1 Dec) is kept unchanged in `draft_v3/`, Version 2 (17 Nov) is kept unchanged in `draft_v2/` and draft v1 (14 Nov) in `draft_v1/`; the files below in this folder are draft v0.

## Paper draft v0 (revision 193, 12 Nov 2026)

"Do Separate Wallets Mean Separate Identities? Evidence from Solana", Walker Yturbides and Ninad Rao, CS 6983 Fall 2026. Draft v0, not final.

The live copy is a Claude Doc (https://claude.ai/artifact/UMYxRqUcWazfNWHCyoh2aY); the files here are snapshots of revision 193 so that the paper exists in the repository.

| File | What it is |
|---|---|
| `paper_draft_rev193.pdf` | The whole paper with the charts and tables (read-only) |
| `paper_draft_rev193.docx` | The same, editable in Word |
| `paper_draft_rev193.md` | The same as markdown (charts are not in this copy; their data is in `figures/`) |
| `figures/` | `gen.py` builds the chart code (`charts.json`, `f7.tsx`, `f8.tsx`) from the data files `h1_grid.json`, `h1_null.json`, `ablation.json`, `secondary.json`, each parsed from the results files named in the figure captions (Figures 2 to 5, 7 and 8) |
| `make_evidence_table.py` | Builds `docs/PAPER_EVIDENCE_TABLE.md` and `docs/paper_evidence_table.csv` |
| `audit/AUDIT_REPORT_2026-11-12.md` | The independent audit of revision 183 (no wrong numbers; its findings are fixed in revision 193) |
| `audit/AUDIT_PROMPT_new_session.md` | The prompt for a fresh audit session |

Authority: the results files, the experiment register and the deviation log govern; if the paper and a results file disagree, the results file is right and the paper is corrected. Open items in the draft are marked `[TODO]` and `[CHECK]` (the 20-token gap in the PnL layer, the seed-address git history, W2-10, W2-17, the prompt archive, CRediT, the H4 protocol status, and the dual-use framing of the same-wallet result). Figures 1 and 6 are placeholders by design (task W2-56).
