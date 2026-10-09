# Real-data lookahead audit passes on dev and val (G1)

- **When:** 2026-10-09 16:08
- **Who:** Walker + agent
- **Task:** W2-11 (also W2-16 and W2-18 closed on Walker's word: the proposal is complete and is not to be touched)
- **Commits:** this session; not pushed

## What changed
- `scripts/lookahead_audit_real.py` + `results/lookahead_audit_real.md`: audit of the real point-in-time edge builders (`signals.edges.build_window_edges`: swap, transfer, bundle, funder) on the dev and val windows. Clean = real pre-migration trades with every row after the cutoff removed; dirty = the full real data (which contains the later months) plus injected future rows built to create links if a builder peeked (2,000 swap and 2,000 transfer rows pairing random in-window wallets, 500 existing wallets placed into real bundle signatures after the cutoff, 500 brand-new wallets first seen after the cutoff sharing signers in an appended `first_sig_signer` copy). Compared as wallet-string pairs (ids shift when wallets are added).
- `docs/TASKS.md` (W2-11, W2-16, W2-18 done), `docs/PHASES.md` (G1 status; P1 status line), `docs/LEDGER.md` snapshot, `CLAUDE.md` map.

## How it was verified
- Result: PASS on both windows. Dev (17,622,762 of 30,833,764 real rows lie after the cutoff): clean and dirty give identical edges, swap 99,011, transfer 732,646, bundle 327,587, funder 2,463,611, 0 differences in either direction. Val: swap 126,455, transfer 621,619, bundle 375,409, funder 5,097,146, 0 differences.
- Positive control: a builder that ignores the cutoff differs between the same two datasets for every signal (dev: 152,434 / 768,200 / 478,320 / 3,338,883 pairs only in dirty; val: 34,291 / 172,015 / 108,819 / 628,413), so the audit has power.
- Runtime about 1 minute per window.

## NOT verified / what this does not cover
- The PnL and entry-order tables are built from all data and filtered downstream by window; they are covered by `verify_pnl.py` and the per-window filters in the RQ-b scripts, not by this audit. The deny-list, the template filter and the RQ-b scripts are not audited here.
- The audit tests the builders, not the timestamps in MELT itself.
- The peeking control mixes real future data and the injected rows, so it shows power overall, not per injection type.
- The locked test window was not run (no later data to audit against).

## State left behind
- G1 now passes on real data (dev, val). Claims empty.

## Handoff
- Next on the Week 2 board: G-KOL go decision (criterion met; needs Walker's go recorded in `PHASES.md`), null model (W2-03) and B0 (W2-02) with Ninad, W2-10 terms-of-use review, W2-17 human-subjects confirmation, W2-13 earlier snapshots, W2-05 tempo check.
- H1 line: validation-window preparation (placebo-only diagnostics, coefficient refit, minimum detectable effect, no KOL contrast) before any confirmatory run.

## Do not redo
- No need to rerun the audit unless a builder in `signals/edges.py` changes.
