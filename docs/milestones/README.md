# Milestone files (D60)

One file per milestone. It is the **single place** where the narrative of that milestone lives: purpose and exit criteria, work and decisions, results (with register IDs), findings and what they mean, limits, open items. The files are built from the long status and roadmap text of 20 Oct (kept verbatim in `docs/archive/`) and are written to feed the paper directly (M7 and M8 give the RQ-a sections, M1 to M3 the H1 sections).

## While a milestone is open
Update only: (1) its milestone file, (2) `docs/EXPERIMENT_REGISTER.md` (open the record before a test, complete it the same day: method, result with numbers and intervals, meaning, what it does not show, verification, files), (3) `docs/DEVIATIONS.md` if anything departed from the plan or an error was found, (4) `docs/PHASES.md` for a decision. Do **not** copy numbers into other documents; cite the register ID. One ledger entry per session.

## Close-out checklist (when the exit criteria are met; four files)
1. The milestone file: findings and meaning written, status set.
2. `docs/ROADMAP.md`: the status cell of the milestone.
3. `docs/STATUS.md`: the headline-results row (if it changes a result), next steps and open decisions.
4. `docs/PAPER_OUTLINE.md`: claim rows with their caveats (and `docs/RQA_WORDING.md` or `docs/H1_WORDING.md` if a result sentence is added).
Then `pytest`. The narrative documents that quote a number (RESEARCH_PLAN exposure table, METHODS) are touched only if the milestone changed a window's exposure or a method; the test `tests/test_docs_in_sync.py` checks the mechanical parts.

## Template for a new milestone file
```
# Mn: title
- Status (date): ...   - Serves: ...   Due: ...
## Purpose, exit criteria and status
## Findings and what they mean        (written at close-out)
## Results register rows               (what, window, class, number, verified by; or just the E-numbers)
## Work done, in order, with decisions (D, E, X numbers)
## Open items
```
