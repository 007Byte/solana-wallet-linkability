# Research plan: Do separate wallets mean separate identities? Evidence from Solana

Master document for the paper (introduction, methods, threats to validity, ethics, availability). Written 9 Oct 2026 (D43) from the proposal, `PLAN_v3.md`, `PREREGISTRATION.md` and `EVAL_SPEC.md`, consolidated so that the question, the reason for each test and the meaning of each outcome are in one place. Where this file and a frozen document differ, the frozen document governs and the difference is logged in `docs/DEVIATIONS.md`. Formulas: `docs/METHODS_AND_STATISTICS.md`. Milestones: `docs/ROADMAP.md`. Every test: `docs/EXPERIMENT_REGISTER.md`.

## 1. One-sentence contribution
We measure, on public Solana data and with pre-registered protocols, how much of wallet identity and common control an observer with a laptop and public data can recover from on-chain behaviour alone, and whether behaviour that is claimed to reveal coordinated actors (early entry before documented influencer wallets) actually separates them from comparable ordinary wallets. It is a **measurement of what behaviour reveals**, not a tool for identifying people.

## 2. Motivation
Wallet addresses are pseudonyms, but commercial tools and social-media sleuthing routinely cluster wallets and attribute behaviour (insider groups, copy-trading rings, influencer-linked wallets). Two things are unknown in the open literature for this setting: (a) how reliable behaviour-only linking is, once exchange accounts, hubs and template bots are controlled for and the negatives are hard (co-active wallets), and (b) whether a widely-assumed signal, "the same wallets buy before a known influencer", exceeds what matched ordinary wallets show. A careful, transparent, null-tolerant answer informs privacy threat models for pseudonymous ledgers and tells practitioners what these signals can and cannot support. Adversary model: an ordinary person with a laptop, public chain data and public leaderboards; no insider data, no real-time access.

## 3. Hypothesis register
Operational definitions and formulas are in `METHODS_AND_STATISTICS.md`. "Window" is dev (1 Dec to 15 Jan), validation (15 Jan to 14 Feb), locked test (14 Feb to 2 Mar 2025).

| ID | Research question | Hypothesis (H1) and null (H0) | Test statistic and decision rule | Evidence class and windows | Status 9 Oct |
|---|---|---|---|---|---|
| **H1** | RQ-b: do the same wallets, or groups, enter before a documented KOL beyond what matched ordinary wallets show? | H1: KOL anchors have more recurrers (wallets entering before them on at least m of their events) than size-matched placebo anchors. H0: no more (and any apparent groups neither persist nor beat placebo anchors). | Stage 1: mean over seed anchors of the placebo-fitted size-adjusted log-ratio at the primary cell (e = 15, m = 5, events arm); class excess / deficit / equivalent within 25% / inconclusive; tier strong (primary and all 18 grid cells excess), partial, none; one primary test per window; stages 2 and 3 only if stage 1 passes. Frozen: `PREREGISTRATION.md`, `VALIDATION_RUN_PROTOCOL.md`, `LOCKED_TEST_RUN_PROTOCOL.md`. | Confirmatory on validation and locked test (each run once); dev exploratory (see exposure table) | **Tested. Not supported: tier none on every window; the primary cell is a deficit** (dev -0.181, validation -0.193, locked test -0.230); excess above 25% ruled out on validation. E-016, E-021, E-023 |
| **H2** (features and models frozen in `PAIR_FEATURES_SPEC.md`) | RQ-a: how well does behaviour recover wallets linked by independent on-chain signals? | H2: a pair-feature model B2 recovers held-out signal groups better than the naive baseline, **and (refinement D41, to be confirmed) better than the best label-free baseline of activity and size (AS0)**. H0: no better. | Paired-bootstrap 95% interval for the AUPRC (and AUC) difference excludes 0 in B2's favour on validation and again on the locked test, per tier and held-out configuration (A, B, C). | Exploratory proxies on dev/validation done; confirmatory evaluation needs its own protocol | **Not tested.** Baselines read: AS0 AUC 0.78 to 0.98 (E-026); B0 weak (E-024, E-025) |
| **H3** | RQ-c: which wallet practices break the links? | H3: each simulated practice (fresh wallets funded through an exchange, per-token rotation, delayed entry, size jitter) lowers recovery under configuration C. | Effect size per practice with interval; a labelled simulation. | Simulation on replayed data | Not started |
| **H4** | Stretch: does a language model add value on ambiguous pairs? | H4: WalletLM beats B2 on pairs with no tier-1 evidence. | Paired-bootstrap interval for the AUPRC difference excludes 0 in M1's favour on validation and the locked test agrees in sign. | Stretch only (D22) | Not started |

Umbrella question (EVAL_SPEC section 1): *how consistently public on-chain behaviour recovers wallet groups that share funding, bundling, multi-wallet swaps or transfers, on the linkable population, at stated evidence tiers, with measured false-positive rates, and what it costs an adversary.* It is not same-owner accuracy (no ground truth), not a statement about wallets outside the linkable population (about 12% of wallets, bot-heavy), and not about any named person.

## 4. Design overview
- **Data:** MELT (public, CC BY-NC): Pump.fun launch-phase trades (30.8M rows) and the first hour after migration (187.7M), Dec 2024 to Feb 2025; migrated tokens only (99.7% of pre-migration tokens); late-launched tokens are right-censored. 7.0M distinct wallets. KOL seeds: 175 wallets from four public leaderboard snapshots (one current page, three archived pages from Feb to Mar 2025), pseudonymised (`KOL_nnn`), kept out of git.
- **Windows and discipline:** dev for exploration (every test logged); validation to choose and to confirm once; locked test run once. Every edge and feature is point-in-time (lookahead audit, gate G1, passes on real data).
- **RQ-b design (H1):** seed anchors vs bin-matched placebo anchors (tokens x events x entry rank; crowd as robustness), the recurrer count as the outcome, adjusted for events and crowd by a regression fitted on non-seed anchors of the same window; bootstrap over anchors; equivalence margin Delta = log 1.25; minimum detectable effect from a placebo-versus-placebo null contrast.
- **RQ-a design (H2):** pairs linked by a public signal (tier 1: swap, transfer, funder; tier 2: bundle; tier 3 co-entry is the baseline B0) as positives (proxy, not proven same-owner), hard negatives = co-trader pairs (same token, first buys within 30 s, unlinked), 10:1 and 100:1, stratified by activity; held-out-signal configurations A (leave one signal out), B (leave tier out), C (behaviour only); deny-list (exchanges, hubs) and template-bot filter; metrics AUC, AUPRC, recall at fixed FPR, cluster bootstrap. Baselines first: naive count, B0, A0, S0, AS0, then B1, B2.
- **Why baselines first:** a model's score means nothing without the cheapest competitor. The first dev read already shows that activity-and-size similarity alone (AS0) separates linked pairs from co-traders with AUC 0.78 to 0.98, which sets the bar B2 must clear.

## 5. What each family of tests is for
| Family | Why we run it | What each outcome would mean |
|---|---|---|
| Data integrity and audits (E-001, E-019) | The statistics are only as good as the data layer and the absence of look-ahead | Failure invalidates every downstream result; pass is a precondition |
| Signal gate, filters (E-002, E-008, E-009) | Decide which wallets and pairs are meaningful: remove exchanges, hubs, template bots | Defines the linkable population and the evaluation's negatives |
| Exploratory H1 probes (E-003, E-005, E-011 to E-013) | Learn feasibility and the shape of the problem before freezing the design | Not evidence; they generate the pre-registered design |
| Parameter selection and calibration (E-014, E-015) | Choose thresholds without looking at the KOL contrast; show the null contrast is unbiased; compute the minimum detectable effect | Calibration failure would stop the confirmatory run |
| H1 confirmatory runs (E-020 to E-023) | Test H1 once per window under frozen rules | See H1 row |
| Diagnostics of the H1 result (E-017, E-018) | Understand the unexpected deficit without changing the confirmatory design | Hypotheses about the cause; not evidence |
| RQ-a proxies and baselines (E-006, E-007, E-010, E-024 to E-026) | Establish what behaviour alone recovers and what the bar for models is | Sets the question B2 must answer |
| B1, B2, held-out protocol, confirmatory RQ-a (to come) | Test H2 | See H2 row |
| RQ-c simulation (to come) | Test H3 | See H3 row |

## 6. Threats to validity, and the exposure of each window
**Exposure of the windows (what has been looked at, so which results can be called confirmatory).**
| Window | Looked at before the design was frozen | Confirmatory H1 | RQ-a |
|---|---|---|---|
| Development | everything (exploratory; 1,335 logged tests; the KOL contrast seen) | none (exploratory) | proxies trained and read here |
| Validation | **yes**: the 7 Oct old-H3 anchored test (dev and validation), proxy models scored on validation, deny-list and anchor counts (DEVIATIONS X-01) | run once (E-021), but the window is not blind for H1 | proxy transfer tests read here (E-007); baselines not yet read |
| Locked test | no (only counts, preparation and the deny-list) | run once (E-023), the only window never inspected for H1; underpowered | never touched |

**Threats (and what we do).**
- *Construct:* positives are public-signal links, not same-owner (proxy); negatives are co-traders (hard, but co-active by construction). We call results "recovery of signal-linked pairs", never owner accuracy; we report B0's finding that the hard negatives make co-entry uninformative.
- *Selection and survivorship:* KOLs are chosen from boards dated Feb to Mar 2025 (hindsight selection); placebo anchors are ordinary wallets matched on activity, events and entry rank only. State in the paper; the snapshot policy D23 applies; earlier snapshots (W2-13) would help.
- *Internal:* residual size imbalance between seed anchors and placebos (handled by the regression adjustment and the crowd arm); unexplained deficit (diagnostics E-017 rule out timing and functional form; trade size and token type untested).
- *Statistical conclusion:* one primary test per window; the exploration log (dev) is the correction family; every null reports its MDE (validation 1.154, test 1.325, dev 1.125); the test window is underpowered.
- *External:* one data source, Dec 2024 to Mar 2025, Pump.fun tokens only, a bot-heavy linkable population, a regime shift at the end (the $LIBRA collapse); no claim beyond that.
- *Reproducibility:* thread-order effects were found and fixed (X-14); versions are pinned and captured (`results/provenance.md`); the clean-checkout regeneration test is milestone M10.
- *Multiple analysts, one agent:* an AI agent writes much of the code; every result has an independent verify script and a human decision record; the second-reader rule is tracked.

## 7. Multiplicity and error control
Confirmatory: one primary cell per hypothesis per window; secondary and grid cells are robustness, not tests; Benjamini-Hochberg is reserved for wallet-level tests inside passing anchors (not reached). Exploratory: the dev log count is reported with every exploratory finding. Bootstrap false-positive rates are calibrated on placebo-versus-placebo contrasts (2% to 10% against 5% expected).

## 8. Ethics, security and responsible release
Wallet-to-wallet links only; no real-world identities; KOLs pseudonymised, no names or addresses in the repository; results are statistical relationships at stated evidence tiers, never a verdict about a person; no lookup tool and no real-time output are released; the method is released, not an attribution service. Offensive vanity addresses are never printed. Pending: human-subjects determination (W2-17) and the terms-of-use review of the leaderboard source (W2-10). The paper carries a limitations-and-dual-use section: what an adversary can do with these baselines (activity and size similarity separate bot clusters) and what defenders can do (RQ-c practices).

## 9. Data and code availability (planned statement)
Code and generated aggregate results (counts, pseudonymous ids, intervals) are released with seeds and versions; wallet-level tables, seed addresses and the KOL registry are not; MELT is cited and obtained from its publishers under CC BY-NC; derived-data licensing to be checked against that licence. Provenance file regenerated at each freeze.

## 10. What would make this publishable
A paper is defensible if it (i) reports H1 as a well-measured, scoped result with the exposure history and the minimum detectable effects, including the unexpected deficit and an honest statement that its cause is open (or, if the optional exploratory analysis finds a cause, as a labelled follow-up); (ii) reports RQ-a with the baselines (including the strong activity-and-size bar), the held-out configurations and a confirmatory evaluation of H2; (iii) is reproducible from a clean checkout with a provenance file; (iv) states its dual-use and ethics position. A clean null with a tight interval and a strong baseline is a result; a model that does not beat AS0 is also a result. What would not be publishable is a collection of tests without this record; that is why `docs/RECORD_KEEPING_STANDARD.md` exists.
