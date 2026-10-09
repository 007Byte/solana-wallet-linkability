# Team documentation: STATUS.md, results index, start and end of session rules

- **When:** 2026-10-09 17:15
- **Who:** Walker + agent
- **Task:** DOCS
- **Commits:** this session; `52c6f1d` (locked-test protocol draft) is NOT pushed; this work is on top of it, also not pushed

## What changed
- Walker asked that everything is documented so that team members who were not here can pick up: what was done, where we are, what is next.
- `docs/STATUS.md` (new): the project in five lines; what was done in order (D17 to D36); a results register with status (confirmatory, exploratory, audit, preparation) and the verifying script; how to word the H1 result; the rules that govern the confirmatory work (windows, frozen tags, guards, logs, verification); what is next in order; open decisions and caveats; glossary; how to check the state; where things live.
- `results/README.md` (new): an index of every result file (script, window, status, what it holds, verified by) plus a reading order. `tests/test_results_index.py` fails if a file is added to `results/` without being indexed.
- `CLAUDE.md`: new step 0 at the start (read STATUS.md and the results index) and at the end (update STATUS.md and the index) of every session. `docs/PHASES.md` phase table (P2, P3, P4) refreshed; pointers added to `docs/LEDGER.md` and `docs/GETTING_STARTED.md`.

## How it was verified
- `pytest` 66 passed (the new index test included). The numbers in STATUS.md and the index were taken from the committed result files and ledger entries of this session; the list of results files in the index equals the directory listing (the test enforces it).
- NOT verified: the STATUS.md register summarises numbers by hand from the results files; nothing recomputes it automatically (the index test checks only that files are listed). A reader who finds a mismatch between STATUS.md and a results file should trust the results file and fix STATUS.md.

## State left behind
- Walker's open decisions are listed in STATUS.md section 6 (locked-test protocol section 5, G-KOL go, whether to run the locked test as planned, wording of the unexplained deficit).

## Handoff
- Whoever ends the next session updates `docs/STATUS.md` and `results/README.md` (rule in `CLAUDE.md`).
- Walker: approve or change `docs/LOCKED_TEST_RUN_PROTOCOL.md` sections 3, 4, 5; say push and tag; say go.
- Consider sending the team a one-line pointer: "read docs/STATUS.md first".

## Do not redo
- Do not duplicate the register elsewhere; update STATUS.md and the index instead.
