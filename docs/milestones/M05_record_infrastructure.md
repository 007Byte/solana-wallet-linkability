# M5: Scientific-record infrastructure and reproducibility capture

- **Status (20 Oct 2026):** **In progress** (D43)
- **Serves:** all. **Due:** 12 Oct.

> A milestone file holds everything about its milestone: purpose, work, results, findings, limits, open items. While the milestone is open, update THIS file (plus the experiment register and, if needed, the deviation log); at close-out follow the checklist in `docs/milestones/README.md`. Created 20 Oct 2026 (D60) from the long STATUS and ROADMAP text, which are kept verbatim in `docs/archive/`.

## Purpose, exit criteria and status (from the roadmap)

- **Proves nothing scientific; it makes everything else defensible.** **Exit:** `docs/RECORD_KEEPING_STANDARD.md`, `RESEARCH_PLAN.md`, `METHODS_AND_STATISTICS.md`, `ROADMAP.md`, `EXPERIMENT_REGISTER.md` (E-001 to E-032; the first 26 backfilled, later ones recorded when run), `DEVIATIONS.md`, `PAPER_OUTLINE.md`, `HOURS_LOG.md`, `CONTRIBUTIONS.md`, `scripts/capture_provenance.py` + `results/provenance.md` + `requirements.lock.txt`; tests keep the register and the results index complete.
- **Owner:** Walker + agent; **Ninad to read** the register and the standard.

## Results register rows

No result rows: this milestone has no hypothesis test.

## Work done, in order, with decisions (from the status log of 20 Oct)

15. **Documentation audit (10 Oct, Walker's instruction; D49, X-29):** every document was checked against the register and results; stale statements were corrected (listed in the ledger entry of 10 Oct); `tests/test_docs_in_sync.py` now fails when the status, decision, deviation and experiment numbers disagree; `CLAUDE.md` now requires the documentation update after every task, not only at the end of a session.

17. **Two-session arrangement (D51, 10 Oct):** a second Claude Code session runs five exploratory H1/RQ-a follow-up tests (F-01 to F-05, provisional IDs) on branch `explore/h1-followups` with its own register (`docs/followups/`) and results folder (`followup_results/`); this session keeps the shared records and the RQ-a path (M8). Nothing from the branch is in the register yet; numbers are assigned when Walker integrates a finished test. No result yet.

## Open items

See `docs/STATUS.md` (open decisions) and `docs/TASKS.md`.
