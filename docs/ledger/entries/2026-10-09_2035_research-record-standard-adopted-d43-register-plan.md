# Research record standard adopted (D43): register, plan, methods, roadmap, deviations, paper outline, provenance

- **When:** 2026-10-09 20:35
- **Who:** Walker + agent
- **Task:** DOCS (milestone M5)
- **Commits:** `c88e6e7` (baselines) is NOT pushed; the commits of this entry are on top of it, also not pushed

## Why
Walker asked that the project be run like a scientific study that could be published: clear hypotheses and the reason for every test, a roadmap with defined milestones and what each proves, clarity about the algorithms, formulas and statistics, and universal record-keeping standards, so that eight weeks from now nothing is lost, unstructured or undocumented.

## What changed
- **`docs/RECORD_KEEPING_STANDARD.md`**: the standards adopted (pre-registration, TOP, FAIR, ACM artifact practice, lab-notebook rules, CRediT, Menlo ethics, software and environment capture), the experiment lifecycle (propose, pre-register, implement and test, run, verify, record, review) with a definition of done, the table of records and where each lives, ten rules, and an honest audit of the project against it.
- **`docs/RESEARCH_PLAN.md`**: motivation and adversary model; the hypothesis register H1 to H4 with H0, test statistic, decision rule, evidence class and status; design overview; what each family of tests is for and what each outcome would mean; threats to validity with the **exposure table of every window**; multiplicity; ethics and release; availability; what would make it publishable.
- **`docs/METHODS_AND_STATISTICS.md`**: every formula (anchors, recurrers, crowd, matching bins, the placebo-fitted adjusted statistic, bootstrap, null contrast, MDE, equivalence, classification, stage 2b, pair labels and negatives, AUC, AUPRC, recall at FPR, cluster and paired bootstrap, B0, A0, S0, AS0), why each is used, assumptions and limits, the verification procedures.
- **`docs/ROADMAP.md`**: milestones M0 to M11 and MX with what each proves, serves, entry and exit criteria, evidence, owner, risks, dates and status; critical path.
- **`docs/EXPERIMENT_REGISTER.md`**: 26 backfilled records (E-001 to E-026) with question, reason, method, result, meaning, verification, files, commits, related decisions, plus a template; **`docs/DEVIATIONS.md`**: 22 backfilled entries (errors, protocol changes, limitations, process lapses) with whether each was made after seeing results.
- **`docs/PAPER_OUTLINE.md`**: structure, a claim-to-evidence map (C1 to C12), planned figures and tables, a reporting checklist. **`docs/HOURS_LOG.md`, `docs/CONTRIBUTIONS.md`** (CRediT roles and the AI-assistance disclosure), **`scripts/capture_provenance.py`** + `results/provenance.md` + `requirements.lock.txt` (scipy added to `requirements.txt`).
- `tests/test_record_keeping.py`: the register index and records stay consistent, every results file is in the register, deviations are numbered and complete, the record documents exist. `CLAUDE.md` start and end of session rules now require opening and completing an experiment record.

## An integrity problem found by this review (disclosed, not hidden)
- **The validation window was not untouched.** The 7 Oct exploratory KOL-anchored test (dev and validation), the proxy models scored on validation, the deny-list effect and the anchor counts inspected it before the H1 design was frozen; `PREREGISTRATION.md` "Already seen" said so and said confirmatory claims rest on the locked test only. My documents of 9 Oct (D28 text, `STATUS.md` caveats, protocol and ledger wording) said the validation window was untouched and made it the headline window. Corrected (DEVIATIONS X-01, X-02, X-03; correction notes in `PREREGISTRATION.md`, `STATUS.md`, `H1_WORDING.md`; exposure table in `RESEARCH_PLAN.md`). The frozen protocols under the tags were not edited. Consequence: the H1 conclusion must be stated as agreement of three windows with their exposure history; the locked test is the only never-inspected window and is underpowered (49 anchors, MDE 1.325).

## How it was verified
- `pytest` 73 passed (4 new tests). The experiment numbers and files in the register were checked against the results files and `git log` (first-add commits); the statistics were checked against the scripts' docstrings. NOT verified: the register is hand-written from the results files and ledger entries (a test checks structure and file coverage, not the numbers); the early records E-001 to E-011 rely on the old ledger entries and results files; the claim that the earlier exploratory tests predate the log is from the ledger dates.

## Handoff
- Walker: read `RECORD_KEEPING_STANDARD.md` section 6 (audit) and `DEVIATIONS.md` X-01 to X-03; decide how to present the H1 headline given the exposure (my recommendation: "three windows agree; validation pre-registered but previously inspected; the locked test never inspected but underpowered"); fill the hours log; decide how AI prompts are archived for the course; confirm open decision 4.
- Ninad: read the register (E-001 to E-026), the standard and the research plan, record `reviewed by`.
- Open: resolve W2-17 (human subjects), W2-10 (terms of use); schedule the clean-checkout regeneration test (M10).

## Do not redo
- Do not rewrite register entries silently: add a dated correction and a deviation entry. Do not edit text under a git tag.
