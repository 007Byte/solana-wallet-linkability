# Paper evidence table: which tests go in the paper

**Purpose.** One row for every test in `EXPERIMENT_REGISTER.md` (E-001 to E-044, superseded ones included), so Walker and Ninad can decide what the paper reports, what goes to the appendix and what stays in the register only. The register itself is supplementary material (reporting checklist in `PAPER_OUTLINE.md`), so nothing is hidden by leaving a row out of the text.
**Status:** PROPOSAL of 12 Nov 2026 by the agent; the proposed scores are a starting point, not a decision. Ninad and Walker fill the last three columns; the result is then copied into `PAPER_OUTLINE.md` at close-out. Same table as a spreadsheet: `paper_evidence_table.csv`. Results are not restated here: the register entry and the claim row hold the numbers (D60).

## How the scores work
- **Value (1-5):** how much the test tells us about its question, whatever the paper does with it. 5 = decides a hypothesis; 3 = explains or stress-tests a result; 1 = superseded or only a step.
- **Proposed paper score (1-5):** 5 = headline of the main text; 4 = main text, supporting result; 3 = one sentence or an appendix table; 2 = appendix or methods footnote; 1 = register only.
- **Evidence class:** confirmatory (pre-registered, run once) is the strongest; then calibration/audit (shows the method is sound); then pre-specified simulation; then exploratory (informative, but the window or label design had been seen); then preparation and superseded.

## The results with the best kind of evidence
| Rank | Test | Why it ranks here |
|---|---|---|
| 1 | **E-034** (H2, locked test) | Confirmatory, single run, pre-registered family of nine cells with a multiplicity adjustment. Supported for transfer only; funder and bundle are reported as not supported. |
| 2 | **E-023** (H1, locked test) | Confirmatory, single run, the only never-inspected window; but underpowered (49 anchors). |
| 3 | **E-021** (H1, validation) | Confirmatory, single run; the window had been inspected by exploratory tests (X-01). |
| 4 | **E-014** (placebo calibration) | Shows the H1 statistic is unbiased under the null, which makes the H1 result interpretable. |
| 5 | **E-036, E-040, E-030** (H2 robustness) | Exploratory but they stress-test E-034: transfer is stable, funder and bundle fragile, and the gain survives size matching. |
| 6 | **E-042 with E-043** (H3) | Pre-specified single-run simulation; informative null plus a disclosed construction artefact. |

Exploratory tests ran on development or already-exposed windows (X-28), so they support context and robustness, not a confirmatory claim.

## Suggested paper budget
Headline in the main text: E-021, E-023, E-034, E-042 (with E-043 as the disclosure). Main-text support: E-026, E-028, E-029, E-036, E-040, E-014. Everything scored 3 or below: one sentence or the appendix. The count of exploratory tests must be stated (checklist item).

H4 (language model) has not been run; it has no rows yet (protocol draft `H4_LLM_PROTOCOL.md`).


## H1 (RQ-b): do KOL anchors have more recurring early wallets than placebos?

| ID | Question | Test | What it showed | Evidence class | Value (1-5) | Proposed paper score (1-5) | Proposed placement | Claim row | Ninad score (1-5) | Ninad placement | Final decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E-003 | H1 | Whale pilot (premise test) | Early pilot of the premise; no claim row cites it | exploratory | 1 | 1 | Register only | - | | | |
| E-004 | H1 | KOL seed overlap with the dataset (G-KOL) | Aggregate seed counts per window (no names, no addresses) | descriptive | 3 | 3 | Data section | - | | | |
| E-005 | H1 | KOL-anchored test, old H3 | Superseded by the redesigned H1 | superseded | 1 | 1 | Register only | - | | | |
| E-011 | H1 | Dataset summary, early-entry profile, power check | Population counts and the power basis for H1 | descriptive | 4 | 4 | Table 1; H1 power | - | | | |
| E-012 | H1 | Threshold sweep v1 | Superseded (biased) | superseded | 1 | 1 | Register only | - | | | |
| E-013 | H1 | Event-matched placebos, stage 2b v1 | Superseded; its question is answered by E-018 | superseded | 1 | 1 | Register only | - | | | |
| E-014 | H1 | Placebo-only diagnostics, parameter selection, calibration | Statistic unbiased under a placebo-versus-placebo null (false positives 2% to 10%); raw or per-slot comparison is size-confounded | calibration | 4 | 4 | Methods; Fig 5 | C7 | | | |
| E-015 | H1 | Placebo-only scaling check | Supports the size adjustment | calibration | 3 | 3 | Appendix | C7 | | | |
| E-016 | H1 | H1 stage 1 on the declared grid (dev) | Anchors have fewer recurrers than size-matched placebos: dev -0.181 | exploratory | 3 | 3 | Fig 2 (dev panel) | C3 | | | |
| E-017 | H1 | Gap diagnostics (timing, residuals, linearity) | Deficit not explained by entry timing or the log-linear form; cause open | exploratory | 3 | 3 | Discussion | C6 | | | |
| E-018 | H1 | Stage 2b specificity v2 (dev) | Recurring early wallets form a general early-buyer pool, not a KOL-specific group | exploratory | 3 | 3 | Discussion (short) | C5 | | | |
| E-020 | H1 | Validation-window preparation | Calibration and minimum detectable effect for validation; excess above 25% ruled out | preparation | 2 | 2 | Appendix | C4 | | | |
| E-021 | H1 | H1 stage 1, validation, single run | Deficit -0.193 (-0.265, -0.125) | confirmatory | 5 | 5 | Main text (headline) | C3, C4 | | | |
| E-022 | H1 | Locked-test preparation | Counts and calibration only, no outcome | preparation | 1 | 2 | Appendix (exposure table) | - | | | |
| E-023 | H1 | H1 stage 1, locked test, single run | Deficit -0.230 (-0.421, -0.056); never-inspected window; underpowered (49 anchors) | confirmatory | 5 | 5 | Main text (headline) | C3 | | | |
| E-037 | H1 | Follow-up F-01: group-level recurrence | Deficit unchanged when recurrers are counted as linked groups | exploratory | 3 | 3 | Discussion (one paragraph with E-038, E-039) | C22 | | | |
| E-038 | H1 | Follow-up F-02: mirror (repeat followers after the anchor) | Followers at placebo level; deficit is direction-specific | exploratory | 3 | 3 | Discussion (same paragraph) | C22 | | | |
| E-039 | H1 | Follow-up F-03: crowd turnover among earlier buyers | Dilution by a transient crowd does not explain the deficit | exploratory | 3 | 3 | Discussion (same paragraph) | C22 | | | |
| E-041 | H1 | Follow-up F-05: planted-effect check on the H1 statistic | About 20 planted wallets needed to be seen; rotating insiders are invisible to an address count | exploratory | 4 | 4 | Discussion and limitations | C23 | | | |

## H2 (RQ-a): does a behaviour model beat the best label-free baseline?

| ID | Question | Test | What it showed | Evidence class | Value (1-5) | Proposed paper score (1-5) | Proposed placement | Claim row | Ninad score (1-5) | Ninad placement | Final decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E-002 | H2, design | Signal gate | Signal-linked pairs exist in the tens of thousands per window; small bot-heavy linkable population (about 12% of wallets) | exploratory | 4 | 4 | Data section and limitations | C2 | | | |
| E-006 | H2 | Pseudo-pair linkability | Same-wallet time-half matching (proxy); the label type was dropped from later work | exploratory | 2 | 2 | Register only | - | | | |
| E-007 | H2 | Pseudo-pair transfer to cross-wallet pairs | Whether the proxy score ranks linked pairs | exploratory | 2 | 2 | Register only | C2, C8 | | | |
| E-008 | H2, H1 | Deny-list v1 | Hubs and exchange accounts removed | preparation | 2 | 2 | Methods (one sentence) | - | | | |
| E-009 | H2 | Template-bot filter v1 (failed) and v2 | v1 failed, v2 density rule adopted; failure is disclosed | preparation | 3 | 3 | Methods and deviations | - | | | |
| E-010 | H2 | Feature ablation (first version) | Superseded in detail by E-029 | exploratory | 2 | 2 | Register only | C8 | | | |
| E-024 | H2 | B0 first development read | Early-buyer co-occurrence adds no linkage evidence; its AUC is a coverage effect | exploratory | 3 | 3 | Results (baselines, short) | C9 | | | |
| E-025 | H2 | B0 coverage diagnostic | Confirms the coverage reading of B0 | exploratory | 3 | 3 | Results (with E-024) | C9 | | | |
| E-026 | H2 | Activity-only and size-only baselines (A0, S0, AS0) | Label-free similarity of activity and size is a strong baseline: the bar B2 must beat | exploratory | 4 | 4 | Results (baselines) | C8 | | | |
| E-027 | H2 | Pair-feature computation and independent verification | Spec written first, verifier shown to fail on corrupted input | preparation | 4 | 4 | Methods | C16 | | | |
| E-028 | H2 | B1 and B2 development reads, validation hold-out | B2 beats best label-free baseline (AUPRC +0.31 to +0.41 at 10:1, validation); B1 far below baseline | exploratory | 4 | 4 | Results (RQ-a) | C10, C13 | | | |
| E-029 | H2 | B2 group ablation (dev) | Gain spread over redundant groups; for bundle trade size carries it | exploratory | 4 | 4 | Results; Fig 7 | C11 | | | |
| E-030 | H2 | Sensitivity: activity floor and template filter | Gain stable in every variant (rule written before the run: STABLE) | exploratory | 3 | 3 | Appendix plus one sentence | C17 | | | |
| E-031 | H2 | Calibration check: 30 s bucket offset | Score does not depend on the offset (AUC differences 0.001 or less) | exploratory | 2 | 3 | Appendix | C18 | | | |
| E-032 | H2 | Failure analysis (group-level only) | B2 measures same-script similarity: top negatives are near-twins, bottom positives are asymmetric or uncovered | exploratory | 3 | 4 | Discussion | C19 | | | |
| E-033 | H2 | Locked-test preparation (RQ-a) | Labels and counts only, no scores | preparation | 1 | 1 | Register only | - | | | |
| E-034 | H2 | Locked-test run (H2 confirmatory, single run) | Supported for transfer only (AUPRC +0.604, Holm p 0.021); funder and bundle NOT supported | confirmatory | 5 | 5 | Main text (headline) | C20 | | | |
| E-035 | H2 | Run-script rehearsal on validation | Code reproduces E-028 step 2b | audit | 1 | 2 | Methods (one sentence) | C16 | | | |
| E-036 | H2 | Locked-test secondary analyses | Transfer stable across eight variants; funder and bundle positive but fragile | exploratory | 4 | 4 | Results plus Fig 8 | C21 | | | |
| E-040 | H2 | Follow-up F-04: size-matched negatives | Gain survives size matching (S0 falls to chance) | exploratory | 4 | 4 | Results (robustness) | C24 | | | |

## H3 (RQ-c): do simple evasion practices lower recovery?

| ID | Question | Test | What it showed | Evidence class | Value (1-5) | Proposed paper score (1-5) | Proposed placement | Claim row | Ninad score (1-5) | Ninad placement | Final decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E-042 | H3 | RQ-c evasion simulation (four practices, frozen models) | Only size jitter lowers recovery (+0.006); rotation and fresh wallet not distinguishable from zero (wide intervals); delayed entry reversed | pre-specified simulation, single run | 4 | 4 | Results (RQ-c, primary table) | C14 | | | |
| E-043 | H3 | Why delayed entry raises recovery | Reversal is a pair-construction artefact (X-43), not a finding | diagnosis | 4 | 4 | Results (short, honest disclosure) | C14 | | | |
| E-044 | H3 | Do rotation and fresh-wallet rows carry the same artefact | They do not; the shared-token set can only shrink there | diagnosis | 3 | 3 | Appendix | C14 | | | |

## Data and audit (all questions)

| ID | Question | Test | What it showed | Evidence class | Value (1-5) | Proposed paper score (1-5) | Proposed placement | Claim row | Ninad score (1-5) | Ninad placement | Final decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E-001 | All | Data layer validation | Parsed data reproduce the dataset's own features; layer internally consistent | audit | 3 | 3 | Methods (one sentence) | C1 | | | |
| E-019 | All | Lookahead audit on real data (G1) | Point-in-time edge builders do not leak the future | audit | 4 | 4 | Methods | C1 | | | |
