# Paper Version 3 and Version 4; paper handed to Ninad

- **When:** 2026-12-11 09:56
- **Who:** Walker + agent
- **Task:** M11
- **Commits:** the "Version-4" commit (this entry is part of it)

## What changed
- **Version 3** (`docs/paper_draft/draft_v3/`, built 1 Dec, committed now): Version 2 with Ninad's review N1 to N7 applied. Section 6.9 (H4 logged run, E-047); limitation on the partial second-machine regeneration (E-048); sign-off given (X-21) and line-ending defect fixed (X-55); run versions and clean-install versions in Appendix A; Section 6.8 narrowed to already-selected candidate pairs, with the untimed download; the sampled 3.75% co-trader rate; E-001 on both machines; release plan as a fact; CRediT for Ninad; evidence index at 48 entries; deviation summary at 57.
- **Version 4** (`docs/paper_draft/draft_v4/`, 16 pages): deviation log at 58 entries (Ninad's X-58, pulled from `a872ab6`; the agent's uncommitted duplicate row was dropped); the X-54 direction stated as in the deviation log (should understate B2: H2 gain conservative, H4 tilted toward the language model), not in Ninad's suggested wording, which has both directions reversed; X-58 in the regeneration limitation; Ninad's software credit extended to X-55 and X-58. His requested credit for the data layer and linking signals was not added (git shows that code authored by 007Byte; his reproduction stays under validation).
- Six highlighted `[CHECK (Ninad): ...]` markers in the Version 4 text, and `draft_v4/HANDOFF_FOR_NINAD.md` listing every open item, the build steps (the PDF step needs Word on Windows; on macOS export from Word for Mac) and the pre-submission checks.
- `docs/paper_draft/README.md` points at Version 4; `docs/STATUS.md` dated 11 Dec, with the hand-off as the first next step and the X-21 sign-off removed from the open board items (done).

## How it was verified
- `pytest`: 96 passed (with the project `.venv`; the system Python lacks the package).
- Deviation types recounted from `docs/DEVIATIONS.md`: P 24, E 9, L 13, R 1, S 11 (58), matching Appendix D.
- The built `.docx` has no British spelling, no address-like string, and exactly six highlighted markers.

## State left behind
- Committed as "Version-4" on Walker's instruction (11 Dec). Not pushed.
- Not in the commit: `docs/README.md` (one-line index change for `docs/presentation/`) and the untracked `docs/presentation/` folder, both from another session; left for Walker.

## Handoff: next steps for whoever picks this up
- Ninad finalizes the paper from Version 4 (Walker, 11 Dec); due 15 Dec. Start with `docs/paper_draft/draft_v4/HANDOFF_FOR_NINAD.md`.
- Ninad's `paper_evidence_table_ninad.csv` and `N4_review_draft_v2.md` never reached Walker's machine; apply them.
- Run the four blocked M10 verifiers with the OneDrive folder `2026-12-01_for_Ninad_M10_intermediates`, then update E-048 and the limitation.

## Do not redo
- Do not apply the X-54 wording from Ninad's N1 message without resolving the direction (see above).

## Open questions
- Walker's own CRediT roles; acknowledgment or supervision for the course instructor.
- The H4 recall-at-90%-precision figures (33.6% and 43.4%) do not match the difference in `results/h4_llm_run.json` (-0.0898); not cited in the paper.

## Addendum (later on 11 Dec): repository made public
- Walker decided to make the private repository public with its history (D69, X-59), after the exposure (seed files in `258d24f`, personal commit e-mails, saved terms-of-use pages) was set out and a clean snapshot without history was prepared and declined. Done with `gh repo edit --visibility public`; GitHub reports PUBLIC.
- `CLAUDE.md` rule and `docs/STATUS.md` updated; `HANDOFF_FOR_NINAD.md` lists the two paper changes that follow (release sentence, 59 deviations).
- The local snapshot folder `Documents/solana-wallet-linkability-public-snapshot` and its review sheet are unused and outside the repository.
