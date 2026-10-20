# RQ-a locked-test protocol frozen and tagged, follow-up branch left untouched (D56)

- **When:** 2026-10-20_1200
- **Who:** Walker Yturbides + Claude
- **Task:** W2-37
- **Commits:** the commit recording this entry, tagged `rqa-locked-test-protocol`; it follows d08e0eb (run script, verifier, rehearsal)

## What changed
- After the computer crash: checked that nothing was lost (main working tree clean, git fsck clean, 91 tests pass, the git-ignored rehearsal and preparation files present, no locked-test result file, no tag yet, no process running).
- Walker reported that Ninad approved the protocol and told me to commit the final protocol and tag it. `docs/RQA_LOCKED_TEST_PROTOCOL.md`: status line now says FROZEN on 20 Oct (D56); step 5 of section 9 is marked done on Walker's word. D56 in `docs/PHASES.md`; STATUS, TASKS, ROADMAP and CLAUDE.md (next decision D57) updated.
- Walker decided that the follow-up branch `explore/h1-followups` (second worktree `solana-followups`, 12 local commits not on GitHub) is not to be touched, merged or pushed for now, because its results need a double check. The second Claude session lost its memory and data, so the D51 arrangement is suspended and F-01 to F-03 stay provisional.

## How it was verified
- `pytest`: see the result recorded in the commit message and below. `git tag -l 'rqa*'` shows the tag on the commit that carries the frozen protocol.
- Ninad's approval is NOT independently documented (X-21 stays open: his own read of the model code is still not on record).

## State left behind
- Protocol frozen and tagged locally. The locked test has NOT been run; `results/rqa_locked_test_run.md` does not exist. The run script refuses unless HEAD is the tagged commit, the tree is clean and Walker's go string is given.
- Nothing was pushed in this step unless Walker says so. The follow-up worktree was only read (git status and log), not changed.

## Handoff: next steps for whoever picks this up
- Walker's explicit go, then `python scripts/rqa_locked_test_run.py --go RUN-RQA-LOCKED-TEST-ONCE` at the tagged commit with a clean tree; then `python scripts/verify_rqa_locked_test_run.py --window test` (about an hour); complete E-034 and the status documents; then the secondary analyses (protocol section 6).
- The follow-up results (F-01 to F-03) need re-verification on main before they get E-, X- and D- numbers.

## Do not redo
- Do not edit the protocol, inputs, grid choices or rules after the tag: any change is a dated deviation. Do not touch `solana-followups` or the branch `explore/h1-followups`.

## Open questions
- Whether Ninad will document his read of the model code (X-21).
- Whether and when to push the tag and the commits (Walker's word).
