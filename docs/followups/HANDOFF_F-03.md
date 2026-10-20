# Handoff: F-03 crowd turnover among earlier buyers (branch `explore/h1-followups`, 10 Oct 2026)

Provisional ID; the final `E-` number is assigned on `main` at integration. Full record: `docs/followups/FOLLOWUP_REGISTER.md` F-03; deviations FX-03,
FX-04, FX-05 (FX-05 also concerns the F-01 and F-02 verifiers).

## What changed
- New `scripts/followup_turnover.py` (frozen anchors, candidates and placebo sets via the F-01/F-02 helpers; point-in-time prior-token counts with
  `rank()` over each wallet's first-buy keys; burn-in; `--gate-only`; buffered log rows) and `scripts/verify_followup_turnover.py` (`--corrupt`).
- All three follow-up verifiers now print seed anchors as `KOL_nnn` (FX-05); they were rerun and pass (201, 123, 59).
- New `followup_results/followup_turnover.md`; 19 rows added to `followup_results/followup_log.csv` (160 in total). Git-ignored:
  `data/derived/followup_f03_*.parquet`, spill folder `data/tmp/followup_f03/`.
- No existing script, result file or shared document was modified.

## Commands run
```
.venv/Scripts/python scripts/followup_turnover.py --gate-only                 # plain H1 through this code: -0.1807 (-0.2505, -0.1128), PASS
.venv/Scripts/python scripts/followup_turnover.py                             # stopped twice on reserved words before any number (FX-03)
.venv/Scripts/python scripts/followup_turnover.py --no-log --out <scratch>    # dry run, exit 0; report not read, deleted
.venv/Scripts/python scripts/followup_turnover.py                             # logged run at 379e08a
.venv/Scripts/python scripts/verify_followup_turnover.py                      # ALL CHECKS PASSED (59)
.venv/Scripts/python scripts/verify_followup_turnover.py --corrupt            # fails, exit 1 (after FX-04)
.venv/Scripts/python -m pytest -q                                             # 87 passed
```

## Numbers (dev, exploratory; multiplicity denominator 160; no significance claim)
- Deciding (e = 15, events arm, first-time share, time-adjusted residual, burn-in from 16 Dec 2024): -0.0115 (-0.0168, -0.0062): **lower turnover**
  (small: inside the 2-point margin). Means: first-time share 0.093 seed, 0.108 pool.
- All six sensitivity checks below 0 (-0.0078 to -0.0162).
- H1 residual with turnover and day covariates: -0.2143 (-0.2835, -0.1492) against -0.1801 on the same anchors; paired difference -0.0342 (-0.0493, -0.0186).

## What was not verified
- PnL table and deny-list (own verify scripts on main). Event-by-event recount covers 20 sampled anchors (258,782 slots); for the others only errors
  that move a 4-decimal logged value are detectable (FX-04; applies to the F-01 and F-02 verifiers too).

## What the main register entry should say
"E-0xx (exploratory, dev; branch F-03). Crowd turnover: the wallets that buy before seed anchors are slightly less often first-time wallets than those
before matched placebos (time-adjusted difference -0.0115, -0.0168 to -0.0062; first-time share 9.3% against 10.8%), robust to the definition, the
burn-in, the crowd arm and e. A more transient crowd predicts fewer recurrers among ordinary anchors, so adding turnover to the H1 fit deepens the
deficit (-0.180 to -0.214). Dilution does not explain the deficit. Point-in-time; 'first-time' means first in MELT's pre-migration data; not
confirmatory; does not change the H1 outcome."
Deviations FX-03 (reserved words, nothing logged), FX-04 (corruption test below the log's resolution) and FX-05 (seed-anchor prefixes in verifier
console output, no tracked file affected) become `X-` rows.
Suggested `docs/H1_WORDING.md` addition (exploratory, with F-01 and F-02): "On the development window the shortfall is not explained by rotation among
signal-linked wallets, by a general shortage of repeat wallets (followers are at the placebo level), or by a more transient earlier crowd (it is
slightly less transient); its cause is not established."
