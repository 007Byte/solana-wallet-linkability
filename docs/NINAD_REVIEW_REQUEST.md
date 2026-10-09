# Review request for Ninad (message drafted for Walker to send; Walker reports that Ninad approved the decisions, D31; kept for the record. Written before the validation run: the confirmatory runs are done since, see `docs/STATUS.md`)

Ninad, before the validation window is opened I need your review of the design, not of the code. Everything is frozen at the git tag `prereg-frozen` (commit c2d3fdb on `main`); the tag `pre-minactivity` marks the state before any threshold was touched.

**What to read, in this order**
1. `docs/PREREGISTRATION.md`: "Pre-run rules for the H1 parameters" (D28), then "Amendment A" (D29) with the two disclosed outcome paragraphs and the gap diagnostics (D30). The sole primary statistic is the placebo-fitted size-adjusted residual; Delta = log 1.25; equivalence curve.
2. `results/placebo_diagnostics.md`, `results/threshold_sweep.md`, `results/placebo_scaling.md`, `results/gap_diagnostics.md`, `results/specificity_2b.md`.
3. `docs/H1_WORDING.md` (draft wording of the outcomes).

**What I would like you to look at, in this order of importance**
1. **Bins and matching.** Are tokens decile x events decile x entry-rank quintile (and crowd quintile as the robustness arm) the right counterfactual for a KOL anchor? On the development window, at equal size, KOL anchors have about 17% FEWER recurrers than matched placebos (adjusted -0.181, interval -0.251 to -0.113; same sign in every cell of the grid). Entry timing and the log-linear form do not explain it. What does matching leave uncontrolled, in your view?
2. **Halves design (stage 2b).** Does "first half defines the group, second half measures its before-share on own, other-KOL and placebo anchors" test what RQ-b claims?
3. **Pooled before-share.** Is pooling before / (before + after) across anchors with different event counts valid?

**One question:** would you have designed the counterfactual this way? Not whether the code is right (the verify scripts check the code against its own specification; they cannot say whether the specification is right).

If bins or matching should change, it has to happen as a pre-registered amendment before the validation window opens, so please answer before we run validation. Also still to initial: gate G0 and the two spec files.
