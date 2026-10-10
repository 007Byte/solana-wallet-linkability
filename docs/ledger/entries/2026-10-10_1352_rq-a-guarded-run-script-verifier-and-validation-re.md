# RQ-a guarded run script, verifier and validation rehearsal (E-034, E-035, D55, X-32)

- **When:** 2026-10-10 15:10
- **Who:** Walker + agent
- **Task:** W2-37
- **Commits:** local commit of this entry; not pushed

## What changed
- New `scripts/rqa_locked_test_run.py` (the single guarded locked-test run: go string `RUN-RQA-LOCKED-TEST-ONCE`; refuses a dirty tree, a HEAD that is not the commit tagged `rqa-locked-test-protocol`, a second logged run, an existing result file, changed development training inputs (content digests frozen in the script); `--window val --go REHEARSE-RQA-ON-VALIDATION` is the rehearsal, never logged), `scripts/verify_rqa_locked_test_run.py` (+ `--selftest`), `tests/test_rqa_locked_test_guard.py`, `explog.RQA_TEST_RUN_LOG_PATH`.
- Register E-034 (the run, proposed) and E-035 (rehearsal, done); deviation X-32 (four protocol text corrections before any test score existed); D55; protocol steps 4 marked done; STATUS, ROADMAP, TASKS, CLAUDE.md (next D56).

## Results
- Rehearsal on validation: pair table equal to E-028's (0 differing values); model scores equal to 1e-6 (1,105,122 cell-pairs); metrics equal to the logged decimals; intervals within 0.015 (row-order effect on the negative resampling, not an error); nine family cells all `supported` at 200 repetitions (code check on a tuned-on window, not evidence). Replay byte-identical.

## How it was verified
- `verify_rqa_locked_test_run.py --window val --quick`: 10 checks PASS; `--selftest`: 4 corruptions detected. A first verifier run failed 2 bootstrap checks (the verifier's component order differed from scipy's); fixed in the verifier and rerun. `pytest` run after the guard tests were added: 91 passed.

## Not verified
- The run on the locked test itself (not run; nothing scored there). The full (non-quick) verifier on the test output will take about an hour. Ninad has not read the protocol or the model code. The feature definitions and edges rest on their own verifiers.

## State left behind
- Protocol not tagged. The run script cannot run on the test window until the protocol is committed, pushed, tagged and the tree is clean at the tag. Second session continues F-01 on its own branch (3 commits so far; we did not touch its files).

## Handoff: next steps for whoever picks this up
- Ninad reads `docs/RQA_LOCKED_TEST_PROTOCOL.md` and the model code (or the missing reader is recorded). Then commit and push, tag `rqa-locked-test-protocol`, Walker's explicit go, run `python scripts/rqa_locked_test_run.py --go RUN-RQA-LOCKED-TEST-ONCE` once, run the verifier (`--window test`), record E-034 and the status documents, then the secondary analyses (protocol section 6).

## Do not redo
- Do not run the script with the test go string before the tag and Walker's go; do not change inputs, grid choices or rules after the tag.

## Open questions
- Ninad's availability for the second read; whether to record the missing second reader if not available before 5 Nov.
