# Phase map and decisions log

Mirrors detailed plan v2 and the approved v3 update (`docs/PLAN_v3.md`). Phases 1-4 are committed before 1 Dec 2026, P5 (WalletLM) is stretch work since 9 Oct (D22);
6-8 are roadmap. Update the status column every week with the gate result, hours spent and any cuts.

| Phase | Window | Owner | Code lives in | Status (9 Oct) |
|---|---|---|---|---|
| P1 Foundation | Oct 5-18 | both | `ingest/`, `config.py`, `eval/` | Data layer, PnL and edge tables, evaluation windows and lookahead audit done and verified (G1 passes on real data for dev and val). KOL seed lists imported (175 wallets). Eval spec drafted; the H1 part of the pre-registration is frozen (tag `prereg-frozen`); G0 treated as agreed informally (initials blank). The 3-page proposal is complete (Walker, 9 Oct). |
| P2 Parser + B0 | Oct 12-25 | Ninad | `parse/`, `signals/`, `baselines/` | PnL and signals library done. Deny-list v1 and template filter v2 drafted by Walker + agent, awaiting Ninad's review. B0 not started. |
| P3 Null model + B1 | Oct 19-Nov 1 | Ninad | `baselines/` | Not started (an exploratory KOL-anchored statistic exists, `baselines/kol_stats.py`; the agreed null model is W2-03). |
| P4 Validation: RQ-a, held-out protocol, locked test for H1 | Oct 26-Nov 8 | Walker | `eval/` | Not started as the confirmatory run. Early exploratory reads of configuration C (behaviour only) exist: `results/pseudopair_*.md`, `results/feature_ablation.md`. |
| P5 WalletLM (stretch) | Nov 2-22 | Ninad | `llm/` | Stretch work, only if weeks 1 to 6 are on time (D22). Not started. Compute gate G5 only if it runs. |

## Weeks and phases

The brief and `TASKS.md` count in weeks; plan v2 counts in phases. They overlap: Week 1 is P1; Week 2 ends P1 and starts P2;
Week 3 is P2 and P3; Week 4 is P3 and P4; Week 5 is P4 and starts P5; Weeks 6-7 are P5; Week 8 is presentation prep.

## Weekly log (add one row per sync)

| Week | Gate status | Hours Walker | Hours Ninad | Cuts or changes | Blockers |
|---|---|---|---|---|---|
| 1 (5-11 Oct) | G1 passes in tests (real-data audit pending). G0 not yet agreed. G-KOL criterion met on the data (80 wallets against 30), go decision pending. | not logged | not logged | Added exploratory proxy tests, deny-list and template filter ahead of B0 (they inform the spec). Seed lists come from archived snapshots, so no API key needed. | Week 1 tasks W1-01 to W1-09 are still open (Ninad onboarding, review, sync slot, seed-file sharing); hours not logged, so the tempo check has no data |

## Gates

| Gate | When | Pass criterion |
|---|---|---|
| G0 | Week 1 | `EVAL_SPEC.md` and `PREREGISTRATION.md` agreed by both of us (internal; no outside approval needed) |
| G1 | Week 1 | Lookahead audit passes: injected future data is caught. **Status 9 Oct: passes on synthetic data and on REAL data for the dev and val windows** (`results/lookahead_audit_real.md`; builders only) |
| G-KOL | End of Week 2 | At least 30 distinct seed wallets, each with 100+ swaps and 50+ tokens in the window; otherwise RQ-b is on-chain-only exploratory. **Status 7 Oct: criterion met on the data** (80 wallets qualify, 60 from the 20 Feb 2025 board alone; see `results/kol_overlap.md`); go decision to be confirmed in the weekly sync |
| G-H1 (formerly G-FLOOR) | Weeks 5-6 | Locked test run once; the H1 outcome (strong, partial or none) and RQ-a per-tier precision/recall with intervals under at least two held-out-signal configurations reported |
| G5 | about 2 Nov, only if the stretch language-model work runs | Measured seconds per pair times planned passes fits the Mac budget; otherwise file Explorer or rent a GPU |
| G-FREEZE | 20 Nov | Code frozen; every reported number regenerates from a clean checkout |

## Decisions added since plan v2

| # | Decision | Date |
|---|---|---|
| D12 | KOL identity: public third-party or self-disclosed labels only, pseudonymised at ingestion (KOL_001), name table off-repo and offline, never published. No attribution of any other wallet's owner. | 4 Oct |
| D13 | Effort: 10-20 h/week each through 1 Dec; tempo check at end of Week 2. | 4 Oct |
| D14 | Compute: Mac mini (MLX) for LLM work for now; Explorer or rented GPU decided at G5. Supersedes plan v2 D5 (rent) as the default. | 4 Oct |
| D15 | RQ-b: floor first; KOL track gated by G-KOL; fallback on-chain-only exploratory. *Floor-first superseded by D22.* | 4 Oct |
| D16 | KOL seed wallet addresses stay out of git (git-ignored `private/`); Walker shares the lists and registry with Ninad directly. | 7 Oct |
| D17 | Deny-list v1 (draft, for Ninad's review): exchange accounts plus hubs, i.e. accounts paired with more than 100 distinct wallets in a window's swap, transfer or bundle edges; built point-in-time per window. The swap tier is almost entirely hub-driven in validation (748 pairs fall to 10) and needs a decision in the spec. | 9 Oct |
| D18 | Project framing: within one semester we prove the phenomenon and the fundamental building blocks on historical data, so that live data can be connected later. The blocks are derived from the live architecture (`docs/LIVE_ARCHITECTURE.md`), not listed from what already exists. Continuous live collection is roadmap. See `PLAN_v3.md` section 0. | 9 Oct |
| D19 | Live design principles: a collector, one storage structure and CPU analysis come first (no powerful GPUs long-term; a language model is optional); coverage follows the KOL leaderboards all day rather than individual coins; analysis is lagged (30+ days), aggregate, with no lookup or real-time output. See `docs/LIVE_ARCHITECTURE.md`. | 9 Oct |
| D20 | *Superseded by D22 (stretch work).* Four feasibility checks are in scope this semester, with pass criteria written first: S1 parser fidelity, S2 leaderboard capture (after the terms-of-use review), S3 intake completeness, E1 collector-view sufficiency on MELT. Cut order if hours are short: WalletLM, RQ-c, S3, S1, S2; E1 last. | 9 Oct |
| D21 | Decision criteria are written in the proposal as approaches, not fixed numbers: the proposal says what is tracked and the form of the rule; thresholds are chosen on the development window and recorded before the validation and locked-test runs, and may be refined during development but never after those results are seen. Outcomes are tiered (strong, partial, none), and the rest of the project stands whatever H1's outcome. The test-reduction approach is hierarchical: one aggregate test per anchor against placebo anchors first, then wallet-level tests inside passing anchors. | 9 Oct |
| D22 | Aligned with the submitted 3-page proposal: H1 (RQ-b) is the primary hypothesis and its outcome is never cut; RQ-a validates the method; RQ-c is a simulation; the language-model comparison and the collector checks S1, S2, S3, E1 are **stretch work**, done only if weeks 1 to 6 are on time (supersedes D20 and the floor-first rule of D15). Cut order: stretch first, then RQ-c. The detailed 9-page proposal (v7) is the reference version. | 9 Oct |
| D23 | Snapshot policy: collect leaderboard snapshots dated before each window where they exist; otherwise use the available snapshots, report results by snapshot date and state the limitation (all current snapshots post-date the development and validation windows). | 9 Oct |
| D24 | **Decided by Walker (Ninad not yet asked):** the swap tier is kept as a **labelled case**, not a pooled tier (task W2-12). G0 is treated as agreed informally on the basis that Walker and Ninad are aligned; the initials tables stay blank and the open items in `PREREGISTRATION.md` stay open. | 9 Oct |
| D25 | **Proposed, not yet decided (waiting for Walker's go):** (a) a **threshold sweep** instead of single cutoffs: minimum events 3 to 20, anchor activity 5 to 40+, control strictness; report the whole curve, so a gap like "4 events against a cutoff of 5" shows as a slope; (b) an **exploration log**: every test run on the development window is recorded and the count is the correction family; (c) an optional **fenced exploration agent** on the Mac mini (stretch): development window only, read-only, no network, no keys, no names, outputs to `exploration/` labelled hypothesis-generating, anything promising pre-registered and confirmed on validation. Reason: free-running exploration without (b) is a forking-paths risk that undercuts H1. | 9 Oct |
| D26 | **Decided by Walker:** approve (a) the threshold sweep (W2-19) and (b) the exploration log (W2-20) from D25; **hold** (c) the fenced exploration agent (W2-21) until the sweep and log exist and Walker re-opens it. W2-22 still waits for Walker's go. | 9 Oct |
| D27 | **Decided by Walker:** W2-22 approved; stage 1 placebos are matched on events (tokens decile x events decile x entry-rank quintile), tokens-only kept as a sensitivity row; stage 2b specificity (halves design) added to `EVAL_SPEC.md` 8.1a; size-only baseline defined for B2. | 9 Oct |
| D28 | **Decided by Walker (proceed with all six steps):** `MIN_ACTIVITY` split into `MIN_WALLET_ACTIVITY` (RQ-a, 5) and the RQ-b parameters `MIN_ANCHOR_EVENTS` and `MIN_RECURRER_EVENTS`, chosen by a pre-registered placebo-only rule (primary 15 and 5; grid 10/15/20 and 4/5/6; conclusion must hold across the grid); per-slot rate primary with a crowd-matched arm; canonical rank bins; seeded bootstrap; equivalence-style null with Delta = log 1.25 and a minimum-detectable-effect condition; tag `pre-minactivity` (pushed) marks the state before. Two analysis errors found and corrected after the first diagnostics run (arithmetic placebo mean; anchors with no earlier buyer) are disclosed in `PREREGISTRATION.md`. | 9 Oct |
| D29 | **Decided by Walker:** Amendment A: the size-adjusted residual (placebo-fitted log-log regression of recurrers on events and crowd, refit per window, coefficients recorded) is the SOLE primary for H1 stage 1; per-slot and raw count are secondaries; stability rule for refitted coefficients (0.15); Delta = log 1.25 kept (conventional basis stated) with an equivalence sensitivity curve; dev window declared unable to support confirmatory claims; `main` pushed with tag `prereg-frozen` before any validation work. | 9 Oct |
| D30 | **Decided by Walker:** (a) diagnose the negative H1 gap on dev (entry timing, placebo residuals, log-linearity), diagnose only, no change to the frozen design (result: timing and functional form do not explain it, cause open); (b) Ninad reviews the counterfactual (bins and matching first, then the halves design, then the pooled before-share) before validation opens (`docs/NINAD_REVIEW_REQUEST.md`); (c) RQ-a floor `MIN_WALLET_ACTIVITY`: primary 5, declared sensitivity 5 / 10 / 20; (d) the H1 wording does not lean on the agreement of the sweep and stage 2b. | 9 Oct |
| D31 | **Decided by Walker:** the `MIN_WALLET_ACTIVITY` sensitivity grid is 1 / 3 / 5 / 10 (primary stays 5; supersedes 5 / 10 / 20 of D30) because the low-activity range is where data is thin; a verify script for `gap_diagnostics.py` is written (`scripts/verify_gap_diagnostics.py`); the two remaining candidate causes of the H1 gap (trade size, token type) are NOT pursued now, to finish the current work first; Ninad has approved the decisions (per Walker), so W2-23 is treated as approved with the written request kept for the record; `main` pushed. | 9 Oct |
| D32 | **Decided by Walker:** validation-window preparation before any confirmatory run, placebo-only and size-only, under a protocol written first (`PREREGISTRATION.md`): seed-anchor counts, pool fit stability against dev (0.15 rule), null contrast and minimum detectable effect, size balance; no seed recurrence and no KOL-versus-placebo contrast on validation; no re-selection of e and m; separate log `results/validation_prep_log.csv`. Result: 83 seed anchors, stability ok (max change 0.080), MDE 1.154 at the primary cell (grid max 1.171 < 1.25), crowd imbalance +0.18 (excludes 0); on validation the selection rule would pick e = 10 (reported, not acted on). | 9 Oct |
| D33 | **Decided by Walker:** prepare the validation run protocol (`docs/VALIDATION_RUN_PROTOCOL.md`): one logged run, `scripts/threshold_sweep.py --window val --go RUN-VALIDATION-ONCE`, guarded (refuses without the go string, refuses a second logged run), classification fixed in advance (excess, deficit, equivalent within 25%, inconclusive; tiers strong, partial, none; robust or grid-dependent), input checksums recorded, verification by `scripts/verify_sweep.py --window val`; the run itself needs Walker's explicit go after the protocol is committed, pushed and tagged. | 9 Oct |
| D34 | **Validation run done (Walker's go, once):** H1 stage 1 on the validation window under the protocol: primary cell deficit -0.193 (-0.265, -0.125), tier none, robust over the 18 grid cells; excess above 25% ruled out (MDE 1.154); two-sided 25% equivalence not met; secondaries reported (per-slot -0.276, raw count -0.029 equivalent); dev replicated; stages 2, 3, 2b not run; cause open. Verified (`verify_sweep.py --window val`). | 9 Oct |
| D35 | **Decided by Walker:** locked-test preparation (same placebo-only and size-only protocol as D32; protocol written first; test-window deny-list built once; log `results/test_prep_log.csv`). Result: 49 seed anchors at the primary cell (underpowered, rule c); MDE 1.325 at the primary cell, above Delta 1.25, so an equivalence statement is not allowed for the test claim (rule a); the pool fit moved by more than 0.15 in every grid cell versus dev (stability flag: both fits reported, a finding); no re-selection. The locked-test run protocol (`docs/LOCKED_TEST_RUN_PROTOCOL.md`) is still to be written and tagged before the single run. | 9 Oct |
| D36 | (next decision goes here) | |

## Rules

- No real-world identity attribution; link wallets to wallets only.
- Pseudonymise influencer handles (KOL_017) at ingestion. No names in the repo, docs, results, prompts or agents.
- No private keys anywhere. No signing or transaction-building tools in agents.
- Data is never committed (see `.gitignore`); each machine points at its own copy via `.env`.
- MELT is CC BY-NC 4.0: non-commercial research use only.
- Results are statistical relationships between wallets at a stated evidence tier, never a verdict about a person.
