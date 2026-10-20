# Evaluation spec (v0.5, 9 Oct; section 8.1 to 8.3 for H1 stage 1 are implemented as written in `docs/PREREGISTRATION.md` (D28 to D37, frozen at the tags `prereg-frozen`, `validation-protocol`, `locked-test-protocol`); the RQ-a parts (sections 3 to 7) are still a draft; gate G0 is treated as agreed informally, D24, initials blank)

Implements section 5 of detailed plan v2 and section 4 of `docs/PLAN_v3.md`. Decision rules and thresholds live in
`docs/PREREGISTRATION.md`. If this spec and the code disagree, fix one of them before running anything.

## 1. What the result is allowed to say

> How consistently public on-chain behaviour recovers wallet groups that share funding, bundling, multi-wallet swaps
> or token transfers, on the linkable population, at stated evidence tiers, with measured false-positive rates, and what
> it costs an adversary to do so.

It is not: accuracy at identifying same-owner wallets (there is no ground truth); a statement about wallets outside the
linkable population (about 12% of wallets, bot-heavy); or any statement about a named person.

Aligned with the submitted proposal (decision D22): the primary question is RQ-b, hypothesis H1 (section 8); RQ-a (sections 3 to 7) validates the signals and models; RQ-c is a simulation; the WalletLM model M1 and the collector checks are stretch work. This spec is the yardstick for the building blocks the project proves (`PLAN_v3.md` section 0, decision D18). Running the same
protocol on live data is roadmap, not part of this project.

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

- **Eligible wallet in a window:** at least `MIN_WALLET_ACTIVITY` = 5 trades in that window (primary 5; declared sensitivity 1 / 3 / 5 / 10, D30 and D31; was `MIN_ACTIVITY`, split from the RQ-b anchor rules by D28), **and not removed by the two
  filters below**.
- **Filter 1, deny-list (decision D17, draft):** exchange accounts (MELT's list) and hubs, meaning accounts paired with more than 100 distinct
  wallets in that window's swap, transfer or bundle edge table (100 is the existing tight-cluster limit, not tuned). Built per window,
  point-in-time (`parse/denylist.py`, `scripts/build_denylist.py`). Applied to every confirmatory run.
- **Filter 2, template bots (v2):** for behaviour-only runs, wallets whose style is shared with many unrelated wallets are removed: the
  densest 10% by distance to the 10th nearest unlinked neighbour, averaged over two half-window profiles (`parse/templates.py`). Rule v1
  (a fixed radius) flagged 95% of wallets and was abandoned; v2's 10% and K = 10 were fixed in advance, before any result.
- **The swap tier (decided 9 Oct, D24, task W2-12): a labelled case, not a pooled tier.** After the deny-list only 10 swap-linked pairs remain among 40+-token validation wallets (748 before), so as defined swap is not a usable tier-1 label set. It is kept and reported separately, labelled as a small case with its counts and intervals, and is never pooled with the other tiers or used to support a headline number.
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

**Built so far (exploratory proxy tests only):** per-wallet style features: median and spread of log spend, entry position, entry delay,
holding time, swaps per token, return and win share, hour of day. **Not built yet:** the pair features above (token overlap, co-entry timing,
lead-lag, same-slot activity), which B2 must include. Finding to respect: trade size carries most of the behaviour-only transfer, and similar
sizes may simply reflect similar funding amounts (untested), so B2 must be compared with a size-only baseline.

## 6. Models

**The pair features, their leakage matrix per held-out configuration, the construction artefacts to control, and the exact definitions and training/choice/evaluation procedures of B1 and B2 are fixed in `docs/PAIR_FEATURES_SPEC.md` (D44), written before any pair feature or model was implemented. Anything not in that file is not allowed in B1 or B2 without a dated amendment.**

| ID | What | Notes |
|---|---|---|
| naive | shared-token count / co-trader rate | the bar everything must clear |
| B0 | early-buyer co-occurrence with permutation null | no label learning |
| B1 | graph heuristic (union-find with evidence weights) | uses only allowed edges per configuration |
| B2 | gradient boosting on pair features | tuned on dev, chosen on validation |
| M1 | WalletLM (QLoRA) | stretch work (D22): must beat B2 on ambiguous pairs (no tier-1 evidence) or is reported as not beating it |

### 6.1 B0 defined (decision D39, 9 Oct; written before B0 was run)
B0 is the tier-3 co-entry baseline of section 3: **early-buyer co-occurrence against a permutation null, with no fitted parameters.**
- **Early.** Wallet w is early on token t if its entry rank on t is at most K = 10 (rank by first-buy key among the buyers of t inside the window; ties, i.e. wallets in the same transaction, are broken by wallet address; token creators are not eligible wallets).
- **Pair score.** For a pair (a, b) let S be the tokens both bought in the window and c the number of those on which both are early. Under the permutation null (entry order within each token uniformly random, independent across tokens) both are early on token t with probability q_t = K(K-1) / (n_t (n_t - 1)), n_t = buyers of t in the window; c is Poisson-binomial with mean E = sum q_t and variance V = sum q_t (1 - q_t). **Score z = (c - E) / sqrt(V).** Undefined (ranked last, coverage reported) if |S| is below s_min = 3.
- **Parameters** K = 10 and s_min = 3 are fixed in advance (K from the first-ten-buyer feature of section 5). Declared sensitivity: K in {5, 10, 20}, s_min in {2, 3, 5}.
- **First development read (exploratory; dev window only; nothing is tuned on validation or the locked test).** Pairs and labels as section 4: eligible wallets with at least `MIN_WALLET_ACTIVITY` trades (primary 5; sensitivity 1 / 3 / 10) in the window, deny-list applied, the template filter (v2) as a sensitivity row; positives per signal (funder, transfer, bundle; swap as the labelled case); negatives = hard co-trader pairs (same token, first buys within 30 s, in no edge of any signal) at 10:1 and 100:1, stratified by the activity decile of the less active wallet. Scores compared: B0 z, the **naive shared-token count (the bar)**, and activity level only. Metrics: AUC, AUPRC at 10:1 and 100:1 (prevalence-aware), recall at 1% false-positive rate, coverage (share of pairs with a defined score). Intervals: bootstrap over connected components of the positive pairs (the token-cluster bootstrap of section 7 is for the confirmatory runs; this is a stated deviation for the exploratory read).
- **How to read it.** The negatives are co-traders, so early co-entry is partly shared by construction; B0 must beat the naive count to count as evidence beyond co-activity. B0 uses no edge signal, so it is a configuration-C (behaviour-only) result for every held-out configuration. A pair with a high B0 score is a statistical relationship at tier 3, never a statement about an owner.
- Every test of the read is logged in `results/exploration_log.csv`; the read is verified by `scripts/verify_b0_dev_read.py`.

### 6.2 Activity-only and size-only baselines (decision D41, 9 Oct; written before they were run)
B0 showed that the bar is not the naive shared-token count: wallets linked by a public signal have much more similar activity than co-traders have. Three label-free baselines make that bar explicit; they have no fitted parameters and are defined for every pair.
- **Wallet profile in the window** (eligible wallets, as in section 4): activity a_w = number of swap trades in the window (the quantity the `MIN_WALLET_ACTIVITY` floor uses); size m_w = median, over the tokens the wallet bought in the window, of ln(SOL spent on the token) (tokens with SOL spent above zero; token creators excluded).
- **A0 (activity only)** = -|ln a_a - ln a_b|. **S0 (size only)** = -|m_a - m_b|. **AS0 (both)** = minus the Euclidean distance of (ln a, m) after dividing each by its standard deviation over the eligible wallets of the variant (the standard deviations only standardise; nothing is fitted).
- **Evaluation:** exactly as B0 (section 6.1): the same pair sets, the same hard co-trader negatives stratified by the activity decile of the less active wallet, 10:1 and 100:1, the same metrics, the same declared sensitivities (activity floors 1 / 3 / 5 / 10, template filter on or off), exploratory on the development window first. A0 is not neutralised by the stratification: the negatives are matched on the activity of the LESS active wallet only, so similarity of the two wallets' activity remains free to carry signal; that is the point of the baseline.
- **Use as the bar.** Any model (B1, B2, M1) is reported next to the best of A0, S0 and AS0 on each tier and configuration and counts as using more than activity and size only if its AUC exceeds that best baseline with a paired-bootstrap interval for the difference above zero (open decision 4 of `PREREGISTRATION.md` is treated as answered yes by Walker's instruction to write the baselines first, D41; to be confirmed).
- Every test is logged (`results/exploration_log.csv`); verified by `scripts/verify_baselines_dev_read.py`.

## 7. Metrics and uncertainty

- Per tier and configuration: precision and recall at fixed false-positive rates, AUPRC, recall at 1% FPR.
- 95% intervals from a cluster bootstrap (resample tokens, 1,000 repetitions); paired bootstrap for model differences.
- Cost per attribution for B-series versus M1: tokens, dollars, minutes.

## 8. RQ-b and RQ-c (confirmatory only if their gates pass)

**Implementation status (9 Oct).** Stage 1 of H1 was implemented and run as follows, which supersedes the per-candidate details of 8.2 to 8.3 for stage 1: seed anchors against bin-matched placebo anchors (tokens x events x entry rank; crowd as a robustness arm), the number of recurrers per anchor as the outcome, the primary statistic a placebo-fitted size-adjusted residual (Amendment A), parameters chosen by a placebo-only rule, bootstrap intervals with recorded seeds. The authoritative definitions are in `docs/PREREGISTRATION.md`; the single confirmatory runs are in `docs/VALIDATION_RUN_PROTOCOL.md` and `docs/LOCKED_TEST_RUN_PROTOCOL.md`. The per-candidate permutation null of 8.3 and the wallet-level tests would run only inside anchors that pass stage 1 (none did), so they are not built; stages 2, 3 and 2b are not run on the confirmatory windows (stage 1 showed nothing beyond the null).

### 8.1 RQ-b (hypothesis H1) in three stages (decided with Walker; matches the submitted proposal; to be agreed with Ninad)

The question is not "which wallets are linked to a KOL" but **do the same wallets, or the same group of wallets, consistently enter before a known KOL across
many tokens, and how far ahead?** Three stages, each run only if the previous one shows something beyond the null:

1. **Recurrence.** Which wallets enter before an anchor more often than the base-rate null predicts?
2. **Group consistency.** Do the wallets that recur form a group that appears together across the anchor's tokens, and does the same group persist in a later window?
3. **Lead time.** Only for a consistent group: how far ahead of the KOL does it enter, and is that distance itself consistent (seconds or minutes)?

No time threshold (such as 30 seconds) defines a group. Lead time is an outcome we measure at stage 3, not a rule we apply at stage 1.

### 8.1a Added 9 Oct (decision D27, task W2-22; written before the runs)
- **Stage 1 placebo matching includes events.** Recurrer counts grow with an anchor's number of events (the first sweep found KOL anchors have more events than tokens-matched placebos, so the raw excess was a size effect; `results/threshold_sweep.md`). Placebo anchors are therefore matched on tokens-traded decile, events decile and usual entry-rank quintile (level "events"; the tokens-only level stays as a sensitivity row). The size diagnostics stay in the sweep output.
- **Stage 2b, specificity (does a group follow KOL-a but not KOL-e?).** For each KOL anchor a, split its events by time into a first half and a second half. The group G_a is the set of candidates before a on at least m first-half events (m = 3, 5, 10 shown; thresholds are not fixed until the validation rule in `PREREGISTRATION.md` item 6 is applied). Measured on second-half events only (so the selection does not feed the measurement): the members' mean before-share on a's own second-half events, versus their mean before-share on the second-half events of (i) other KOL anchors and (ii) placebo anchors matched to a, over the events where the member also bought. Specificity = own minus other. Reading: own above other KOLs and placebos means the group follows that KOL; own about equal to other KOLs but above placebos means a general early-buyer group across KOLs; own about equal to everything means no group effect. Descriptive overlap: Jaccard of G_a with G_e for KOL-KOL pairs against KOL-placebo pairs. Group membership is computed per anchor from that anchor's own events; no wallet is tested individually. Every cell is logged (explog) and the sweep family count applies.
- **Size-only baseline for B2 (open decision 4).** B2's pair features include trade size; the ablation shows spend alone gives transfer AUC 0.83 (`results/feature_ablation.md`). B2 must therefore be reported against a baseline that scores pairs by trade size (SOL spent per token) alone, with the same deny-list and template filter; a gain over the baseline is the evidence that behaviour beyond size carries the signal. Definition only; the baseline is built with B2 (Ninad, weeks 3-4).

### 8.2 Definitions
- **Anchor:** a seed wallet that first bought 20+ tokens in the window. **Event:** (anchor, token) where the anchor first bought in the window, was not the first buyer, and spent at least 1 SOL; anchors need `MIN_ANCHOR_EVENTS` events (value and grid set by the D28 rule in `PREREGISTRATION.md`; applied identically to KOL and placebo anchors before matching). A recurrer needs `MIN_RECURRER_EVENTS` events (m).
- **Before:** a candidate's first buy comes strictly earlier than the anchor's in (block_slot, block_index) order. Same-transaction ties are dropped, not counted either way.
- **Early-entry rate of candidate c against anchor a:** r = k / n, where n is the number of events in which c also bought (ties dropped) and k the number in which c was before.
- **Lead time:** anchor first-buy time minus candidate first-buy time, in seconds (timestamps have one-second resolution).
- **Candidates exclude:** deny-listed accounts, token creators, and (for the strata below) are stratified on snipers and creation-block buyers.

### 8.3 Base-rate null model (to be finalised with Ninad, task W2-03)
Principle: a wallet that is simply active, or early, in many tokens will appear before any given KOL by chance. For candidate c and anchor a, the null asks how often c would be
before a *typical wallet like a* on the same tokens.
- **Control anchors:** wallets matched to a on activity (tokens-traded decile) and usual entry position (median entry-rank decile), and, as a separate stratum, wallets flagged as snipers (first K = 5 blocks) or creation-block buyers.
- **Expected rate** r0 = c's early-entry rate against the control anchors on the same tokens. **Excess** e = r - r0.
- **Test:** under the null, k is binomial (or hypergeometric) with n trials and rate r0; the p-value is P(K >= k). Link-label permutation within strata (as in `baselines/kol_stats.py`) is the exact alternative.
  Correct across all candidates of an anchor and across anchors with Benjamini-Hochberg (q < 0.05); require at least 5 events.
- **Placebo anchors** (matched non-KOL wallets) run through the identical pipeline show what the method finds when there is no KOL.

### 8.3a Power check and the number of tests (found 9 Oct in the proposal review; `results/null_power_check.md`, development window)
Testing every (anchor, candidate) pair is badly underpowered. There are 823,953 pairs with at least one event; Benjamini-Hochberg at q < 0.05 can then flag a candidate only if it was before the anchor on every one of at least 24 shared events when
r0 = 0.5 (14 at r0 = 0.3, 8 at r0 = 0.1), and an anchor has a median of 77 events. Options (decision D1): (a) require 10+ events (6,004 tests); (b) test only candidates with a funding, bundle, swap or transfer link (262,132 pairs; 23.7% of candidates, while about 12% of all
wallets with a swap have such a link); (c) one aggregate test per anchor (71 tests: are there more recurring early wallets than for its placebo anchors?) and wallet-level tests only inside anchors that pass. The proposal adopts a hierarchical design (decision D21): (c) first, then wallet-level tests inside passing anchors with a minimum number of events, as in (a); option (b) is a secondary, more focused analysis. Exact settings are chosen on the development window before the null model runs on validation.

### 8.4 Stage 2 and 3 metrics
- **Group size** = recurrers per anchor passing stage 1. **Pair co-occurrence lift:** for two recurrers, the share of anchor tokens where both are before, divided by the product of their individual shares (independence null).
- **Group presence:** share of the anchor's events in which at least g recurrers are before, against the same statistic with event labels permuted (the raw version is uninformative: see `results/early_entry_profile.md`).
- **Persistence:** overlap (Jaccard) of the recurrer set between the development and validation windows.
- **Evidence overlay:** share of recurrer pairs also linked by funding, bundle or transfer evidence (this connects RQ-b to RQ-a).
- **Lead time (stage 3):** median and interquartile range of lead time per group; dispersion across the anchor's tokens; comparison with matched controls. A group "enters about 30 seconds ahead" or "about 30 minutes ahead" only if that holds across several tokens.

### 8.5 Rough scale (descriptive, raw, before any null; `results/early_entry_profile.md`)
Development window: 71 anchors, 8,405 events; 217,657 candidate wallets were before an anchor at least once, 4,716 on 5+ events and 1,161 on 10+. Lead time over all before-events:
median 148 s (quartiles 30 s and 850 s); over recurrers median 81 s. Only 3% of recurrers are first-ten buyers in half their own tokens, so recurrence is not mostly sniping. But "97% of an anchor's events have a recurrer before it"
is expected by chance with about 156 recurrers per anchor, which is why the null model comes first.

Overlap finding (9 Oct): the 21,323 (anchor, wallet) pairs on 5+ events involve only 4,716 distinct wallets (`results/early_entry_profile.md`), so on average a recurring wallet is before about 4.5 different KOLs. The same wallets recur before many anchors, which suggests general early-buyer or copy-trading bots; stage 1 must therefore test specificity to an anchor, not only recurrence.

### 8.5a Collector-view sufficiency (experiment E1, added 9 Oct)
The live collector will not see the whole market. It follows the leaderboards, collects the tokens KOLs bought, backfills candidate wallets, and keeps a control sample (`docs/LIVE_ARCHITECTURE.md` section 3).
On MELT, which has the full market, recompute stages 1 to 3 using only that restricted view and compare with the full-market results. Pass: the conclusions agree within their intervals; otherwise report the coverage the collector needs.
Any sufficiency claim is exploratory until the full-market null model (W2-03) exists.

### 8.6 RQ-c
- **RQ-c:** replay simulated practices (fresh wallets funded through an exchange, per-token wallet rotation, delayed entry,
  split bundles) and measure the drop in recovery under configuration C. It is a simulation, stated as such.

## 9. Exploratory proxy tests already run (disclosed; not confirmatory)

All on development and validation windows only (written 9 Oct; the locked test was later scored once for RQ-a under `docs/RQA_LOCKED_TEST_PROTOCOL.md`, E-034, 20 Oct). Details in `results/` and `docs/ledger/entries/`.

| Test | Script | What it showed | Population |
|---|---|---|---|
| Same-wallet matching (halves of one wallet's history) | `pseudopair_linkability.py` | Behaviour alone matches a wallet's halves: 27.9% top-1 among 3,000 (chance 0.03%); rises with activity | 40+ tokens in the window (20+ per half) |
| Cross-wallet transfer (same-wallet model scores linked pairs) | `pseudopair_transfer.py` | AUC against co-trader pairs: funder 0.92, transfer 0.80, bundle 0.78 with deny-list and template filter | 40+ tokens, validation |
| Feature ablation | `feature_ablation.py` | Trade size carries most of it (without it transfer AUC falls 0.105; alone it gives 0.88 funder) | same |
| KOL-anchored test (old H3, now H1) | `kol_anchored_test.py` | No support for the old H3 | 20+ tokens per window |

These used a stricter population (40+ tokens) than `MIN_WALLET_ACTIVITY` = 5 because each half needs 20 tokens. They are config-C proxies and do not replace the
confirmatory B2 runs, which use `MIN_WALLET_ACTIVITY` unless changed at G0.

## 10. Governance

- Tune on dev, select on validation, freeze, then run the locked test **once**. Every deviation is logged in
  `PREREGISTRATION.md`.
- Build loops write code and never decide results (plan v2, 6.3).
- Exploratory work already seen before this spec (signal gate, whale pilot) is labelled exploratory everywhere it appears.

## Agreed by (internal gate G0; no outside approval needed)

| Name | Role | Date | Initials |
|---|---|---|---|
| Walker Yturbides | Project Lead | | |
| Ninad Rao | Project Engineer | | |
