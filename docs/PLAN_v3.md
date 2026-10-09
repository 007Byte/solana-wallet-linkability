# Transparency's Shadow: scope, architecture and execution plan (v3, approved 4 Oct 2026; amended 9 Oct 2026)

## Context
Detailed plan v2 (2 Oct) already fixes the research design, ethics commitments, phases and budget. This plan does not replace it. It updates it with what 4 Oct of real work established, resolves its open items, and turns it into something executable: exact scope, where each piece is built, which scripts and models exist, and the gates that stop us going down a dead end.

Decisions made today (add to the decisions log):
- **D12 KOL identity:** public third-party or self-disclosed KOL labels only, pseudonymised at ingestion (KOL_001...), name table kept off-repo and offline, never published. We do not identify owners of any other wallet. No real-world attribution of our own.
- **D13 Effort:** 10-20 h/week each, about 200 h total through 1 Dec. Tempo check at end of Week 2.
- **D14 Compute:** Mac mini (32 GB, MLX) for LLM work for now. Explorer or a rented GPU is decided at gate G5 (about 2 Nov) from measured seconds per pair. Filing the Explorer request costs nothing and stays recommended as an option.
- **D15 RQ-b:** floor first. The KOL track runs in parallel behind a go/no-go gate; fallback is an on-chain-only exploratory study.

## 0. Amendment (9 Oct 2026): this project proves the building blocks of a later live system

Because of the one-semester limit, the goal of this project is to **prove the fundamental building blocks** that a later live system needs, on
historical data where every block can be measured against known answers. Once the blocks are proven we grow the project: connect live blockchain
data and the live leaderboard, and run the same parsers, signals and evaluation protocol on them. The live connection is roadmap, not part of this
project (decision D18). The course proposal says the same.

| # | Building block | "Proven" means | Status (9 Oct) | What the live phase reuses it for |
|---|---|---|---|---|
| 1 | Point-in-time data layer | Raw to Parquet reproducibly; 19 integrity checks pass; every feature built only from earlier events; the lookahead audit catches injected future data | Built and verified. Audit tested on synthetic data; **not yet run on real data** | The storage and as-of rules a live stream must obey |
| 2 | Wallet-by-token features | Entry order, spend and PnL reproduced independently from raw rows | Built and verified | Feature code run on live rows |
| 3 | Linking signals | Funder, bundle, swap and transfer as point-in-time wallet-pair edges, each checked against raw rows | Built. The swap tier is almost entirely hub-driven (D17) | Evidence extraction for new wallets |
| 4 | Account hygiene | A deny-list (exchange accounts, hubs) and a template-bot filter keep infrastructure and commodity scripts out | Built and checked; template filter v1 failed, v2 works; **awaits Ninad's review** | Required before any live attribution |
| 5 | Evaluation protocol | Windows, held-out-signal configurations, a null model with matched controls, a locked test run once | Windows and audit built. **Held-out code, null model and matched controls not built** | The yardstick a live system is judged against |
| 6 | Behaviour baselines and proxy tests | B0, B1, B2 beat a naive baseline; same-wallet and cross-wallet proxy tests | Proxy tests done (exploratory, development and validation only). **B0, B1, B2 and the confirmatory runs not built** | The scoring core |
| 7 | Seed pipeline | Public leaderboard lists become pseudonymous seed wallets, with influencers documented in time (archived snapshots) | Built (saved pages in, KOL_nnn ids out). 175 wallets, 142 in MELT | The same importer on a live leaderboard page |
| 8 | Language-model comparison | WalletLM against B2 on ambiguous pairs | Not started (gated by G5) | An optional scorer |
| 9 | Cost per attribution | Tokens, dollars and minutes per attribution | Not started | Sizing a live system |

**The live product (roadmap) and where each block goes.** The live system is a lagged monitor over recent public chain data (never real-time output; 30+ days lag), built on the
hypothesis this research tests, with the proven blocks as its foundation. Layers (plan v2 section 6.1): **L1 intake** (stream recent transactions), **L2 reconcile** (backfill what intake missed),
**L3 triage** (parse into trades, apply the deny-list and filters, build signals, score with the null model and baselines; deterministic code carries all the volume), **L4 judgment** (WalletLM
scores only ambiguous pairs; an investigator and an auditor agent are roadmap, read-only), **L5 evidence store** (DuckDB over Parquet with provenance). Mapping: blocks 1 to 4 become L3 and L5; block 5 is the
yardstick every release is judged against; block 6 is the L3 scoring core; block 7 feeds seed wallets (a live leaderboard replaces saved pages); block 8 is L4; block 9 sizes it. See `docs/DATA_SOURCES.md` for the sources each layer needs.

**Not proven by this project (the first work of the live phase):**
- **Raw-transaction parsing.** Our trades come from MELT's already-parsed rows. A live system must parse raw Solana transactions into the same rows
  (bake-off tests 1 and 2 would check that nothing is missed).
- **Funder and bundle evidence outside MELT's window.** MELT supplies the first-signer and Jito bundle files; a live system must derive its own (section 4.5 of plan v2).
- **Streaming intake, reconciliation and throughput** (bake-off test 5), and a PumpSwap migration detector (MELT detects Raydium migration).
- **Live leaderboard capture.** Our importer reads saved pages. The source's terms of use have not been reviewed yet (task W2-10).
- **Out-of-time behaviour** (2026 against 2025 conditions).

## 1. Scope
**Committed (before 1 Dec):**
- RQ-a floor: per-tier precision/recall of recovering linked wallets under the held-out-signal protocol, with intervals. Baselines B0 (early-buyer co-occurrence with null), B1 (graph), B2 (classifier).
- RQ-c as a labelled simulation (evasion practices replayed by removing or perturbing signals).
- M1 WalletLM as a gated comparison: it must beat B2 on ambiguous pairs or we report that it did not.
- RQ-b: attempted if the KOL gate passes; otherwise exploratory on-chain-only.

**Declared roadmap, not built:** live blockchain intake and a live leaderboard connection (see section 0), agents A1/A2, Telegram capture, out-of-time replication.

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
| Still open | Eval spec and pre-registration agreed by both of us (G0); Ninad's review of the deny-list, template filter and ablation; the swap tier's role (D17); B0, null model and matched controls, B1, B2, held-out-signal code; real-data lookahead audit; terms-of-use review of the leaderboard source (W2-10); the hours log and tempo check. |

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
1. **Setup (Week 1):** read the GMGN and Kolscan terms before using them (bake-off test 7; **still open, task W2-10**). The Solana Tracker API key is no longer blocking: archived leaderboard snapshots (20 Feb, 8 Mar, 19 Mar 2025) already cover the data's period, and the key is only needed for other dates. KOL seeds are in the approved proposal, so there is no approval or confirmation step.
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
| Week | Deliver | Gate |
|---|---|---|
| 1 (5-11 Oct) | EVAL_SPEC + PREREGISTRATION agreed by both; Ninad onboarded and has reviewed the built code. Already built: splits, lookahead audit, signals library (the KOL API key is no longer needed; see section 5) | G0 spec agreed; G1 audit passes (in tests) |
| 2 (12-18 Oct) | B0 pipeline + null model; KOL pull and overlap test; tempo check | G-KOL |
| 3 (19-25 Oct) | B1 graph; matched controls; validation numbers v1 | |
| 4 (26 Oct-1 Nov) | B2; held-out-signal protocol; floor numbers on validation; WalletLM spike | |
| 5 (2-8 Nov) | Floor on locked test (once); serialisation design | G-FLOOR, G5 |
| 6 (9-15 Nov) | WalletLM train/score; RQ-c simulation; RQ-b | |
| 7 (16-22 Nov) | Comparisons, cost per attribution, writing; code freeze 20 Nov | G-FREEZE |
| 8 (23-30 Nov) | Presentation prep (no work on 26 Nov); 1 Dec presentation; report due 15 Dec | |

## 9. Top risks
1. No ground truth (framing and held-out protocol; report as signal recovery).
2. Linkable population is 12% and bot-heavy (state it; do not generalise).
3. KOL seeds too few or thinly visible in MELT (gate; fallback).
4. Two people, 7 weeks (floor first; WalletLM and RQ-b cuttable).
5. Mac scoring throughput (cap pairs; G5).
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
