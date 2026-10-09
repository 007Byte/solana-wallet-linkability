# Transparency's Shadow: scope, architecture and execution plan (v3, approved 4 Oct 2026; amended 9 Oct 2026)

## Context
Detailed plan v2 (2 Oct) already fixes the research design, ethics commitments, phases and budget. This plan does not replace it. It updates it with what 4 Oct of real work established, resolves its open items, and turns it into something executable: exact scope, where each piece is built, which scripts and models exist, and the gates that stop us going down a dead end.

Decisions made today (add to the decisions log):
- **D12 KOL identity:** public third-party or self-disclosed KOL labels only, pseudonymised at ingestion (KOL_001...), name table kept off-repo and offline, never published. We do not identify owners of any other wallet. No real-world attribution of our own.
- **D13 Effort:** 10-20 h/week each, about 200 h total through 1 Dec. Tempo check at end of Week 2.
- **D14 Compute:** Mac mini (32 GB, MLX) for LLM work for now. Explorer or a rented GPU is decided at gate G5 (about 2 Nov) from measured seconds per pair. Filing the Explorer request costs nothing and stays recommended as an option.
- **D15 RQ-b:** floor first. The KOL track runs in parallel behind a go/no-go gate; fallback is an on-chain-only exploratory study. *Superseded by D22 on 9 Oct: the H1 outcome (RQ-b) is the primary result.*

## 0. Amendment (9 Oct 2026): the live architecture comes first, and the building blocks follow from it

**Aligned with the submitted proposal (D22, D23).** The 3-page proposal for Prof. Singhal (`docs/proposal/`) is the snapshot; the detailed 9-page version (v7) in the same folder is the reference for this plan.
Where they differ from earlier text in this file, they win: **H1 (RQ-b) is the primary hypothesis**, RQ-a validates the method, RQ-c is a simulation, and the language-model comparison and the collector checks are **stretch work**
done only if weeks 1 to 6 are on time (cut order: stretch first, then RQ-c; the H1 outcome is never cut). Decision criteria are tiered and their numbers are chosen on the development window before validation (D21).
Snapshot policy: collect snapshots dated before each window where they exist, else report by snapshot date with the limitation (D23). Section 8 below is the proposal's timeline.

Because of the one-semester limit, this project **proves the phenomenon and the fundamental building blocks** of a later live system on historical data; four small feasibility checks of the collector are stretch work.
An earlier version of this section listed what we had already built and called it "the building blocks"; that was backwards. The blocks are now **derived from the live architecture** in
`docs/LIVE_ARCHITECTURE.md` (15 blocks, B1 to B15, each with why it matters, how this project proves it, and its status). Decisions D18 to D23.

**The live product (roadmap).** A lagged measurement instrument: it follows the KOL leaderboards all day (they already filter who is making the biggest moves), collects the trades of the wallets and tokens they surface into one
structure (DuckDB over Parquet), and, with a lag of 30 days or more, finds wallets or clusters that consistently enter before the KOLs and how far ahead. Aggregate output only; no lookup; no real-time output. Without powerful GPUs
long-term, the system is collection, storage and CPU analysis first; a language model is a small, optional judgment step.

**Coverage strategy:** snapshot leaderboards through the day; collect the KOLs' trades and the full trade list of every token they bought; backfill candidate wallets' histories on demand; keep a control sample of tokens no KOL traded for base rates; analyse afterwards.

**What this project proves, in order.** P1: the phenomenon (consistent groups enter before documented KOLs beyond a base-rate null; RQ-b stages 1 to 3 on MELT); this is the motivation for building the collector.
P2: the analysis blocks work under the held-out protocol. P3 (stretch): the collector can feed the pipeline, by four small checks with pass criteria written first: **S1** parser fidelity (rebuild MELT's rows from raw transactions),
**S2** leaderboard capture (after the terms-of-use review), **S3** intake completeness (collect known tokens and compare with an explorer), **E1** collector-view sufficiency (on MELT, recompute results from only what the collector would see). P4: this design, agreed by both of us.

**The three blocks that decide whether the product can exist, all unproven today:** B4 parser, B3 collector completeness, B7 base-rate store. Of 15 blocks, about 4 are built (B2, B5, B6 for MELT, B14).

**Not in this project:** running the collector continuously, WalletLM in production, investigator and auditor agents, social data, out-of-time replication on 2026 data.

## 1. Scope
**Committed (before 1 Dec), as in the submitted proposal:**
- **RQ-b / H1 (primary):** do the same wallets or groups enter before documented KOLs beyond a base-rate null, how consistently across tokens and windows, and how far ahead (recurrence, group consistency, lead time), with matched controls and placebo anchors. Thresholds chosen on the development window (D21).
- **RQ-a (method validation):** per-tier precision and recall of recovering evidence-backed links under the held-out-signal protocol, with intervals. Baselines B0 (early-buyer co-occurrence with null), B1 (graph), B2 (classifier).
- **RQ-c** as a labelled simulation (evasion practices replayed by removing or perturbing signals).

**Stretch work (only if weeks 1 to 6 are on time):** M1 WalletLM as a gated comparison (it must beat B2 on ambiguous pairs or we report that it did not) and the collector checks S1, S2, S3, E1.

**Declared roadmap, not built:** continuous live collection (section 0; the four collector checks are stretch work), agents A1/A2, Telegram capture, out-of-time replication.

**What we can claim:** how consistently public behaviour recovers wallet groups that share funding, bundling, swaps or transfers, on the linkable population (12% of wallets, bot-heavy), at stated evidence tiers with measured false-positive rates.
**What we cannot claim:** accuracy at identifying same-owner wallets (no ground truth); anything about wallets outside the linkable population; anything about named people; front-running of public calls (no social data).

## 2. State against plan v2
| Item | Status |
|---|---|
| R1 MELT lacks per-trade wallets | **Resolved:** present. Bake-off test 4 done. |
| Data layer | Done and verified: 218.5M trades in Parquet (our total is 261 rows above MELT's published 218,530,716; reconcile), PnL table, 4 edge tables, 19 checks pass. |
| Survivorship | Confirmed: 99.7% of pre-migration tokens have post data, so migrated tokens only (plan already states this). |
| Corrections to plan | MELT `creator` field is one constant value (not per token): use the dev wallet in the `mint&swap` row. Dust trades carry bad prices: mark with a volume-weighted price. Transfers distort per-wallet PnL: rank on swap PnL. One duplicated token. See `docs/DATA_NOTES.md`. |
| Signals vs tiers | T1 = swap + transfer + funder (tight, non-exchange); T2 = bundle; T3 = base-rate-adjusted early-entry recurrence. Gate passed, but against a co-trader baseline the lift is only about 4x. |
| First premise test | Nine top-gain wallets: no identical-wallet group recurs beyond chance (low power). Linked-wallet version is next. |
| Done since | Evaluation windows (`eval/splits.py`), lookahead audit, point-in-time signals library, drafts of the eval spec and pre-registration, team brief, setup guide, working agreement, task board (4 to 7 Oct). KOL seed lists and overlap; exploratory KOL-anchored test (no support for H3). Behaviour-only proxy tests: same-wallet matching (28% top-1 among 3,000), cross-wallet transfer (AUC 0.92 funder, 0.80 transfer, 0.78 bundle against co-trader pairs, deny-list and template filter applied), feature ablation (trade size carries most of it). Deny-list v1 and template-bot filter v2 (7 to 9 Oct). All exploratory, development and validation windows only. |
| Still open | Eval spec and pre-registration agreed by both of us (G0; treated as agreed informally, D24, initials blank); Ninad's review of the deny-list, template filter and ablation; B0, B1, B2 and the held-out-signal code; the RQ-a locked-test protocol; terms-of-use review of the leaderboard source (W2-10); human-subjects confirmation (W2-17); the hours log and tempo check. (Closed since: the swap tier's role, D24; the real-data lookahead audit, G1 passes on dev and val; the H1 stage 1 pipeline on matched placebos, run on validation and the locked test, D28 to D37; see `docs/STATUS.md`.) |

## 3. Architecture (what is built where)
**Data layers (all reproducible from raw by one command):**
- L0 raw MELT (OneDrive, read-only, 96 GB) -> L1 Parquet (`data/parquet`, 23 GB) -> L2 derived (`data/derived`: wallet_token_pnl, edges_*, wallet_ids, token table, seeds) -> L3 results (`results/`, small, generated only by scripts, tagged with code version and parameters).
- Provenance: each derived table gets a manifest (inputs, hashes, commit, parameters).

**Machines:** Windows laptop = data engineering, DuckDB, statistics (converted all 218.5M trades in under 4 minutes and runs the full-data checks in minutes). Mac mini = MLX LLM work; receives only `data/derived` plus the 3 GB pre-migration Parquet, via copy; code via git. Explorer/GPU only after G5.

**Code layout (existing in bold):**
- `ingest/` **to_parquet.py**; `parse/` **pnl.py**, `trades.py` (net-balance parser), `denylist.py` (exchange, Jito tip, program, pool accounts).
- `signals/` funder, bundle, swap, transfer: **move the edge builders out of `scripts/signal_gate.py` into a library** so evaluation and gate share one implementation.
- `baselines/` `null_model.py` (reuse permutation machinery from `scripts/whale_case_studies.py`), `b0_cooccurrence.py`, `b1_graph.py`, `b2_classifier.py`.
- `eval/` `splits.py`, `heldout.py`, `metrics.py`, `lookahead_audit.py`.
- `seeds/` `kol_seed.py`, `pseudonymise.py` (names never enter the repo).
- `llm/` `serialise.py`, `train_mlx.py`, `score.py`.
- `pipeline.py`: `python -m wallet_linking.pipeline <stage>` regenerates every table and result; `pytest` plus the verify scripts are the backpressure.
- Reuse as is: `config.py`, **validate_data.py, verify_pnl.py, verify_edges.py, reproduce_melt_features.py**.

## 4. Evaluation design (write as `docs/EVAL_SPEC.md` and `docs/PREREGISTRATION.md` before any new result)
- **Unit:** wallet pair within the linkable population. **Positives** per signal from tight clusters (funder 2-100, bundle and rows of at most 20 wallets). **Negatives:** co-trader pairs (same token within 30 s) as the main baseline, plus same-exchange pairs as known negatives.
- **Splits (by token launch time, LIBRA collapse 14 Feb between validation and test):** development 1 Dec-15 Jan (18,625 tokens), validation 15 Jan-14 Feb (22,630), locked test 14 Feb-1 Mar (4,354 tokens, 4.3M trades). Caveat to report: late-launched tokens are right-censored (fewer migrated by data end). Edges are built point-in-time; the funder edge is static but only used for wallets active in the window.
- **Held-out-signal protocol:** for each signal s, labels come from s, and every feature and edge from s is removed from model input. Report precision and recall per tier with cluster-bootstrap intervals, under at least two held-out configurations. Thresholds are written before the run. The locked test is run once.
- **Headline wording:** recovery of held-out signal groups, not same-owner accuracy.
- **RQ-b:** anchor wallet, predecessors, matched controls and multiple-comparison correction (BH); excess early-entry rate and lead-time distribution; placebo anchors. Whale pilot stays as an exploratory example.
- **RQ-c:** simulated practices (exchange-funded fresh wallets, per-token wallet rotation, delayed entry, split bundles), measured as drop in recovery.

## 5. KOL seed track (gated, pseudonymised)
1. **Setup (Week 1):** read the GMGN and Kolscan terms before using them (bake-off test 7; **still open, task W2-10**). The Solana Tracker API key is no longer blocking: archived leaderboard snapshots (20 Feb, 8 Mar, 19 Mar 2025) exist, but all post-date the development and validation windows (the 20 Feb snapshot is inside the locked-test window), so earlier snapshots are needed (task W2-13, decision D23); the API key is only needed for other dates. KOL seeds are in the approved proposal, so there is no approval or confirmation step.
2. **Pull:** priority order: (a) wallets KOLs self-disclose publicly, (b) Solana Tracker KOL endpoints (needs API key; free tier, historical coverage and redistribution terms undocumented, so verify), (c) GMGN / Kolscan only if terms allow. Raw responses go to a git-ignored private folder.
3. **Pseudonymise at ingestion:** `seeds/kol_seed.parquet` has kol_id, wallet, source, label date, rank; the name table lives off-repo, offline, on one machine.
4. **Overlap test:** how many seed wallets appear in MELT, how many tokens each traded. MELT only covers the bonding curve plus the first hour after migration, so partial visibility is expected and must be measured.
5. **"Top KOLs in the window":** rank seed wallets by in-window swap PnL from our own table (pre-registered criteria, N about 20), cross-checked against the third-party period leaderboard for 9 Dec-28 Feb if accessible. Report by source (leaderboard winners are a biased sample).
6. **Gate G-KOL (end of Week 2):** go if at least 30 distinct seed wallets each have 100+ swaps and 50+ tokens in the window. No-go: RQ-b becomes on-chain-only exploratory.
7. **Hard rules:** no names in repo, docs, results, prompts or agents; results phrased as statistical relationships between wallets; labels are unverified third-party claims.

## 6. LLMs and agents
- Principle: deterministic code carries the volume; an LLM sees only what needs judgment.
- **M1 WalletLM:** Qwen2.5-7B (provisional, confirm licence), QLoRA via MLX on the Mac. Serialise pair-level summaries (fallback R7) at 512-1,024 tokens. Train on tiered labels plus pseudo-pairs (one wallet across periods). **Week-4 spike:** zero-shot 8B on 200 pairs on the Mac; measure tokens and seconds per pair and accuracy against B2. Cap Mac scoring at 5-10k pairs per pass. **Gate G5 (about 2 Nov):** if the planned passes exceed the Mac budget, file Explorer or rent a GPU.
- **WalletLM structure (M1).** *Role:* scores whether two wallets look like they are under common control, only for ambiguous pairs with no tier-1 evidence; never decides alone. *Base model:* an open 7 to 8B model
  (Qwen2.5-7B first, Llama-3.1-8B fallback; confirm licence and that its training cutoff is before 1 Dec 2024). *Fine-tuning:* QLoRA (4-bit base model with small trainable adapter layers), on the Mac mini with MLX first. *Input:* a numeric pair summary of 512 to
  1,024 tokens: each wallet's profile (activity, spend, entry position, delay, holding, hour profile), the shared-token timeline (relative order and lead times), and which evidence tiers are present; **no names, token names or free text**, so attacker-controlled text cannot steer it.
  *Output:* a score from the token probabilities plus a one-line reason, calibrated on validation. *Training data:* tiered labels plus pseudo-pairs (a wallet's two time halves), under the held-out-signal protocol. *Evaluation:* paired bootstrap against B2 on ambiguous pairs, against a zero-shot
  and a structured-prompt version of the same model (lesson from Luo et al., `docs/PRIOR_WORK.md`), with cost per attribution. *Safety:* read-only, no keys, no signing tools.
- **Agents A1/A2:** roadmap only. If built: Hermes in a container, read-only tools, no keys, no marketplace skills, 30-day-plus lag.
- **Build loops (Claude CLI):** code only (parser, null model, harness), never results; unit tests as backpressure; capped iterations and cost; a human reads each diff.

## 7. Resources
- **People:** ownership as in plan v2 (Walker: evaluation, measurement, ethics, paper; Ninad: data, pipeline, models). Pair review on every merge.
- **Budget ($1,000):** committed lines drop in practice: GPU $150 unspent unless G5 triggers; Helius $147 likely $0 (MELT covers Phases 1-5); cross-check API $120 optional; LLM tokens $300 stays capped; contingency $283.
- **Storage (measured):** laptop holds raw (96 GB) and Parquet (23 GB). The Mac needs only about 5 GB: derived tables 1.3 GB plus pre-migration Parquet 3.0 GB. The 20 GB post-migration Parquet stays on the laptop unless a Mac-side step needs it.
- **Pulls:** MELT (done), `sol_hourly` (in repo), KOL seeds (new), no live chain pulls before Phase 7.

## 8. Schedule and gates (7 working weeks, Thanksgiving week for presentation prep)
| Weeks | Deliver (as in the submitted proposal) | Gate |
|---|---|---|
| 1-2 (5-18 Oct) | Lookahead audit; snapshot policy; evaluation spec and the form of the decision criteria written down; Ninad onboarded and has reviewed the built code. Already built: splits, lookahead audit, signals library, deny-list, template filter | G0 spec agreed; G1 audit passes (in tests); G-KOL |
| 3-4 (19 Oct-1 Nov) | Null model, matched controls and placebo anchors; baselines B0 to B2; held-out-signal protocol; RQ-b stage 1 on validation | |
| 5-6 (2-15 Nov) | RQ-b stages 2 and 3; RQ-a; RQ-c; then the locked test, run once with thresholds fixed | G-H1 (formerly G-FLOOR) |

*Status 9 Oct (ahead of this timeline for H1):* the H1 stage 1 validation run and the locked-test run were done on 9 Oct under pre-registered protocols (tier none; stages 2 and 3 are not run because stage 1 shows nothing beyond the null); the H1 part of G-H1 is recorded. What remains of weeks 3 to 6 is RQ-a (baselines, held-out protocol, its own locked test), RQ-c and the writing.
| 7-8 (16-30 Nov) | Cost measurement; writing; code freeze 20 Nov; presentation preparation (no work on 26 Nov); 1 Dec presentation; report due 15 Dec | G-FREEZE |
| Stretch | WalletLM comparison; collector checks S1, S2, S3, E1; only if weeks 1 to 6 are on time | G5 (only if WalletLM runs) |

## 9. Top risks
1. No ground truth (framing and held-out protocol; report as signal recovery).
2. Linkable population is 12% and bot-heavy (state it; do not generalise).
3. KOL seeds too few or thinly visible in MELT (gate; fallback).
4. Two people, 7 weeks (H1 first; stretch work cut first, then RQ-c).
5. Mac scoring throughput (stretch work only; cap pairs; G5).
6. Label transfer from bundlers to influencer wallets (pseudo-pairs; report failure as a finding). Partly addressed 9 Oct: a same-wallet model transfers to funder-linked pairs, but trade size carries most of it (possibly a funding artefact, untested).
7. Seed source coverage and terms of use (coverage measured 7 Oct; terms of use of the leaderboard source not yet reviewed, W2-10).
8. Ethics drift (hard rules in section 5; Prof informed).
9. Hours not logged yet, so the end-of-Week-2 tempo check cannot be made (W1-05).

## Verification (how we know the plan is working)
- Every gate has a written pass criterion in `docs/PREREGISTRATION.md` before its run.
- `python -m wallet_linking.pipeline all` plus `pytest` reproduces every table and number from raw files on a clean checkout.
- Lookahead audit test: injected future data is caught.
- Each new table is checked by an independent verify script (pattern: verify_pnl.py, verify_edges.py).
- Weekly status in `docs/PHASES.md`: gate result, hours spent, cuts made.

## Next actions

Tracked on the task board, `docs/TASKS.md` (owners, due dates, done-when). Ownership rules and the hand-off interfaces are in
`docs/WORKING_AGREEMENT.md`; setup for a second machine is in `docs/GETTING_STARTED.md`. The 261-row difference to MELT's
published count was investigated and is recorded as immaterial in `docs/DATA_NOTES.md`.
