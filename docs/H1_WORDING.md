# H1 outcome wording (9 Oct; sections 1 to 3 were written before any validation run; sections 4b and 4c apply the protocol to the confirmatory results, which are in `results/validation_run.md` and `results/locked_test_run.md`)

Status: wording for the report, the slides and `PREREGISTRATION.md`. The numbers it refers to are the pre-declared rules
(`PREREGISTRATION.md`, "Pre-run rules", decision D28) and the development-window calibration (`results/placebo_diagnostics.md`). It is for Walker and the reviewer to change.

## 1. What the project may claim, by outcome (all on the validation window, then the locked test once)

Delta = log 1.25 (declared in advance): "25% more recurrers than matched placebos". Statistic = size-adjusted residual (sole primary, Amendment A) with per-slot rate and raw count as secondaries reported regardless; matching = events arm
(primary) and crowd arm (robustness); grid = e in {10, 15, 20}, m in {4, 5, 6}. A claim needs the grid and both arms to agree; if they disagree, the disagreement is reported as the finding.

- **Supported (strong or partial, by the D21 tiers).** "For the KOL anchors in this window, entering before the KOL occurs more often than for matched placebos: the recurrer
  rate exceeds the placebo rate by [x] (95% interval [..]), across the declared grid." Scope sentence below.
- **Equivalence (a null that can be stated).** Only if (i) the minimum detectable effect for this window, computed from placebo-only data and this window's anchor count BEFORE
  the contrast is computed, is at most Delta, and (ii) the 95% interval of the mean log-ratio lies inside (-Delta, +Delta) across the grid and both arms:
  "Excess recurrence above 25% is ruled out for KOL anchors, under this bin definition, these anchor rules, this statistic and this window."
  If only the upper end is inside (the interval lies below +Delta but reaches below -Delta), state exactly that: "excess above 25% is ruled out; the data also point to FEWER recurrers than matched placebos", and explain it (section 4).
- **Inconclusive.** If the minimum detectable effect exceeds Delta, or the interval straddles Delta, or the grid disagrees: "the design could not rule out an effect of 25%". No claim of no effect.
Never: "KOLs do not coordinate", "there is no group", "wallets cannot be linked".

## 2. Scope sentence (attach to every statement)
"Under [bin definition: tokens decile x events decile x entry-rank quintile (x crowd quintile)], anchors with at least 20 tokens and e events in the window, recurrers defined as wallets
that entered before the anchor on at least m events, recurrers per earlier-buyer slot (or raw count), documented KOLs from the archived leaderboard snapshots dated [..], window [..]."

## 3. As a privacy finding (the framing the project rests on)
If behavioural early-entry co-movement does not separate documented KOLs from matched ordinary wallets, then early-entry recurrence is a weaker linkage signal than commercial wallet-tracking tools
suggest, and what an observer can infer from public behaviour alone is correspondingly limited at this granularity. State it as a bound on this signal, with the interval, not as safety: other signals (funding, transfers,
bundles, size and timing fingerprints; RQ-a) are measured separately and some are strong (`results/pseudopair_transfer*.md`). A null on H1 is a statement about one signal.

## 4. Development-window dry run (exploratory; the dev window can no longer support a confirmatory claim; `results/threshold_sweep.md`)
- Primary statistic since Amendment A (D29): the size-adjusted residual (placebo-fitted log-log regression on events and crowd, refit per window). Primary cell (e = 15, m = 5, events arm): -0.181 (-0.251, -0.113); crowd arm -0.182 (-0.241, -0.126);
  across the grid -0.115 to -0.218, every interval below 0. Secondaries: per-slot -0.187 (-0.267, -0.116); raw count -0.010 (-0.125, +0.112).
- **This is not a normalisation artefact.** The adjusted statistic gives the same sign and size as per-slot. Raw -0.010 = adjusted -0.181 + 1.38 x (events excess +0.059) + 0.76 x (crowd excess +0.12): KOL anchors are slightly larger than their bin-matched placebos
  and do not have more recurrers, so at equal size they have fewer. **Entry timing and functional form were examined and do not explain it** (D30, `results/gap_diagnostics.md`): KOL and placebo anchors enter at the same percentile of the buyer sequence (-0.002, -0.022 to +0.019), slightly earlier in token age
  (-0.21, -0.45 to +0.03); the timing imbalance predicts a gap of -0.001; a quadratic fit gives -0.184. The cause is open. Do not write "KOLs recur significantly less" until validation confirms it and a cause is examined; if confirmed, report it as an unexplained shortfall under this matching.
- Calibration (adjusted statistic): null contrast centred on 0, bootstrap false-positive rate 3% to 9%, minimum detectable effect 1.125 (largest in the grid 1.148), below Delta = 1.25.
- Equivalence curve at the primary cell: the interval lies below +log 1.25 ("excess above 25% ruled out" would hold) but rho_min = 1.285, so it does not lie inside the two-sided band at 25% (it does at 30%).
- The sweep and stage 2b (the recurring group is no earlier before its own anchor than before placebo anchors) share the same dev placebo data: two views of one window, not independent replications. The wording must not lean on their agreement; the claim rests on validation.

**Exposure note (9 Oct, DEVIATIONS X-01, X-02):** the validation window had been inspected by exploratory tests before the design was frozen, so the validation result is pre-registered and single-run but not blind; the locked test is the only never-inspected window. Any sentence about the validation result must carry this, and the headline claim is the agreement of the three windows.

## 4b. Validation outcome, worded by the protocol (9 Oct; applied mechanically)
"At equal size, KOL anchors have fewer recurrers than matched placebos (-0.193, 95% interval -0.265 to -0.125; about 18% fewer), at the primary cell and in all 18 events-arm and crowd-arm cells of the declared grid; excess recurrence above 25% is ruled out for this window (minimum detectable effect 1.154); the cause is not established." Scope sentence attached (section 2). H1 outcome tier: none. The raw count alone would classify as equivalent within 25%; that divergence is reported, not used to change the classification. Do not write "KOLs recur significantly less" without the qualifier, and never a statement about coordination or about wallets being unlinkable.

## 4c. Locked-test outcome and the windows side by side (9 Oct; protocol section 5)
Locked test, worded by the protocol: "In the locked test window (a regime-shift stress test), at equal size, seed anchors had fewer recurrers than matched placebos (-0.230, 95% interval -0.421 to -0.056), consistent with the development and validation windows; the window is underpowered (49 seed anchors, minimum detectable effect 1.325), the result is grid-dependent (14 of 18 grid cells deficit, the four m = 4 cells not distinguishable from no difference), equivalence cannot be claimed, and the pool fit differed from dev and validation in every cell." Tier none.

| Window | Role | Seed anchors | MDE | Primary cell (95% interval) | Class | Grid (18 cells) |
|---|---|---|---|---|---|---|
| Development (1 Dec to 15 Jan) | exploratory (contrast seen before rules were fixed) | 70 | 1.125 | -0.181 (-0.251, -0.113) | deficit | robust (18 deficit) |
| Validation (15 Jan to 14 Feb) | **confirmatory; the project's H1 outcome** | 83 | 1.154 | **-0.193 (-0.265, -0.125)** | deficit | robust (18 deficit) |
| Locked test (14 Feb to 2 Mar) | confirmatory stress test, once | 49 | 1.325 | -0.230 (-0.421, -0.056) | deficit | grid-dependent (14 deficit, 4 no difference) |

No pooled estimate or combined test is computed (design). The three windows agree in sign and class at the primary cell; the locked test cannot support equivalence and does not replace the validation outcome.

## 5. Open points for the reviewer
1. Delta = log 1.25 is kept; its basis is conventional and the equivalence curve is reported alongside (Amendment A). A different margin now would be post hoc and logged as a deviation.
2. (Done: size-adjusted statistic is the sole primary, Amendment A.) Is a negative result (fewer recurrers than size-matched placebos) to be reported as such if validation confirms it, with the cause left open?
3. Should the two-sided equivalence band be reported alongside the one-sided "above Delta ruled out" claim?

## 5. Exploratory follow-up sentences (added 20 Oct 2026, D61; development window; none changes the H1 outcome)
- "On the development window the shortfall is not explained by rotation among signal-linked wallets (E-037), by a general shortage of repeat wallets, since followers are at the placebo level (E-038), or by a more transient earlier crowd, which is slightly less transient (E-039); its cause is not established."
- "The frozen statistic detects a planted group of about 20 recurring wallets per KOL and cannot see wallets that rotate addresses; a deficit of the measured size is compatible with modest rotation of the already-early crowd (E-041, placebo anchors only). This is a statement about what the statistic can detect, not evidence that rotation occurs."
- Do not write that insider rings do not exist: the null excludes large recurring groups only.
