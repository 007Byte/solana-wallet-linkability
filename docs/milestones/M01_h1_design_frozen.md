# M1: H1 design pre-registered and frozen

- **Status (20 Oct 2026):** **Done** (tags)
- **Serves:** H1. **Due:** 9 Oct.

> A milestone file holds everything about its milestone: purpose, work, results, findings, limits, open items. While the milestone is open, update THIS file (plus the experiment register and, if needed, the deviation log); at close-out follow the checklist in `docs/milestones/README.md`. Created 20 Oct 2026 (D60) from the long STATUS and ROADMAP text, which are kept verbatim in `docs/archive/`.

## Purpose, exit criteria and status (from the roadmap)

- **Proves:** that the confirmatory H1 analysis could not be tuned to its outcome: parameters, statistic, decision rules and wording were written and tagged first.
- **Exit:** `PREREGISTRATION.md` rules and Amendment A, tag `prereg-frozen`, disclosure of errors found on the way (X-04 to X-11).
- **Evidence:** E-014, E-015. **Limitation:** dev contrast had been seen (X-09); validation had been inspected by exploratory tests (X-01).

## Results register rows

| What | Window | Status | Number | Verified by |
|---|---|---|---|---|
| Null contrast and MDE | dev, val, test | A / P | unbiased; false-positive rate 2% to 10%; MDE 1.13 (dev), 1.154 (val), **1.325 (test: above the margin)** | `verify_placebo_diagnostics.py` |

## Work done, in order, with decisions (from the status log of 20 Oct)

2. **H1 measurement design (D25 to D31).** A threshold sweep and an exploration log (every dev-window test is logged; its count is the correction family), then placebo-matched anchors (matched on tokens, events and entry rank), a stage 2b specificity design, and **pre-registered rules written before any threshold was chosen** (D28): MIN_ACTIVITY split, parameters chosen from placebo-only diagnostics (primary e = 15 events per anchor, m = 5 events per recurrer; declared grid e in {10, 15, 20}, m in {4, 5, 6}), canonical bins, seeded bootstrap, equivalence margin Delta = log 1.25. Amendment A (D29): the **sole primary statistic is a placebo-fitted size-adjusted residual** (per-slot rate and raw count are secondaries). Frozen in git tags `pre-minactivity` and `prereg-frozen`.

3. **Errors found and corrected, in the open.** The first sweep divided by the arithmetic mean of the placebos (biased negative under the null); the first size-balance table had the same bias; seven pool anchors with no earlier buyer inflated the null variance; `pd.qcut` and the rank rule disagreed at bin edges. All are disclosed in `PREREGISTRATION.md`; superseded numbers are marked.

4. **Gap diagnostics (D30).** On dev, seed anchors had about 17% fewer recurrers than size-matched placebos. Entry timing and the log-linear form do not explain it (cause open).

## Open items

See `docs/STATUS.md` (open decisions) and `docs/TASKS.md`.
