# Project status: where we are, what was done, what is next

**Read this right after `CLAUDE.md`.** It is written for someone who was not here. Last updated: 9 Oct 2026 (after the locked-test run). Whoever ends a session updates it (rule in `CLAUDE.md`); the append-only detail is in `docs/ledger/entries/`, the decision log in `docs/PHASES.md`, the task board in `docs/TASKS.md`, and an index of every result file in `results/README.md`.

## 0. How the research is documented
The project follows `docs/RECORD_KEEPING_STANDARD.md` (adopted D43): `docs/RESEARCH_PLAN.md` (questions, hypotheses, why, threats, ethics) · `docs/METHODS_AND_STATISTICS.md` (formulas) · `docs/ROADMAP.md` (milestones and what each proves) · `docs/EXPERIMENT_REGISTER.md` (every test, E-001 to E-026) · `docs/DEVIATIONS.md` (every departure and error) · `docs/PAPER_OUTLINE.md` (claim-to-evidence map) · `results/provenance.md` (versions and checksums) · `docs/HOURS_LOG.md`, `docs/CONTRIBUTIONS.md`. A test is not finished until its register entry is complete.

## 1. The project in five lines
- Question: do separate Solana wallets mean separate identities? We **measure** how well public on-chain behaviour recovers wallets under common control (RQ-a), whether the same wallets enter before documented KOL wallets beyond chance (RQ-b, hypothesis H1), and how well simple evasion practices work (RQ-c, a simulation). Never a tool for identifying people (see the hard rules in `CLAUDE.md`).
- Course CS 6983, Fall 2026. Walker leads; Ninad is the engineer. Presentation 1 Dec 2026, code freeze 20 Nov, report 15 Dec. The 3-page proposal is **complete and not to be touched** (Walker, 9 Oct).
- Data: the public MELT dataset (not in git). Evaluation windows: development (1 Dec to 15 Jan), validation (15 Jan to 14 Feb), locked test (14 Feb to 2 Mar 2025).
- The H1 outcome is the protected result; the language-model comparison and the collector checks are stretch work (D22).
- Current headline (confirmatory, one window): see section 3.

## 2. What was done, in order (9 Oct session; decision numbers are in `PHASES.md`)
1. **Foundations and RQ-a proxies** (before this session's H1 work; Walker + agent): data validated, PnL and edge tables built and verified, evaluation windows, KOL seed lists (175 wallets, 142 in MELT, kept out of git), the pseudo-pair linkability and transfer tests, the deny-list v1 (D17) and template filter v2, feature ablation (trade size carries most of the behaviour-only signal), an exploratory KOL-anchored test (no support for H1).
2. **H1 measurement design (D25 to D31).** A threshold sweep and an exploration log (every dev-window test is logged; its count is the correction family), then placebo-matched anchors (matched on tokens, events and entry rank), a stage 2b specificity design, and **pre-registered rules written before any threshold was chosen** (D28): MIN_ACTIVITY split, parameters chosen from placebo-only diagnostics (primary e = 15 events per anchor, m = 5 events per recurrer; declared grid e in {10, 15, 20}, m in {4, 5, 6}), canonical bins, seeded bootstrap, equivalence margin Delta = log 1.25. Amendment A (D29): the **sole primary statistic is a placebo-fitted size-adjusted residual** (per-slot rate and raw count are secondaries). Frozen in git tags `pre-minactivity` and `prereg-frozen`.
3. **Errors found and corrected, in the open.** The first sweep divided by the arithmetic mean of the placebos (biased negative under the null); the first size-balance table had the same bias; seven pool anchors with no earlier buyer inflated the null variance; `pd.qcut` and the rank rule disagreed at bin edges. All are disclosed in `PREREGISTRATION.md`; superseded numbers are marked.
4. **Gap diagnostics (D30).** On dev, seed anchors had about 17% fewer recurrers than size-matched placebos. Entry timing and the log-linear form do not explain it (cause open).
5. **Gate G1 on real data (W2-11).** The lookahead audit of the edge builders passes on dev and val with a peeking control that differs.
6. **Validation-window preparation (D32)**, placebo-only, then the **single confirmatory validation run (D33, D34)** under a protocol written, approved and tagged first (`validation-protocol`): see section 3.
7. **Locked-test preparation (D35)**, placebo-only (test deny-list built once), then the **locked-test run protocol (D36)**, approved and tagged `locked-test-protocol`, and the **single locked-test run (D37)**: primary cell deficit -0.230 (-0.421, -0.056), 49 seed anchors, tier none, grid-dependent; corroborates the validation outcome (section 3).

8. **G-KOL go recorded (D38)** and **RQ-a started with B0 (D39, D40)**: B0, the early-buyer co-occurrence baseline, has a first exploratory development read: weak (AUC 0.56 to 0.62 against hard co-trader negatives) and clearly below an activity-only score (0.77 to 0.96); a follow-up diagnostic shows its AUC comes from coverage (linked pairs more often share at least 3 tokens), not from co-entry: among pairs where B0 is defined it is at or below chance (0.25 to 0.47). The bar for the next baselines is activity-only and size-only (section 3).

9. **Baselines first (D41, D42):** the activity-only, size-only and combined baselines A0, S0, AS0 are written and read on the development window on the same pair sets as B0: the combined baseline reaches AUC 0.78 to 0.98 against hard co-trader negatives, far above B0 (0.56 to 0.62). They are the bar for B1 and B2.

## 3. Results register (what we know; status matters)
Status: **C** = confirmatory (pre-registered, run once); **E** = exploratory (informs, does not confirm); **A** = audit or calibration; **P** = preparation (placebo-only, no KOL contrast). Details and exact files in `results/README.md`.

| What | Window | Status | Number | Verified by |
|---|---|---|---|---|
| **H1 stage 1, primary cell** (size-adjusted recurrers, seed anchors vs matched placebos) | **validation** | **C** | **-0.193 (95% -0.265 to -0.125)**: about 18% fewer recurrers at equal size; class **deficit**, tier **none**, **robust** (all 18 grid cells deficit); excess above 25% ruled out (MDE 1.154); two-sided 25% equivalence not met | `verify_sweep.py --window val` |
| **Locked test, same cell** (a regime-shift stress test, once) | locked test | **C** | **-0.230 (-0.421 to -0.056)**, 49 seed anchors; class deficit, tier none, **grid-dependent** (14 of 18 cells deficit, the four m = 4 cells not distinguishable); equivalence not allowed (MDE 1.325); pool fit flagged in every cell | `verify_sweep.py --window test` |
| Same cell on dev | development | E | -0.181 (-0.251 to -0.113), same class | `verify_sweep.py` |
| Secondaries on validation | validation | C (descriptive) | per-slot -0.276; raw count -0.029 (-0.148 to +0.082, would classify as equivalent within 25% alone); crowd arm -0.177 | same |
| Null contrast and MDE | dev, val, test | A / P | unbiased; false-positive rate 2% to 10%; MDE 1.13 (dev), 1.154 (val), **1.325 (test: above the margin)** | `verify_placebo_diagnostics.py` |
| Pool-fit stability (log recurrers on events and crowd) | val, test vs dev | P | validation stable (max change 0.08); **test flagged in every cell** (b_crowd 0.25 to 0.62 vs 0.69 to 0.80) | same |
| Seed anchors eligible (primary cell) | dev / val / test | P | 70 / 83 / **49 (underpowered)** | same |
| Entry timing and functional form as causes of the gap | dev | E | do not explain it (timing predicts -0.001 of -0.181; quadratic fit -0.184) | `verify_gap_diagnostics.py` |
| Stage 2b specificity (is the recurring group KOL-specific?) | dev | E | group is as early before placebo anchors as before its own anchor; no KOL-specific group | `verify_specificity_2b.py` |
| **Pair features P01 to P30, G01 to G06 computed and verified** (E-027; counts only, no model) | development | P | qualifying token excluded for 100% of negatives vs 58 to 99% of positives (co-trade artefact, restricted evaluation required); timing features defined for 19 to 70% of positives vs 4 to 35% of negatives; verify script 0 mismatches, fails on corrupted input | `verify_pair_features.py` |
| **Baselines A0, S0, AS0 first dev read** (RQ-a bars: similarity of activity, of trade size, of both; no fitted parameters) | development | E | AUC vs hard co-trader negatives, combined AS0: funder 0.909, transfer 0.812, bundle 0.781, swap case 0.977; AS0 minus B0 +0.19 to +0.39; recall at 1% FPR 0.15 to 0.33; stable across activity floors and the template filter. A proxy for common control (bot-heavy population), not proof | `verify_baselines_dev_read.py` |
| **B0 first dev read** (RQ-a baseline: early-buyer co-occurrence, no fitted parameters) | development | E | AUC vs hard co-trader negatives: funder 0.610, transfer 0.622, bundle 0.562, swap case 0.586; above the naive shared-token count for funder and bundle only; **activity level alone is much stronger (0.77 to 0.96)**; coverage 26% to 72% of positives; **among covered pairs B0 is at or below chance (0.25 to 0.47): the AUC is a coverage effect** | `verify_b0_dev_read.py` |
| Lookahead audit of the edge builders on real data (gate G1) | dev, val | A | PASS, peeking control differs | script has its own control |
| RQ-a proxy: same-wallet matching among 3,000 candidates | dev train, val eval | E | 27.9% top-1 (chance 0.03%) | `verify_pseudopair_inputs.py` |
| RQ-a proxy: transfer to cross-wallet linked pairs (AUC) | val | E | funder 0.92, transfer 0.80, bundle 0.78 (after deny-list and template filter) | `verify_pseudopair_transfer.py` |
| Deny-list v1 | dev, val, test | prep | 518 accounts in val; swap tier collapses (748 pairs to 10): labelled case (D24) | `verify_denylist.py` |

**How to say the H1 result** (fixed in `docs/H1_WORDING.md` 4b): "At equal size, KOL anchors have fewer recurrers than matched placebos (-0.193, interval -0.265 to -0.125), robust across the declared grid; excess above 25% is ruled out; the cause is not established." **Never** "KOLs recur significantly less" without that qualifier, never a statement about coordination, never "wallets cannot be linked" (RQ-a measures other, stronger signals).

## 4. The rules that govern the confirmatory work (do not skip)
- **Windows.** Dev is used for exploration (every test logged in `results/exploration_log.csv`; count = correction family). Validation was used once for the H1 confirmatory run, and the locked test was run once (9 Oct). Neither is rerun.
- **Frozen design.** Git tags: `pre-minactivity` (before any threshold), `prereg-frozen` (the H1 design), `validation-protocol` (the validation run). A change after a tag is a dated deviation in `PREREGISTRATION.md`, never a silent edit. Dev cannot support a confirmatory claim (its contrast was seen before the rules were fixed).
- **Guards.** `scripts/threshold_sweep.py --window val|test`, `scripts/placebo_diagnostics.py --window test` and `scripts/build_denylist.py --window test` refuse to run without a go string, refuse a second logged run and refuse to overwrite. The strings are safeguards against accidents, not secrets: **do not use them without Walker's explicit go in the session.** Replays for verification use `--no-log`.
- **Logs.** `exploration_log.csv` (dev only), `validation_prep_log.csv`, `validation_run_log.csv`, `test_prep_log.csv`, `test_run_log.csv`; one row per test; never delete rows.
- **Verification.** Every new table or result has an independent verify script that recomputes it without the producing code; a verify script that cannot fail is not a verify script (each was shown to fail when its inputs were corrupted). Numbers in docs come only from scripts.
- **Ethics and safety** are in `CLAUDE.md` (no names, no seed addresses in git, no real-world identification, no real-time output).

## 5. What is next, in order
1. **H1 stage 1 is finished** (validation outcome: deficit, tier none, robust; locked test corroborates, D37). Nothing more is run for H1 stage 1: do not rerun the confirmatory runs. Remaining H1 work is writing: the report wording is fixed in `docs/H1_WORDING.md` (4b validation, 4c the three windows side by side), and the exploratory question of why the deficit exists (item 6). Gate G-H1: the H1 part is recorded as done, the RQ-a part is open.
2. **Week 2 board** (`docs/TASKS.md`), due dates there: G-KOL go recorded (D38, 9 Oct); W2-02 B0 (done as the RQ-a pair baseline, D40; Ninad to review) and W2-03 null model (to be reconciled with what H1 stage 1 now does: the matched-placebo design replaced a per-candidate permutation null for stage 1; wallet-level tests would only run inside passing anchors, and none pass, so W2-03 matters mostly for RQ-a and the B0 to B2 baselines; Walker to decide); G-KOL go recorded (D38); W2-10 terms-of-use review; W2-17 human-subjects confirmation with Prof. Singhal; W2-13 earlier leaderboard snapshots; W2-05 tempo check (needs the hours log).
3. **RQ-a (link recovery)**: the pair-feature and model specification is written (`docs/PAIR_FEATURES_SPEC.md`, D44; features implemented and verified, W2-34 done, D45; next B1 and B2 dev reads, E-028, W2-35); B0 first dev read done (D40); baselines A0, S0, AS0 done (D42, AS0 AUC 0.78 to 0.98); next B1 (graph heuristic), B2 (gradient boosting on pair features) and the held-out protocol (Ninad with Walker), which must beat the best of A0, S0, AS0 with a paired interval above zero, `MIN_WALLET_ACTIVITY` primary 5 with declared sensitivity 1 / 3 / 5 / 10 (D31), then a **separate locked-test protocol for RQ-a** (not covered by the H1 protocols). Specs: `docs/EVAL_SPEC.md`, `docs/PREREGISTRATION.md`.
4. **RQ-c** simulation; **stretch** (language-model comparison, collector checks S1, S2, S3, E1) only if weeks 1 to 6 are on time; the exploration agent (W2-21) is on hold.
5. **Report and presentation** (code freeze 20 Nov; every reported number must regenerate from a clean checkout, gate G-FREEZE).
6. Optional, exploratory and labelled as such: look for the cause of the H1 deficit (the anchor's own trade size, token type). It cannot change the confirmatory design.

## 6. Open decisions and known caveats
- **Open (Walker):** how to describe the deficit in the report (unexplained; see `docs/H1_WORDING.md`); whether to examine its cause (item 6); the RQ-a locked-test protocol.
- **Ninad:** approved the decisions per Walker (not independently documented by him); the review requested in `docs/NINAD_REVIEW_REQUEST.md` (bins and matching, halves design, pooled before-share) is recorded as done on Walker's word. Still pending from him: reviews of the deny-list, template filter and ablation script, G0 initials, seed-file sharing (W1-09).
- **Caveats:** the pre-registration is "procedurally blind" for dev (the dev contrast had been seen before thresholds were chosen); **correction (DEVIATIONS X-01, X-02): the validation window had also been inspected by exploratory tests on 7 Oct, so its H1 run is pre-registered and single-run but not blind; only the locked test was never inspected, and it is underpowered.** The unsampled anchors in each verify script rely on the SQL histogram (covered by recounts and cell-level recomputation). `results/` of the early exploratory tests (7 to 9 Oct) use older definitions and are labelled in their ledger entries. The locked-test window is short and in a regime shift (the $LIBRA collapse); the pool-fit instability there is unexplained, and its result is grid-dependent with wide intervals (49 seed anchors).

## 7. Glossary (the terms in the results)
- **Anchor**: a seed (KOL) wallet with >= 20 tokens first bought in the window, >= e events and crowd > 0; **placebo anchor**: an ordinary wallet with the same eligibility, matched on tokens, events and entry rank (crowd as a robustness arm).
- **Event**: (anchor, token) where the anchor first bought, was not the first buyer and spent >= 1 SOL. **Recurrer** of an anchor: a candidate wallet that entered the token strictly before the anchor on at least m of its events. **Crowd**: mean number of earlier buyers per event.
- **Size-adjusted residual** (primary statistic): log(recurrers + 0.5) minus its value predicted from the anchor's events and crowd by a regression fitted on non-seed anchors of the same window; the statistic compares a seed anchor's residual with its placebos'. 0 = no difference at equal size; negative = fewer recurrers.
- **Class and tier** (fixed in the run protocols): excess / deficit / equivalent within 25% / inconclusive; tier strong / partial / none; robust = all 18 grid cells in one class.
- **MDE**: minimum detectable effect from the placebo-vs-placebo null contrast (80% power, 5% two-sided), as a ratio; equivalence claims need it <= 1.25.

## 8. How to check the state yourself
```
git pull --rebase && pytest                                   # 65 tests
python -m wallet_linking.ledger recent 5 ; python -m wallet_linking.ledger claims
python scripts/verify_sweep.py                                # dev; add --window val for the confirmatory run
python scripts/verify_placebo_diagnostics.py --window val     # also dev, test
python scripts/verify_gap_diagnostics.py ; python scripts/verify_specificity_2b.py
```
The verify scripts read git-ignored intermediates in `data/derived/` that the producing scripts write (see each script's docstring); on a fresh machine rebuild the data first (`docs/GETTING_STARTED.md`). Do **not** rerun the confirmatory runs to "refresh" files.

## 9. Where things live
`CLAUDE.md` rules and reuse map · `docs/STATUS.md` this file · `docs/TASKS.md` board · `docs/PHASES.md` gates and decisions D1 to D36 · `docs/PREREGISTRATION.md` the frozen design, amendments and outcome paragraphs · `docs/EVAL_SPEC.md` evaluation design · `docs/VALIDATION_RUN_PROTOCOL.md` (done) and `docs/LOCKED_TEST_RUN_PROTOCOL.md` (approved, tagged, not run) · `docs/H1_WORDING.md` how outcomes are worded · `docs/ledger/entries/` what happened, per piece of work · `results/README.md` index of results · `docs/proposal/` the submitted proposals · `docs/TEAM_BRIEF.pdf` the two-page overview for the team (refreshed 9 Oct, end of day; regenerate with the generator in Walker's temp folder `team_brief/build.js` if it goes stale).
