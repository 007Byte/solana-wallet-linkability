# M4: RQ-a baselines: naive, B0, activity-only, size-only, combined

- **Status (20 Oct 2026):** **Done** (dev, exploratory)
- **Serves:** H2. **Due:** 9 Oct.

> A milestone file holds everything about its milestone: purpose, work, results, findings, limits, open items. While the milestone is open, update THIS file (plus the experiment register and, if needed, the deviation log); at close-out follow the checklist in `docs/milestones/README.md`. Created 20 Oct 2026 (D60) from the long STATUS and ROADMAP text, which are kept verbatim in `docs/archive/`.

## Purpose, exit criteria and status (from the roadmap)

- **Proves:** the bar for any pair-linking model: label-free activity and size similarity separate signal-linked pairs from co-traders (AUC 0.78 to 0.91 for funder, transfer and bundle; swap, a labelled case only, reaches 0.98) and co-entry (B0) adds nothing beyond coverage.
- **Evidence:** E-024 to E-026. **Limitation:** dev only; proxy labels.

## Results register rows

| What | Window | Status | Number | Verified by |
|---|---|---|---|---|
| **Baselines A0, S0, AS0 first dev read** (RQ-a bars: similarity of activity, of trade size, of both; no fitted parameters) | development | E | AUC vs hard co-trader negatives, combined AS0: funder 0.909, transfer 0.812, bundle 0.781, swap case 0.977; AS0 minus B0 +0.19 to +0.39; recall at 1% FPR 0.15 to 0.33; stable across activity floors and the template filter. A proxy for common control (bot-heavy population), not proof | `verify_baselines_dev_read.py` |
| **B0 first dev read** (RQ-a baseline: early-buyer co-occurrence, no fitted parameters) | development | E | AUC vs hard co-trader negatives: funder 0.610, transfer 0.622, bundle 0.562, swap case 0.586; above the naive shared-token count for funder and bundle only; **activity level alone is much stronger (0.77 to 0.96)**; coverage 26% to 72% of positives; **among covered pairs B0 is at or below chance (0.25 to 0.47): the AUC is a coverage effect** | `verify_b0_dev_read.py` |
| RQ-a proxy: same-wallet matching among 3,000 candidates | dev train, val eval | E | 27.9% top-1 (chance 0.03%) | `verify_pseudopair_inputs.py` |
| RQ-a proxy: transfer to cross-wallet linked pairs (AUC) | val | E | funder 0.92, transfer 0.80, bundle 0.78 (after deny-list and template filter) | `verify_pseudopair_transfer.py` |

## Work done, in order, with decisions (from the status log of 20 Oct)

8. **G-KOL go recorded (D38)** and **RQ-a started with B0 (D39, D40)**: B0, the early-buyer co-occurrence baseline, has a first exploratory development read: weak (AUC 0.56 to 0.62 against hard co-trader negatives) and clearly below an activity-only score (0.77 to 0.96); a follow-up diagnostic shows its AUC comes from coverage (linked pairs more often share at least 3 tokens), not from co-entry: among pairs where B0 is defined it is at or below chance (0.25 to 0.47). The bar for the next baselines is activity-only and size-only (section 3).

9. **Baselines first (D41, D42):** the activity-only, size-only and combined baselines A0, S0, AS0 are written and read on the development window on the same pair sets as B0: the combined baseline reaches AUC 0.78 to 0.91 for funder, transfer and bundle (swap, a labelled case only, reaches 0.98) against hard co-trader negatives, far above B0 (0.56 to 0.62). They are the bar for B1 and B2.

## Open items

See `docs/STATUS.md` (open decisions) and `docs/TASKS.md`.
