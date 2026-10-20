# Handoff: F-05 planted-effect check (branch `explore/h1-followups`, 20 Oct 2026)

Provisional ID; the final `E-` number is assigned on `main` at integration. Full record: `docs/followups/FOLLOWUP_REGISTER.md` F-05. No deviation recorded (a `--no-log` dry run of the same code preceded the verifier; nothing changed after it).
Done by the main session (the second session lost its memory after F-03).

## What changed
- New `scripts/followup_planted_effect.py` (pseudo-seed draws of the frozen null contrast, interventions A plant, B plant behind rotating addresses, C rotate the existing crowd, per-draw bootstrap) and `scripts/verify_followup_planted_effect.py` (candidate-level rebuild, `--corrupt`).
- New `followup_results/followup_planted_effect.md`; 33 rows appended to `followup_results/followup_log.csv`. Git-ignored: `data/derived/followup_f05_draws.parquet`.
- No existing script, result file or shared document was modified.

## Commands run
```
.venv/Scripts/python scripts/followup_planted_effect.py                # gate PASS, logged
.venv/Scripts/python scripts/verify_followup_planted_effect.py         # ALL CHECKS PASSED
.venv/Scripts/python scripts/verify_followup_planted_effect.py --corrupt   # 2 failures, exit 1
```

## Numbers (dev, exploratory)
- Gate: no intervention mean +0.0018, SD 0.0420 = logged null contrast. Median pseudo-seed R5 = 158, crowd 155.2.
- A: G = 20 planted recurrers (s = 0.4) seen in 94% of draws (mean D +0.144); G = 12: 66%; G = 5: 21%; s = 0.8: not detectable within G = 20 (61%).
- B: R5 unchanged, detected excess at most 1%; deficit -0.126 (71% of draws) at 16 extra early slots per event.
- C: rotating 10% of early slots gives -0.151; 25%: -0.421; 50%: -1.045 (measured deficit -0.181).

## What the main register entry should say
The H1 null excludes large recurring groups (about 20 wallets) and says nothing about small ones; a count of addresses is blind to rotating insiders and falls with address churn, so a deficit of the measured size is compatible with modest rotation of the already-early crowd. Not evidence that rotation occurs. Class E, dev only, placebo anchors only.

## Not verified
The saved pool and histogram (`scripts/verify_placebo_diagnostics.py` covers them). The independence assumption of the planted wallets.
