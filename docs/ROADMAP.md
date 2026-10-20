# Roadmap and milestones

Each milestone says **what it proves or tests**, which hypothesis it serves, what must be true before it starts, what must exist when it ends (so that it is verifiable and documented), who owns it, when, what could go wrong, and its status. A milestone is finished only when its exit criteria are met AND the experiment register, ledger, results index and `docs/STATUS.md` are updated (`docs/RECORD_KEEPING_STANDARD.md`). Dates follow the 8-week plan (`docs/PLAN_v3.md` section 8): presentation Tue 1 Dec, final report Tue 15 Dec, code freeze Fri 20 Nov. Status as of 10 Oct 2026 (after D48). Task-level detail: `docs/TASKS.md`; gates: `docs/PHASES.md`; hypotheses: `docs/RESEARCH_PLAN.md` section 3.

## Overview
| M | Milestone | Serves | Due | Status |
|---|---|---|---|---|
| M0 | Foundations: data layer, windows, point-in-time builders, lookahead audit | all | 11 Oct | **Done** (G1 passes on real data) |
| M1 | H1 design pre-registered and frozen | H1 | 9 Oct | **Done** (tags) |
| M2 | H1 stage 1, confirmatory, validation window | H1 | 9 Oct | **Done** (tier none, deficit) |
| M3 | H1 stage 1, locked test, once | H1 | 9 Oct | **Done** (tier none, deficit, underpowered) |
| M4 | RQ-a baselines: naive, B0, activity-only, size-only, combined (dev reads) | H2 | 9 Oct | **Done** (dev, exploratory) |
| M5 | Scientific-record infrastructure and reproducibility capture | all | 12 Oct | **In progress** (D43) |
| M6 | Reviews and approvals: Ninad's second reading, ethics determination, terms of use | all | 16 Oct | Open |
| M7 | RQ-a models: B1, B2, held-out-signal protocol code, dev reads | H2 | 1 Nov | **Done** 10 Oct (exploratory; features, B1/B2 dev and validation reads, ablation, sensitivity, calibration and failure analysis, all verified) |
| M8 | RQ-a confirmatory evaluation: protocol, validation choice, locked test once (gate G-H1, RQ-a part) | H2 | 8 Nov | **Done** 20 Oct (report wording left): protocol decisions accepted (D53), preparation done (E-033), run script and rehearsal done (E-035), protocol frozen and tagged `rqa-locked-test-protocol` 20 Oct (D56); locked test run once and verified 20 Oct (E-034, D57): H2 supported for transfer only, not for funder or bundle; secondary analyses done and verified 20 Oct (E-036, D58); M8 exit: report wording left |
| M9 | RQ-c evasion simulation | H3 | 15 Nov | Not started |
| M10 | Freeze: clean-checkout regeneration, provenance, artifact (gate G-FREEZE) | all | 20 Nov | Not started |
| M11 | Paper draft, presentation, final report | all | 1 Dec / 15 Dec | Not started |
| MX | Optional and stretch (labelled exploratory): cause of the H1 deficit; WalletLM; collector checks | H4 / H1 | only if on time | On hold |

## Milestones in detail

### M0 Foundations (done)
- **Proves:** the data layer is correct (19 integrity checks, PnL conservation, edges justified by raw rows) and no feature or edge can see the future.
- **Entry:** MELT downloaded. **Exit:** Parquet tables, PnL and edge tables, windows, G1 on synthetic and on real data (dev, val; with a peeking control that differs), verify scripts for each table.
- **Evidence:** E-001, E-019. **Owner:** Walker + agent (Ninad to review). **Risk:** a hidden look-ahead path in downstream scripts not covered by the audit (the audit covers the edge builders; the RQ-b scripts apply window filters and are verified separately).

### M1 H1 design frozen (done)
- **Proves:** that the confirmatory H1 analysis could not be tuned to its outcome: parameters, statistic, decision rules and wording were written and tagged first.
- **Exit:** `PREREGISTRATION.md` rules and Amendment A, tag `prereg-frozen`, disclosure of errors found on the way (X-04 to X-11).
- **Evidence:** E-014, E-015. **Limitation:** dev contrast had been seen (X-09); validation had been inspected by exploratory tests (X-01).

### M2 and M3 H1 stage 1 confirmatory runs (done)
- **Test:** H1 (do seed anchors have more recurrers than matched placebos at equal size?). **Result:** no support on any window; at the primary cell a deficit: dev -0.181, validation -0.193 (-0.265, -0.125), locked test -0.230 (-0.421, -0.056; 49 seed anchors); excess above 25% ruled out on validation (MDE 1.154); equivalence within 25% not met.
- **Exit:** run protocols approved and tagged, one logged run each, verified, results indexed; gate G-H1 (H1 part).
- **Evidence:** E-020 to E-023. **Interpretation rule:** `docs/H1_WORDING.md`; windows reported side by side, no pooling.

### M4 Baselines (done on dev)
- **Proves:** the bar for any pair-linking model: label-free activity and size similarity separate signal-linked pairs from co-traders (AUC 0.78 to 0.98) and co-entry (B0) adds nothing beyond coverage.
- **Evidence:** E-024 to E-026. **Limitation:** dev only; proxy labels.

### M5 Scientific-record infrastructure (in progress, due 12 Oct)
- **Proves nothing scientific; it makes everything else defensible.** **Exit:** `docs/RECORD_KEEPING_STANDARD.md`, `RESEARCH_PLAN.md`, `METHODS_AND_STATISTICS.md`, `ROADMAP.md`, `EXPERIMENT_REGISTER.md` (E-001 to E-032; the first 26 backfilled, later ones recorded when run), `DEVIATIONS.md`, `PAPER_OUTLINE.md`, `HOURS_LOG.md`, `CONTRIBUTIONS.md`, `scripts/capture_provenance.py` + `results/provenance.md` + `requirements.lock.txt`; tests keep the register and the results index complete.
- **Owner:** Walker + agent; **Ninad to read** the register and the standard.

### M6 Reviews and approvals (due 16 Oct)
- **Why:** the second-reader rule, ethics and licence compliance are preconditions for a publishable paper. **Exit:** Ninad has read E-001 to E-032, the RQ-a code and the design documents and records `reviewed by`; human-subjects determination from Prof. Singhal (W2-17); terms-of-use note for the leaderboard source (W2-10) and for using archived copies; G0 initials.
- **Risk:** Ninad's availability; a negative ethics or ToS finding would change data use.

### M7 RQ-a models (due 1 Nov)
- **Tests H2 (development stage):** does anything beyond activity and size recover linked pairs? **Work:** B1 (graph heuristic with evidence weights), B2 (gradient boosting on pair features: token overlap, co-entry timing, lead-lag, same-slot activity, size and hold-time similarity), held-out-signal configurations A, B, C implemented in `eval/heldout.py` and `eval/metrics.py`, dev reads against AS0 with paired intervals.
- **Entry:** M4 (done) and the pair-feature specification `docs/PAIR_FEATURES_SPEC.md` (done, D44, written before coding). **Exit:** dev results per tier and configuration, verify scripts, register entries; a decision on whether B2 beats AS0 on dev (descriptive).
- **Status 10 Oct: done (exploratory); exit criteria met (D50).** **Done and verified:** spec (D44, W2-33); features (E-027, D45, W2-34); B1 and B2 development read out of fold (E-028 step 1, D46); group ablation (E-029, D47); validation hold-out with restricted and wallet-disjoint rows (E-028 step 2b, D48); sensitivity to the activity floor and template filter (E-030, STABLE), bucket-offset calibration (E-031, offset-free), failure analysis (E-032: errors at the extremes of self-similarity) (W2-36, D50). **Result so far (exploratory; validation tuned on, X-28):** B2 beats the best label-free baseline (AS0) in every cell, configuration C AUC 0.962 to 0.966 for funder, transfer and bundle against 0.739 to 0.884; B1 weak; swap contaminated (X-27); configurations A and B inflated (X-26). **Left:** the clean-checkout rerun (M10). **Evidence:** E-027 to E-032; deviations X-23 to X-28.
- **Risk:** B2 does not beat AS0 (it does so far; the finding would otherwise be that activity and size carry the signal); leakage between features and labels (held-out configurations exist for this; swap is contaminated by construction); optimism from tuning (the locked test is the only untouched RQ-a window).

### M8 RQ-a confirmatory evaluation (due 8 Nov)
- **Tests H2:** pre-registered, on validation (choose) and the locked test (once). **Entry:** a protocol written and tagged first (as for H1), the activity floor sensitivity 1 / 3 / 5 / 10, the token-cluster bootstrap, a window-exposure statement for RQ-a (validation is now used for model choice, X-28, and for proxy reads before that), Walker's decisions on open decision 4, the Holm family, the negative-sampler artefact (X-26) and whether swap is reported (task W2-37). **Exit:** gate G-H1 (RQ-a part), results per tier and configuration with intervals.
- **Status 20 Oct: done; exit criteria met except the report wording.** **Done and verified:** protocol drafted with recommendations (D52) and accepted by Walker (D53, X-31); preparation, labels and counts only (E-033, D54: family of nine cells, no small cell); guarded run script, independent verifier with self-test and validation dress rehearsal (E-035, D55, X-32); protocol frozen and tagged `rqa-locked-test-protocol` (D56; Ninad's approval on Walker's word, X-21); locked test run once and verified (E-034, D57); secondary analyses (E-036, D58, X-33).
- **Result (confirmatory, E-034):** H2 is supported for **transfer only**: configuration C AUPRC +0.604 over the best label-free baseline, Holm-adjusted p 0.021. Funder (+0.278, adjusted p 0.322) and bundle (+0.168, adjusted p 0.275) are not supported (the restricted interval includes 0); 4 of 9 family cells pass. **Secondary (E-036, exploratory):** transfer stable across the eight floor and template variants and the sampler offset; funder and bundle positive but fragile; failure pattern as on validation. **Left:** report wording and tables (W2-41), replay determinism (W2-42), Ninad's read of the RQ-a code (W2-30, X-21).
- **Risk (realised):** locked-test power for funder and bundle in the restricted evaluation; the RQ-a claim is narrower than the exploratory validation reads suggested (funder and bundle gains are smaller on the test than on validation).

### M9 RQ-c simulation (due 15 Nov)
- **Tests H3:** replays of evasion practices on held-out data; effect size per practice under configuration C; clearly labelled a simulation.

### M10 Freeze (due 20 Nov)
- **Proves:** reproducibility. **Exit:** clean checkout on a second machine regenerates every reported number (scripts, seeds, versions, checksums), `results/provenance.md` regenerated, artifact README, all register entries complete and reviewed.

### M11 Paper (due 1 Dec presentation; 15 Dec report)
- **Exit:** paper per `docs/PAPER_OUTLINE.md` with the claim-to-evidence map complete; every number traceable to a register entry; limitations and exposure table included; ethics and availability statements; slides.

### MX Optional and stretch (labelled; cut first)
- Exploratory look at why the H1 deficit exists (the anchor's own trade size, token type): a labelled follow-up, never changes the confirmatory result. WalletLM (H4) and the collector checks S1, S2, S3, E1 only if weeks 1 to 6 are on time. The cut order is stretch first, then RQ-c; the H1 outcome and the record are never cut.

## Critical path and dependencies
M5 -> M6 (second reader reads the record) -> M7 (needs the pair-feature spec) -> M8 (needs the protocol) -> M10 -> M11. M9 is parallel to M7/M8. The hours log is needed for the tempo check (cut decisions); without it we cannot honestly judge whether M7 to M9 fit.

## What would change the plan
- B2 does not beat AS0 on dev: the RQ-a paper contribution becomes the strong baseline and the held-out analysis; M8 still runs.
- Ethics or ToS finding: pause data collection beyond MELT; use the existing archived snapshots only with a stated limitation.
- Schedule slips: cut RQ-c scope before M7/M8; never cut the record or the H1 reporting.
