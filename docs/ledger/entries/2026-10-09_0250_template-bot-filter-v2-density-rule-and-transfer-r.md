# Template-bot filter v2 (density rule) and transfer retest

- **When:** 2026-10-09 02:50
- **Who:** Walker + agent
- **Task:** W2-08
- **Commits:** (none yet)

## What changed
- Rule v2 added to `src/wallet_linking/parse/templates.py` (`kth_unlinked_distance`, `density_flag`); `scripts/build_template_filter.py` now defaults to v2 (`--rule v1` reproduces the failed
  v1, see the earlier W2-08 entry, which I did not edit). Four new tests (9 in `tests/test_templates.py`). New results: `results/template_filter_v2_summary.md`,
  `results/pseudopair_transfer_templates.md`. The transfer script runs the retest with `--denylist --templates`.
- Rule v2, fixed before any result (human approved building it): score = distance to the 10th nearest UNLINKED neighbour, averaged over the two half profiles; the densest 10% of
  wallets are flagged. 5% and 20% and K = 5, 20 are sensitivities only. Not chosen from any AUC.

## How it was verified
- `pytest`: 52 pass. K-th distance checked by hand on a line (one hand value was wrong, the code was right); linked neighbours skipped; exactly the densest share flagged and a planted clone group found; ties by position.
- Flagged share is exactly 10.0% by construction (1,502 of 15,011 development, 1,481 of 14,806 validation). Stable under K: 85 to 91% of the used set is kept at K = 5 and K = 20.
- The retest reused the verified deny-list and the (already independently checked) edge labels. The density scores themselves were not recomputed by a second implementation.

## State left behind
- Flag share rises with activity: 5% (40 to 79 tokens), 17% (80 to 199), 26 to 31% (200+). Slightly more edge-linked wallets are flagged (11 to 14%) than unlinked ones (9 to 10%).
- Transfer test, deny-list plus template filter (13,325 wallets), AUC vs co-trader pairs, with deny-list only in brackets: funder 0.921 [0.940] on 622 pairs [985]; transfer 0.798 [0.805] on 1,146 [1,540];
  bundle 0.783 [0.771] on 795 [1,017]; swap not evaluated (10 pairs). Intervals: funder 0.895 to 0.948, transfer 0.769 to 0.876, bundle 0.730 to 0.821.
- Reading: removing the 10% most template-like wallets barely changes the result, so a commodity-template explanation is not what drives the AUC. Caveats: the filter only
  removes style shared with UNLINKED wallets; one operator's own script, or a distinctive public bot, stays in; the filter removed 37% of funder pairs, so funder is now evaluated on fewer, less templated clusters.

## Handoff: next steps for whoever picks this up
- Ninad: review `parse/templates.py` and the deny-list together (W2-01, W2-08); decide whether the swap tier is dropped or redefined (D17).
- Feature ablation: which of spend, entry timing, delay, holding, ROI, hour of day carries the transfer?
- Run the whole chain (deny-list, template filter, transfer test) once on the locked test under the protocol; fold into configuration C of the held-out-signal protocol.
- Second training seed to show model variance.

## Do not redo
- Do not rerun v1 expecting a different answer. Do not choose the share (10%) from the AUC.

## Open questions
- Is the signal "same operator's style" (what we want to measure) or "same public bot"? The filter only addresses the second where the bot has many unlinked users.
