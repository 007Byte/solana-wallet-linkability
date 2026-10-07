# Evaluation spec (DRAFT v0.1, needs agreement by Walker and Ninad: internal gate G0)

Implements section 5 of detailed plan v2 and section 4 of `docs/PLAN_v3.md`. Decision rules and thresholds live in
`docs/PREREGISTRATION.md`. If this spec and the code disagree, fix one of them before running anything.

## 1. What the result is allowed to say

> How consistently public on-chain behaviour recovers wallet groups that share funding, bundling, multi-wallet swaps
> or token transfers, on the linkable population, at stated evidence tiers, with measured false-positive rates, and what
> it costs an adversary to do so.

It is not: accuracy at identifying same-owner wallets (there is no ground truth); a statement about wallets outside the
linkable population (about 12% of wallets, bot-heavy); or any statement about a named person.

## 2. Data and windows

- Source: MELT pre-migration trades (30.8M rows) and the first hour after migration (187.7M rows), converted to Parquet.
  Data rules: `docs/DATA_NOTES.md` (row key, ordering, duplicated token, dust prices, transfers).
- Windows on **event time** (`src/wallet_linking/eval/splits.py`): dev 1 Dec-15 Jan, validation 15 Jan-14 Feb, locked test
  14 Feb-2 Mar (starts at the LIBRA collapse). A token launched in one window keeps trading in the next; later events belong
  to the later window.
- **Point-in-time rule:** every edge and feature for a window uses only events with `after_ts < timestamp <= until_ts`
  (`signals/edges.py`). The funder link is known once both wallets exist. `eval/lookahead_audit.py` must pass (gate G1).
- Reported caveats: migrated tokens only (99.7% of pre-migration tokens have post data); late-launched tokens are
  right-censored; MELT sees the bonding curve plus the first hour after migration only.

## 3. Evidence tiers and signals

| Tier | Signal | Definition |
|---|---|---|
| 1 | swap | wallets in one multi-wallet swap row (2-20 wallets) |
| 1 | transfer | wallets in one token-transfer row (2-20 wallets) |
| 1 | funder | same first signer, non-exchange signer, cluster of 2-100 wallets |
| 2 | bundle | wallets in one MELT bundle (at most 20 wallets) |
| 3 | co-entry | base-rate-adjusted early-entry recurrence (baseline B0, ranked and probabilistic) |

Signals are strongly correlated (they largely reflect one operator running several wallets), so removing one signal still
leaves correlated evidence. That is why section 5 has three held-out configurations, including one with no edge signal at all.

## 4. Population, positives and negatives

- **Eligible wallet in a window:** at least `MIN_ACTIVITY` = 5 trades in that window (sensitivity: 3 and 10).
- **Positives for signal s:** pairs with an s-edge built as-of the window end, both wallets eligible.
- **Negatives (primary, hard):** co-trader pairs: both wallets bought the same token within 30 s in the window, neither
  linked by any signal. These control for "active at the same time".
- **Negatives (secondary):** same-exchange-funded pairs (assumed unrelated; not guaranteed) and random eligible pairs.
- **Sampling:** negatives are drawn 10:1 and 100:1 against positives, stratified by activity decile of the less active
  wallet. Report prevalence-aware metrics.

## 5. Held-out-signal configurations (run for every model)

- **A. leave-one-signal-out:** labels from s; all edges and features derived from s are removed from model input (4 runs).
- **B. leave-tier-out:** labels from tier 1 with all tier-1 signals removed (bundle and behaviour remain); and labels from
  bundle with all tier-1 signals removed.
- **C. behaviour-only:** no edge signal as a feature, only trade behaviour. This is the direct test of the umbrella
  question ("public behaviour alone").

Behaviour features (as-of the window, no label leakage): token-set overlap and Jaccard, co-entry within 1/5/30 s and the
lead-lag sign and size, same-slot and adjacent-slot activity, trade-size similarity, hold-time similarity, shared first-ten-
buyer rate against base rate, time-of-day profile.

## 6. Models

| ID | What | Notes |
|---|---|---|
| naive | shared-token count / co-trader rate | the bar everything must clear |
| B0 | early-buyer co-occurrence with permutation null | no label learning |
| B1 | graph heuristic (union-find with evidence weights) | uses only allowed edges per configuration |
| B2 | gradient boosting on pair features | tuned on dev, chosen on validation |
| M1 | WalletLM (QLoRA) | must beat B2 on ambiguous pairs (no tier-1 evidence) or is reported as not beating it |

## 7. Metrics and uncertainty

- Per tier and configuration: precision and recall at fixed false-positive rates, AUPRC, recall at 1% FPR.
- 95% intervals from a cluster bootstrap (resample tokens, 1,000 repetitions); paired bootstrap for model differences.
- Cost per attribution for B-series versus M1: tokens, dollars, minutes.

## 8. RQ-b and RQ-c (confirmatory only if their gates pass)

- **RQ-b:** anchors are seed wallets with 20+ tokens first bought in the window (see `PREREGISTRATION.md`); for an anchor wallet, predecessors of each of its entries; linked candidates versus matched controls (matched on
  activity decile and launch window); excess early-entry rate and lead-time distribution; Benjamini-Hochberg across anchors;
  placebo anchors. Wording: statistical relationship between wallets, never a verdict.
- **RQ-c:** replay simulated practices (fresh wallets funded through an exchange, per-token wallet rotation, delayed entry,
  split bundles) and measure the drop in recovery under configuration C. It is a simulation, stated as such.

## 9. Governance

- Tune on dev, select on validation, freeze, then run the locked test **once**. Every deviation is logged in
  `PREREGISTRATION.md`.
- Build loops write code and never decide results (plan v2, 6.3).
- Exploratory work already seen before this spec (signal gate, whale pilot) is labelled exploratory everywhere it appears.

## Agreed by (internal gate G0; no outside approval needed)

| Name | Role | Date | Initials |
|---|---|---|---|
| Walker Yturbides | Project Lead | | |
| Ninad Rao | Project Engineer | | |
