# Record-keeping standard: how this project documents research (adopted 9 Oct 2026, decision D43)

Goal: every number in the paper can be traced to a pre-stated question, a frozen method, a run that is recorded and verified, and an honest interpretation, and a person who joins in eight weeks (or a reviewer) can reconstruct
what was done and why without asking anyone. This document says what we keep, where, when, and how we check it. It is the project's own standard, built from established practice; section 6 is the honest audit of where we stand against it.

## 1. Standards we follow (and what we take from each)
| Standard | What we adopt |
|---|---|
| **Pre-registration** (OSF / registered-report practice) | Hypotheses, parameters, statistics and decision rules are written and committed BEFORE the confirmatory run (`docs/PREREGISTRATION.md`, git tags). Exploratory work is labelled exploratory and cannot be used as confirmation. Changes after a freeze are dated deviations (`docs/DEVIATIONS.md`), never silent edits. |
| **TOP Guidelines** (Transparency and Openness Promotion) | Data, code and materials citation/availability statements; analysis-plan and pre-registration disclosure; replication of our own results (verify scripts); reporting of all tests run (the exploration log is the denominator for multiplicity). |
| **FAIR** (findable, accessible, interoperable, reusable) | Persistent identifiers for records (E-, H-, D-, M-numbers), machine-readable logs (CSV), documented formats, a data-availability and licensing statement (MELT is CC BY-NC; we release code and derived aggregate results, not wallet-level tables with addresses). |
| **ACM artifact review and badging** (Available, Functional, Reusable, Results Reproduced) | Every reported result regenerates from the repository: script, seeds, versions, input checksums (`results/provenance.md`); gate G-FREEZE (20 Nov) is the clean-checkout regeneration test. |
| **Laboratory-notebook practice** (dated, attributable, append-only, complete including failures) | `docs/ledger/entries/` is the append-only notebook (what, how verified, what was NOT verified, handoff); failed and superseded runs stay recorded with the reason. |
| **Reporting of statistical analysis** (analysis plan, effect sizes with intervals, multiplicity, power, equivalence) | `docs/METHODS_AND_STATISTICS.md` states every formula and its assumptions; results carry intervals and seeds; the dev-window test count is the correction family; minimum detectable effects are reported with every null. |
| **Menlo Report** (ethics of ICT research: respect for persons, beneficence, justice, respect for law and public interest) | Wallet-to-wallet links only, no real-world identities, pseudonymised KOL ids, no names in the repo, no lookup tool, human-subjects determination (W2-17), responsible-release statement in the paper (`docs/RESEARCH_PLAN.md` section 8). |
| **CRediT** (contributor roles) | `docs/CONTRIBUTIONS.md` records who did what (conceptualisation, methodology, software, validation, formal analysis, writing, supervision), kept as work happens. |
| **Software citation and environment capture** | Package versions, Python version, OS and hardware, git commit and tags are captured by `scripts/capture_provenance.py` into `results/provenance.md`; `requirements.lock.txt` pins the versions used. |

## 2. The experiment lifecycle (every test follows it)
1. **Propose.** State the question, which hypothesis or milestone it serves, why we are running it, what each possible outcome would mean, and whether it is confirmatory or exploratory. Reserve an experiment ID (E-nnn) in `docs/EXPERIMENT_REGISTER.md` with status `proposed`.
2. **Pre-register (confirmatory) or label exploratory.** Confirmatory: definition, parameters, statistic, decision rule and wording are committed, pushed and tagged before the run. Exploratory: the register says so, the test goes in the exploration log, and the result is a hypothesis, not evidence.
3. **Implement and test.** Code in `src/` or `scripts/` with unit tests; the run is deterministic (seeds recorded, order-independent sampling, ties documented); an independent verify script is written or extended.
4. **Run.** From a clean tree at a recorded commit; inputs checked by checksum for confirmatory runs; every test appended to the right log (exploration, validation preparation, validation run, test preparation, test run); confirmatory runs are guarded (go string, run once).
5. **Verify.** The independent verify script passes and has been shown to fail when its inputs are corrupted; what is NOT covered is written down.
6. **Record.** Same day: the experiment register entry is completed (result with numbers, interpretation, limits, verification, files, commit), the ledger entry is written, `results/README.md` and `docs/STATUS.md` are updated, deviations and decisions are logged. A test is not "done" until this is finished.
7. **Review.** The second person reads the register entry and the verify output (the rule "no number enters the paper without a second reader" is tracked in the register's `reviewed by` field).

**Definition of done for an experiment:** register entry complete (all fields), result file generated by a script, verify script passes, log rows present, ledger entry written, status documents updated, review recorded or explicitly pending.

## 3. What is recorded, where, and when it is written
| Record | File | Written | Rule |
|---|---|---|---|
| Research plan: questions, hypotheses, rationale, design, threats, ethics | `docs/RESEARCH_PLAN.md` | before experiments; amended by dated notes | The master document the paper's introduction and methods come from |
| Statistical methods: formulas, assumptions, what each test is for | `docs/METHODS_AND_STATISTICS.md` | before the first use of a method | One formula, one definition, one place |
| Roadmap and milestones: what each proves, entry and exit criteria, status | `docs/ROADMAP.md` | at planning; status updated every session | A milestone without a "what it proves" line is not a milestone |
| Experiment register: one record per test (ID, question, method, parameters, result, interpretation) | `docs/EXPERIMENT_REGISTER.md` | proposed before, completed same day | Complete before the next experiment starts |
| Pre-registration: frozen design, amendments, outcome paragraphs | `docs/PREREGISTRATION.md` + git tags | before confirmatory runs | Never edited after a tag except by dated amendment |
| Run protocols for confirmatory runs | `docs/VALIDATION_RUN_PROTOCOL.md`, `docs/LOCKED_TEST_RUN_PROTOCOL.md` | before the run | Classification and wording fixed in advance |
| Deviations: every departure from a frozen or stated plan | `docs/DEVIATIONS.md` | when it happens | Says before or after seeing results |
| Decisions: why we chose what we chose | `docs/PHASES.md` (D-numbers) | when decided | One line per decision with date and who |
| Append-only notebook (what happened, verification, handoff) | `docs/ledger/entries/` | every work session | Never rewritten; corrections are new entries |
| Results (generated files) and their index | `results/`, `results/README.md` | by scripts | Numbers only from scripts; indexed by a test |
| All-tests logs (the correction family) | `results/*_log.csv` | by the scripts | Never delete rows |
| Provenance: commit, tags, versions, data checksums, seeds | `results/provenance.md` | at each freeze and each confirmatory run | Regenerated by `scripts/capture_provenance.py` |
| Hours and contributions | `docs/HOURS_LOG.md`, `docs/CONTRIBUTIONS.md` | weekly, by each person | The tempo check and the author contributions statement depend on it |
| Claim-to-evidence map for the paper | `docs/PAPER_OUTLINE.md` | as results arrive | Every claim names its register entries |
| Where we are right now | `docs/STATUS.md` | end of every session | The first file a newcomer reads |

## 4. Rules
1. **No hidden runs.** Every test that touches data is logged (exploration log for dev; separate logs for validation and test). A result that is not in a log and in the register does not exist for the paper.
2. **Exploratory is not confirmatory.** A window that has been looked at cannot confirm. Every window's exposure history is kept in `docs/RESEARCH_PLAN.md` section 6 (exposure table) and stated in the paper.
3. **One primary test per hypothesis per confirmatory window**; everything else is labelled secondary, robustness or descriptive and carries no significance claim.
4. **Report the unfavourable.** Null, negative and underpowered results, failed filters and superseded runs are recorded with the same care as favourable ones; every null is reported with its minimum detectable effect.
5. **Numbers come only from scripts**; documents quote them with the file they came from; when a document and a results file disagree, the results file wins and the document is corrected in a dated note.
6. **Corrections are visible.** A mistake found later (an error in a statistic, a wrong summary) is disclosed in `docs/DEVIATIONS.md` and the ledger, with the superseded numbers marked, never quietly overwritten.
7. **Freeze means tag.** A frozen design has a git tag; the register entry names the tag and the commit the run was made at.
8. **Reproducibility is tested, not assumed.** Replays (`--no-log`) must reproduce results exactly; non-reproducible code is a defect, fixed and disclosed (see the B0 incident).
9. **Naming.** E-nnn experiments, H-n hypotheses, D-nn decisions, M-n milestones, W-nn tasks; ledger files by date and slug; commit messages say what and why, never name people or wallets.
10. **Ethics gate.** Nothing is committed that identifies a person or a wallet's owner; seed addresses stay out of git (`tests/test_no_seed_leak.py`).

## 5. How a newcomer reconstructs the work in 30 minutes
`docs/STATUS.md` (where we are) -> `docs/RESEARCH_PLAN.md` (what we test and why) -> `docs/ROADMAP.md` (milestones and what each proves) -> `docs/EXPERIMENT_REGISTER.md` (every test, in order) -> `results/README.md` (the files) -> the ledger entry of any experiment for how it went.

## 6. Audit of the project against this standard (9 Oct 2026, written when the standard was adopted)
| Element | Status | Evidence or gap | Action |
|---|---|---|---|
| Pre-registered design for the confirmatory H1 runs | Met | `PREREGISTRATION.md`, tags `prereg-frozen`, `validation-protocol`, `locked-test-protocol` | keep |
| Exploratory vs confirmatory labelling | Met for results, **partial for window exposure** | `results/README.md` status column; but the validation window had been inspected by exploratory tests on 7 Oct (anchored test, proxy tests) and some documents said it was untouched | exposure table in `RESEARCH_PLAN.md`; correction recorded in `DEVIATIONS.md` (D43) |
| All tests logged | Met since 9 Oct afternoon (dev log from the sweep onward); **earlier exploratory tests (4 to 8 Oct) predate the log** | ledger entries and result files exist for them | register backfills them as E-001 to E-011 with "predates the log" |
| Central experiment register | **Missing until now** | results were in ledger entries and files only | `EXPERIMENT_REGISTER.md` created and backfilled (D43) |
| Hypothesis register with H0, test, decision rule | Partial | in `PREREGISTRATION.md` but spread over amendments | consolidated in `RESEARCH_PLAN.md` section 3 |
| Roadmap with what each milestone proves | **Missing** (task board and gates existed, "what it proves" did not) | `PLAN_v3.md` section 8, `TASKS.md` | `ROADMAP.md` created (D43) |
| Methods and formulas in one place | **Missing** | definitions were in script docstrings and amendments | `METHODS_AND_STATISTICS.md` created (D43) |
| Deviations log | **Empty although several deviations occurred** | the template table in `PREREGISTRATION.md` was blank | `DEVIATIONS.md` backfilled (D43) |
| Independent verification | Met | verify scripts for every result; shown to fail on corrupted inputs | keep; extend to new results |
| Provenance (versions, checksums) | **Partial** | checksums recorded only in the two run protocols; `requirements.txt` unpinned | `capture_provenance.py`, `requirements.lock.txt`, `results/provenance.md` (D43) |
| Reproducibility from a clean checkout | Not yet tested | G-FREEZE (20 Nov) | schedule a dry run before 20 Nov (milestone M10) |
| Hours log and contributions | **Missing** | `HOURS_LOG.md` absent; tempo check W2-05 has no data | templates created; each person fills weekly (cannot be reconstructed by the agent) |
| Second-reader rule | **Partial** | Ninad's approval is recorded on Walker's word | register has a `reviewed by` field; Ninad to review E-001 to E-032 |
| Data availability and licence statement | Partial | `DATA_SOURCES.md` | add to the paper's availability section; check MELT CC BY-NC terms for derived results |
| Ethics determination (human subjects) | **Open** | W2-17 | resolve with Prof. Singhal before any further collection |
| Terms-of-use review of the leaderboard source | **Open** | W2-10 | resolve before the paper |

## Amendment 1 (20 Oct 2026, D60): document classes and one place per fact
The standard's records are unchanged (register, deviation log, decision log, results, provenance). What changed is where the narrative lives and how often it is rewritten. Documents are static (frozen), append-only evidence, live (only `STATUS.md` kept to one page, `TASKS.md`, `CLAUDE.md`) or derived (updated at milestone close-out). Each milestone has one file in `docs/milestones/` that collects its purpose, work, results, findings and open items; mid-milestone only that file, the register and the deviation log change, and no number is copied into another document. `docs/README.md` maps every document. This supersedes the 'update every narrative document after every task' wording of D49 and `CLAUDE.md` of 10 Oct.
