# RQ-a protocol decisions accepted (D53, X-31)

- **When:** 2026-10-10 12:50
- **Who:** Walker + agent
- **Task:** W2-37
- **Commits:** local commit of this entry, pushed on Walker's instruction

## What changed
- Walker accepted all six recommendations of `docs/RQA_LOCKED_TEST_PROTOCOL.md` (D53). The protocol records them; deviation X-31 (bootstrap unit differs from `EVAL_SPEC.md` section 7); STATUS (open decisions closed), TASKS, PHASES, CLAUDE.md (next decision D54).

## How it was verified
- `pytest`: 87 passed (a first run failed because the X-31 row landed outside the table; fixed and rerun).

## Not verified
- The protocol is not frozen or tagged; the preparation (labels and counts only) is not done yet; Ninad has not read it.

## State left behind
- Next: test-window preparation (template filter for the test window, guarded pair-set build, counts, small-cell rule, checksums), then tag `rqa-locked-test-protocol`.

## Handoff: next steps for whoever picks this up
- Do the preparation steps of section 4 and 9 of the protocol; no model or baseline scores before the run.

## Do not redo
- Do not run anything that scores test pairs; do not change a decision without a dated deviation.

## Open questions
- Whether the test window has enough pairs for each cell (decided by the small-cell rule from the counts).
