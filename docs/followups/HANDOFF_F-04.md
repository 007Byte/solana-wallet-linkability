# Handoff: F-04 size-matched negatives for RQ-a (branch `explore/h1-followups`, 20 Oct 2026)

Provisional ID; the final `E-` number is assigned on `main` at integration. Full record: `docs/followups/FOLLOWUP_REGISTER.md` F-04; deviation FX-06 (a verifier check mis-specified, replaced, results unchanged).
Done by the main session (the second session lost its memory after F-03).

## What changed
- New `scripts/followup_size_matched.py` (size-matched negative sampler, fixed-grid out-of-fold B2, control arm, gates) and `scripts/verify_followup_size_matched.py` (`--corrupt`).
- New `followup_results/followup_size_matched.md`; 50 rows appended to `followup_results/followup_log.csv`. Git-ignored: `data/derived/followup_f04_{pairs,oof,wallets}.parquet`.
- No existing script, result file or shared document was modified.

## Commands run
```
.venv/Scripts/python scripts/followup_size_matched.py                  # three gates PASS, logged
.venv/Scripts/python scripts/verify_followup_size_matched.py           # ALL CHECKS PASSED (after FX-06)
.venv/Scripts/python scripts/verify_followup_size_matched.py --corrupt # 4 failures, exit 1
```

## Numbers (dev, exploratory)
- Size-gap KS 0.036 / 0.022 / 0.028 (funder, transfer, bundle); S0 AUC on matched negatives 0.514 / 0.489 / 0.506 (was 0.820 / 0.789 / 0.705).
- Configuration C, B2 minus best baseline, AUPRC, control then matched: funder +0.165 then +0.331; transfer +0.204 then +0.332; bundle +0.207 then +0.274. Outcome: survives in all three.
- B2 AUC matched (primary): funder 0.956 (0.966), transfer 0.917 (0.959), bundle 0.871 (0.871).

## What the main register entry should say
Matching the negatives to the positives on trade-size gap neutralises the size baseline and B2 keeps most of its discrimination, so its gain is not produced by similar median trade size; it rests on other behaviour features. The bigger AUPRC difference on the matched arm is mostly the baseline collapsing; transfer loses the most (AUC 0.959 to 0.917). Only median size matched; IQR and other size features free; development window; X-25 fold artefact. Class E.

## Not verified
The pair-feature code, the pool of negatives, the E-028 grid selection; a residual size signal in unmatched size features.
