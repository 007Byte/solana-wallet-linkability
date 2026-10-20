# M0: Foundations: data layer, windows, point-in-time builders, lookahead audit

- **Status (20 Oct 2026):** **Done** (G1 passes on real data)
- **Serves:** all. **Due:** 11 Oct.

> A milestone file holds everything about its milestone: purpose, work, results, findings, limits, open items. While the milestone is open, update THIS file (plus the experiment register and, if needed, the deviation log); at close-out follow the checklist in `docs/milestones/README.md`. Created 20 Oct 2026 (D60) from the long STATUS and ROADMAP text, which are kept verbatim in `docs/archive/`.

## Purpose, exit criteria and status (from the roadmap)

- **Proves:** the data layer is correct (19 integrity checks, PnL conservation, edges justified by raw rows) and no feature or edge can see the future.
- **Entry:** MELT downloaded. **Exit:** Parquet tables, PnL and edge tables, windows, G1 on synthetic and on real data (dev, val; with a peeking control that differs), verify scripts for each table.
- **Evidence:** E-001, E-019. **Owner:** Walker + agent (Ninad to review). **Risk:** a hidden look-ahead path in downstream scripts not covered by the audit (the audit covers the edge builders; the RQ-b scripts apply window filters and are verified separately).

## Results register rows

| What | Window | Status | Number | Verified by |
|---|---|---|---|---|
| Lookahead audit of the edge builders on real data (gate G1) | dev, val | A | PASS, peeking control differs | script has its own control |
| Deny-list v1 | dev, val, test | prep | 518 accounts in val; swap tier collapses (748 pairs to 10): labelled case (D24) | `verify_denylist.py` |

## Work done, in order, with decisions (from the status log of 20 Oct)

1. **Foundations and RQ-a proxies** (before this session's H1 work; Walker + agent): data validated, PnL and edge tables built and verified, evaluation windows, KOL seed lists (175 wallets, 142 in MELT, kept out of git), the pseudo-pair linkability and transfer tests, the deny-list v1 (D17) and template filter v2, feature ablation (trade size carries most of the behaviour-only signal), an exploratory KOL-anchored test (no support for H1).

5. **Gate G1 on real data (W2-11).** The lookahead audit of the edge builders passes on dev and val with a peeking control that differs.

## Open items

See `docs/STATUS.md` (open decisions) and `docs/TASKS.md`.
