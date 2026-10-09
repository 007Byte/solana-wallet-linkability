# Event-matched placebos and stage 2b specificity: no KOL-specific group on dev

- **When:** 2026-10-09 14:42
- **Who:** Walker + agent
- **Task:** W2-22
- **Commits:** (this session; not pushed)

## What changed
- Walker approved W2-22 and asked for placebos matched on events (D27). `docs/EVAL_SPEC.md` 8.1a now defines, before the runs: event-matched stage 1 placebos, stage 2b specificity (halves design), and the size-only baseline for B2 (definition only; built with B2).
- `scripts/threshold_sweep.py`: the "strict" level became "events" (tokens decile x events decile x entry-rank quintile); "loose" (tokens only) stays as a sensitivity row. Rerun: `results/threshold_sweep.md`.
- `scripts/specificity_2b.py` (new): for each KOL anchor, the recurrer group from its first-half events (time order), measured on second-half events of its own, of the other KOLs and of its matched placebos. Output `results/specificity_2b.md`.

## How it was verified
- `pytest`: 56 passed. Sweep and specificity are deterministic (fixed seeds, sorted anchors); the sweep was rerun twice identically earlier, the specificity script run once.
- Event-matched sweep (T = 20, 71 KOL anchors): events median 77 vs 65 (log-ratio +0.01, CI -0.12 to +0.13, so the size effect is controlled); recurrer log-ratio -0.04 (m = 3) to -0.45 (m = 20), intervals include zero up to m = 6 and fall below zero from m = 8. KOL anchors do NOT have more recurrers than size-matched placebos.
- Stage 2b (70 KOL anchors, 280 placebo anchors): own before-share 0.63 (m = 3), 0.67 (m = 5), 0.74 (m = 10); other KOLs 0.62, 0.65, 0.70; placebos 0.62, 0.66, 0.71. Own minus other KOLs +0.015, +0.022, +0.042 (only the last interval, +0.005 to +0.078, excludes 0); own minus placebo +0.015, +0.015, +0.030 (all include 0). Group overlap (Jaccard) KOL-KOL 0.11 to 0.19, KOL-placebo 0.14 to 0.26.
- NOT verified: no independent recomputation of either script (no verify script yet); the halves design and the pooled before-share are my choices (written into the spec before running, not reviewed by Ninad); placebo and KOL anchors share tokens, so intervals are optimistic.

## State left behind
- Reading on the development window: the recurring early wallets are a general early-buyer pool; their earliness is nearly the same before any anchor, KOL or not, so there is no sign of a KOL-specific group. This is consistent with the earlier exploratory test and the sweep; it is a development-window result, not confirmatory.
- Log: 363 tests in `results/exploration_log.csv`. Validation and the locked test were not touched. Claim removed.
- The "H1 is the protected result" framing needs a conversation: on dev, H1 is looking null. A well-measured null is still the project's outcome, but the proposal's wording should allow it (D21 tiers do: strong, partial, none).

## Handoff: next steps for whoever picks this up
- Walker: MIN_ACTIVITY; decide whether the sweep and stage 2b settings (m, T) are enough to write the validation thresholds into `PREREGISTRATION.md` item 6.
- Verify scripts for the sweep and stage 2b (independent recomputation from raw trades for a few anchors).
- Possible next step: stage 3 lead time only if a group survives; on dev none does, so do not run it unless Walker asks.
- W2-21 stays on hold.

## Do not redo
- Do not rerun these scripts casually: each run adds to the correction family (64+ and 3 rows).
- Do not quote dev cells as confirmatory.

## Open questions
- Should placebo matching also include crowd (how many wallets were before the anchor)? Event matching removed the size effect, but crowd is not matched.
