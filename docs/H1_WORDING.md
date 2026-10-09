# H1 outcome wording (DRAFT for review, 9 Oct; nothing in it is a result)

Status: wording for the report, the slides and `PREREGISTRATION.md`, written before any validation run. The numbers it refers to are the pre-declared rules
(`PREREGISTRATION.md`, "Pre-run rules", decision D28) and the development-window calibration (`results/placebo_diagnostics.md`). It is for Walker and the reviewer to change.

## 1. What the project may claim, by outcome (all on the validation window, then the locked test once)

Delta = log 1.25 (declared in advance): "25% more recurrers than matched placebos". Statistic = per-slot rate (primary) and raw count (secondary); matching = events arm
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

## 4. Development-window dry run (exploratory; not a claim; `results/threshold_sweep.md`)
- Primary cell (e = 15, m = 5, events arm): per-slot -0.187 (-0.267, -0.116); raw count -0.010 (-0.125, +0.112). Across the grid, per-slot is -0.14 to -0.25 with every interval below 0; raw is -0.11 to +0.04 with
  every interval including 0 (the lowest upper end is +0.009 at e = 20, m = 6). Crowd arm agrees in sign and size (per-slot -0.176 at the primary cell).
- The two statistics diverge, which rule 3 says is itself a finding. Placebo-only scaling (`results/placebo_scaling.md`) shows why they can: recurrers scale superlinearly with events (slope 1.38) and sublinearly with crowd (0.76), so the
  per-slot rate does not remove size in proportion and responds differently from the raw count to the small residual size excess of KOL anchors (events +0.06, crowd +0.12 within their cells). A size-adjusted statistic fitted on
  placebos only would separate these; it is not pre-registered and would be a decision for Walker before the validation run.
- Calibration: the placebo-vs-placebo null contrast is centred on 0 and its bootstrap interval excludes 0 in 4% to 8% of draws; the minimum detectable effect is 1.14 (largest in the grid 1.16), below Delta = 1.25.
- What the dry run does support saying (as a development-window observation only): no cell shows KOL anchors with MORE recurrers than matched placebos; the upper ends of the intervals are below +Delta in every events-arm cell.

## 5. Open points for the reviewer
1. Is Delta = 25% the right margin? (Declared before MDE was computed; changing it now would be post hoc and must be logged as a deviation.)
2. Pre-register a placebo-fitted size-adjusted statistic as primary, secondary, or not at all?
3. Should the two-sided equivalence band be reported alongside the one-sided "above Delta ruled out" claim?
