# M2 and M3: H1 stage 1, confirmatory runs (validation, then locked test, once each)

- **Status (20 Oct 2026):** **Done** (tier none, deficit)
- **Serves:** H1. **Due:** 9 Oct.

> A milestone file holds everything about its milestone: purpose, work, results, findings, limits, open items. While the milestone is open, update THIS file (plus the experiment register and, if needed, the deviation log); at close-out follow the checklist in `docs/milestones/README.md`. Created 20 Oct 2026 (D60) from the long STATUS and ROADMAP text, which are kept verbatim in `docs/archive/`.

## Purpose, exit criteria and status (from the roadmap)

- **Test:** H1 (do seed anchors have more recurrers than matched placebos at equal size?). **Result:** no support on any window; at the primary cell a deficit: dev -0.181, validation -0.193 (-0.265, -0.125), locked test -0.230 (-0.421, -0.056; 49 seed anchors); excess above 25% ruled out on validation (MDE 1.154); equivalence within 25% not met.
- **Exit:** run protocols approved and tagged, one logged run each, verified, results indexed; gate G-H1 (H1 part).
- **Evidence:** E-020 to E-023. **Interpretation rule:** `docs/H1_WORDING.md`; windows reported side by side, no pooling.

## Results register rows

| What | Window | Status | Number | Verified by |
|---|---|---|---|---|
| **H1 stage 1, primary cell** (size-adjusted recurrers, seed anchors vs matched placebos) | **validation** | **C** | **-0.193 (95% -0.265 to -0.125)**: about 18% fewer recurrers at equal size; class **deficit**, tier **none**, **robust** (all 18 grid cells deficit); excess above 25% ruled out (MDE 1.154); two-sided 25% equivalence not met | `verify_sweep.py --window val` |
| **Locked test, same cell** (a regime-shift stress test, once) | locked test | **C** | **-0.230 (-0.421 to -0.056)**, 49 seed anchors; class deficit, tier none, **grid-dependent** (14 of 18 cells deficit, the four m = 4 cells not distinguishable); equivalence not allowed (MDE 1.325); pool fit flagged in every cell | `verify_sweep.py --window test` |
| Same cell on dev | development | E | -0.181 (-0.251 to -0.113), same class | `verify_sweep.py` |
| Secondaries on validation | validation | C (descriptive) | per-slot -0.276; raw count -0.029 (-0.148 to +0.082, would classify as equivalent within 25% alone); crowd arm -0.177 | same |
| Pool-fit stability (log recurrers on events and crowd) | val, test vs dev | P | validation stable (max change 0.08); **test flagged in every cell** (b_crowd 0.25 to 0.62 vs 0.72 to 0.80 on development; validation 0.66 to 0.76, primary cell 0.69) | same |
| Seed anchors eligible (primary cell) | dev / val / test | P | 70 / 83 / **49 (underpowered)** | same |
| Entry timing and functional form as causes of the gap | dev | E | do not explain it (timing predicts -0.001 of -0.181; quadratic fit -0.184) | `verify_gap_diagnostics.py` |
| Stage 2b specificity (is the recurring group KOL-specific?) | dev | E | group is as early before placebo anchors as before its own anchor; no KOL-specific group | `verify_specificity_2b.py` |

## Work done, in order, with decisions (from the status log of 20 Oct)

6. **Validation-window preparation (D32)**, placebo-only, then the **single confirmatory validation run (D33, D34)** under a protocol written, approved and tagged first (`validation-protocol`): see section 3.

7. **Locked-test preparation (D35)**, placebo-only (test deny-list built once), then the **locked-test run protocol (D36)**, approved and tagged `locked-test-protocol`, and the **single locked-test run (D37)**: primary cell deficit -0.230 (-0.421, -0.056), 49 seed anchors, tier none, grid-dependent; corroborates the validation outcome (section 3).

## Open items

See `docs/STATUS.md` (open decisions) and `docs/TASKS.md`.
