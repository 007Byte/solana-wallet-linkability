# Do Separate Wallets Mean Separate Identities? Evidence from Solana

Walker Yturbides and Ninad Rao · CS 6983, Fall 2026 · DRAFT v0 Nov 12, 2026 · @Walker Yturbides

## Abstract

How well does public on-chain behavior recover Solana wallets under common control? We measure this on the public MELT dataset of Pump.fun memecoin trades (Dec 2024 to Mar 2025) with three pre-specified questions. First, a gradient-boosting model on behavioral pair features separates wallet pairs linked by a public transfer signal from hard co-trader negatives better than the best label-free baseline (activity and trade-size similarity): in a single confirmatory run on a window whose scores had not been read (only labels, counts, deny-list and template filter were prepared beforehand), AUPRC +0.604 in the behavior-only configuration, Holm-adjusted p 0.021. The same test does not support funder-linked or bundle-linked pairs. Second, documented influencer (KOL) anchors do not have more recurring early wallets than size-matched placebos; at equal size they have fewer, in the validation window (-0.193, 95% interval -0.265 to -0.125) and the locked test (-0.230, -0.421 to -0.056), which is underpowered. The deficit appears only after adjusting for event count and early-crowd size: raw counts are flat once placebos are matched on events, and a comparison matched on token count only shows an apparent excess on development and validation. Third, in an exploratory simulation on the frozen model, four simple evasion practices applied to one wallet of a transfer-linked pair do not lower recovery beyond a tiny size-jitter effect (+0.006 AUPRC), with two practices inconclusive and one apparent reversal traced to a construction artifact of our pair features; descriptive rows show that fresh wallet lowers the score for funder- and bundle-linked pairs and makes 44% and 39% of them unscorable, and that rotation lowers it for bundle-linked pairs but not detectably for funder-linked pairs. Every confirmatory result is a single guarded run under a tagged protocol, and we disclose the evaluation artifacts we found in our own design. An exploratory failure analysis suggests that a high model score reflects same-script similarity, not demonstrated common control. The results describe one platform and period, a bot-heavy subset of about 12% of wallets, proxy labels and hindsight-selected seeds; they are measurements, not a tool for identifying people.

## 1 Introduction

A Solana address is a pseudonym. Anyone can create as many as they like, and the ledger records only which address did what and when. The usual assumption is that separate addresses mean separate actors, or at least that splitting activity across wallets makes it hard to tell who is acting. That assumption underlies how people think about on-chain privacy. It also underlies how they think about security, because many attacks and abuses depend on one party controlling several wallets that look unrelated.

Behavior-based linking tests that assumption. Commercial analytics tools and social-media investigators routinely cluster wallets and attribute behavior to insider groups, copy-trading rings and influencer-linked wallets. To our knowledge they do not publish how reliable the methods are, and the open literature says little about it for this setting (not independently verified). Two things are unknown. The first is how well public behavior alone recovers wallets that are linked by independent on-chain signals, once exchange accounts, hubs and template bots are controlled for and the negatives are hard, meaning co-active wallets. The second is whether a widely assumed signal, "the same wallets buy before a known influencer", exceeds what comparable ordinary wallets show. Answers matter for privacy threat models of pseudonymous ledgers. They also tell practitioners what such signals can and cannot support. Our adversary is an ordinary person with a laptop, public chain data and public leaderboards, with no insider data and no real-time access.

We ask three questions on the public MELT dataset of Pump.fun memecoin trades (Dec 2024 to Mar 2025).

- **RQ-a (H2).** How well does a behavior model recover wallets linked by independent public signals (funder, transfer, bundle), compared with the best label-free baseline?
- **RQ-b (H1, primary).** Do documented KOL anchors have more recurring early wallets than size-matched placebo anchors?
- **RQ-c (H3).** Do four simple evasion practices lower recovery, in a simulation on the frozen model?

The answers are mixed. H1 is not supported in the predicted direction: at equal size, anchors have fewer recurrers than size-matched placebos \[E-021, E-023\]. The deficit exists only after size adjustment (the raw count is flat once placebos are matched on events, and a comparison matched on token count only shows an excess on development and validation, Section 6.1), its cause is open, and the seeds are hindsight-selected. H2 is supported for transfer links only; funder and bundle are not supported \[E-034\]. H3 is exploratory: for transfer-linked pairs only size jitter has a supported drop, and it is tiny (+0.006 AUPRC), and the apparent reversal for delayed entry is a construction artifact \[E-042, E-043, X-43\]. For funder- and bundle-linked pairs, which were descriptive only, fresh wallet lowers the score and removes many pairs from scoring, and rotation lowers it for bundle but not detectably for funder (Section 8.5).

We designed the study so that a null or negative result would be interpretable, and we departed from common practice in four ways.

1. **Held-out-signal evaluation against hard co-trader negatives.** Positives are pairs linked by a public signal. Negatives are co-traders on the same token that no signal links. Configurations hold out one signal, one tier, or all edge signals (behavior only), and a model must beat activity-and-size similarity, not a naive count.
2. **Pre-registered, single guarded confirmatory runs.** The H1 validation and locked-test runs and the RQ-a locked-test run were each executed once under a frozen protocol, with a go-string guard, and are never refreshed. A change after a tag is a dated deviation.
3. **Disclosed construction artifacts.** We found and logged artifacts in our own evaluation (dropped negatives in development folds, inflated edge features, a contaminated swap label, a delayed-entry reversal) rather than reading them as findings \[X-25, X-26, X-27, X-43\].
4. **An exposure record per window.** The validation window was inspected before the H1 design was frozen, and was later tuned on for RQ-a \[X-01, X-28\]. We say which windows carry which claims.

**Contributions.**

- A measurement of how well public behavior separates signal-linked wallet pairs from hard co-trader negatives on a public memecoin dataset, with label-free baselines that set the bar for any model \[E-026, E-034\].
- A pre-registered, null-tolerant test of the "early before KOLs" signal against calibrated size-matched placebos, whose null contrast is centered on zero within 0.006 on development and validation (0.011 on the test window) on a placebo-versus-placebo check, with the exposure of each window disclosed \[E-014, E-021, E-023\].
- Exploratory evidence on what a high behavior-model score means: same-script similarity rather than demonstrated common control \[E-032\].
- A simulation of four evasion practices, with the one apparent reversal diagnosed as an artifact \[E-042, E-043\].
- A full record: an experiment register of 44 entries, a deviation log of 54 entries, and an independent verification script for every confirmatory result and for most exploratory ones (Appendix A).

Prior work shows that ledger addresses can be linked by structural rules on Bitcoin and, to a lesser degree, on account-based chains, and that behavior such as activity timing carries identifying signal on Ethereum. Work on Solana meme-coin launchpads has concentrated on bots and manipulation, and MELT provides bundle links without reporting how accurate they are. To our knowledge, after the literature search described in Section 2, no prior study (i) evaluates behavior-only recovery of Solana wallets under common control against hard co-trader negatives and label-free activity-and-size baselines under a pre-specified, single-run confirmatory protocol, (ii) compares the early-entry recurrence of wallets around publicly tracked traders against size-matched placebos, or (iii) simulates simple evasion practices against a frozen linking model. The search was limited to the web and arXiv, so these are statements about what we found, not proof of absence.

The rest of the paper is organized as follows. Section 2 gives background. Section 3 describes the threat model and data, and Section 4 the methods. Section 5 describes the pre-registration record, Sections 6 to 8 report the results for H1, RQ-a and RQ-c, and Section 9 discusses them. Sections 10 and 11 cover limitations and ethics, and Section 12 concludes.

**Scope.** All results describe one platform (migrated Pump.fun memecoins), one period that ends in a market collapse, and a small, bot-heavy linkable subset of wallets (about 12%). Labels are public-signal links, a proxy for common control, and the KOLs were chosen with hindsight. The results are measurements of this slice, with a supported behavioral gain for transfer-linked pairs only. They are not evidence about Solana as a whole or about wallets with no public link, and bias could run either way. This is a measurement, not a tool for identifying people.

## 2 Background and related work

To our knowledge, after the search described below, no earlier study evaluates behavior-only recovery of Solana wallets under common control against hard co-trader negatives; the nearest work links accounts on other chains or studies launchpad bots. Searches were run on 12 Nov 2026 on address clustering, behavior-based account matching, Pump.fun and Solana insider, sniper, bundle and copy-trading work, Sybil and airdrop-hunter detection, negative sampling and leakage in link prediction, pre-registration in security research, and KOL on-chain pre-positioning. Only works whose title, authors and venue were opened (publisher page, arXiv page, Crossref record or PDF) are cited. The search used the web and arXiv only; the ACM Digital Library, Springer and Google Scholar were not reachable, so absence claims are weak evidence.

### 2.1 Heuristic clustering of ledger addresses

Public ledgers are pseudonymous, not anonymous. The foundational Bitcoin studies group addresses by evidence of shared spending authority, chiefly the multi-input rule, and then label the clusters through purchases and self-labeled addresses \[Meiklejohn et al. 2013; Reid and Harrigan 2011\]. Harrigan and Fretter explain why such simple micro-structure heuristics work so well in practice: address reuse, avoidable merging and incremental cluster growth \[Harrigan and Fretter 2016\]. These rules rest on protocol structure that account-based chains lack. For Ethereum, Victor proposes heuristics built on deposit addresses, airdrop participation and token approvals \[Victor 2020\]; for Cardano, two heuristics for the extended UTXO model were recently proposed \[Chegenizadeh et al. 2025\]. The assumptions behind such inferences have been criticized as often implicit and in need of explicit evidential weighing \[Deuber et al. 2023\]. Solana, like Ethereum, is account-based, and we found no peer-reviewed or arXiv study of same-entity address clustering on Solana (practitioner pages exist but we did not treat them as evidence). MELT's bundle traces (co-purchase in one transaction, shared funder, shared Jito bundle identifier) are in this tradition, but MELT reports no precision or validation for them \[Hu et al. 2026b\].

### 2.2 Behavior-based account matching

When structural rules are absent, behavior can serve as a quasi-identifier. Beres et al. link Ethereum addresses using time-of-day activity and fee profiles, with ENS names as ground truth, and compare these against graph representation learning \[Beres et al. 2020\]. Hu et al. match accounts with language models fine-tuned on pseudo-labeled pairs built from one account's transactions in different periods, evaluated on coin-mixer and ENS data \[Hu et al. 2026a\]. We use the same-account pseudo-pair idea only as a proxy test and as training data. We differ in three respects: the chain and asset class (Solana memecoin trading), the evaluation target (pairs under common control as signaled by funder, transfer and bundle evidence, scored against hard co-trader negatives and compared with label-free activity and size baselines), and the procedure (windows frozen and a confirmatory family fixed before the locked run). We read only an abstract-level description of Hu et al. (2026a); what it does about baselines and negatives is unchecked.

### 2.3 Insiders, snipers, bundles and copy trading on meme-coin launchpads

Measurement work on Pump.fun-style launchpads has focused on bots and manipulation rather than on linking wallets. Ding, Luo and Xu study rat, sniper, wash-trading and comment bots on 6,000 Pump.fun coins \[Ding et al. 2025\]. Luo et al. use the same bot taxonomy (bundle: buy in the creation block; sniper: buy within the first few blocks) and note that gradual bundles with multi-layer funding networks are hard to detect; their system predicts which wallets are worth copying \[Luo et al. 2026\]. A launchpad measurement of all coins over two years documents five manipulation strategies, including creator-address obfuscation and coordinated selling \[Szwajcok et al. 2026\]. MELT supplies the launch-level behavioral traces and bundle links we build on \[Hu et al. 2026b\]. One preprint reports persistent early-buyer "wallet rings" by co-occurrence on Pump.fun, but its numerical results are withdrawn by the author pending correction and we cite it only as a methodological neighbor of our early-buyer co-occurrence baseline \[Kamat 2026\]. Earlier security work on pump-and-dump coordination used Telegram data rather than wallet behavior \[Xu and Livshits 2019\]. We found no academic study that measures whether wallets of publicly tracked traders have more recurring early entrants than size-matched placebos; evidence on this question that we saw was journalistic or from analytics vendors, and we did not use it.

### 2.4 Sybil and airdrop-hunter detection

Detection of multi-account farmers is the nearest applied use of wallet linking. Liu and Zhu cluster airdrop accounts by similar DApp activity and regular transfer patterns \[Liu and Zhu 2022\]; ARTEMIS applies graph learning to airdrop hunters in NFT markets \[Zhou et al. 2024\]. These systems target a fixed eligibility event and, in the work we read, are validated on that setting. We ask a different question: how much of the "same controller" signal survives when the negatives are wallets that traded the same token in the same period. The one-line descriptions of Victor (2020) and Zhou et al. (2024) come from metadata and search snippets and should be checked against the papers.

### 2.5 Evaluation pitfalls: easy negatives and leakage

Link-prediction benchmarks that sample random negatives overstate performance because most negatives share no neighbors; Li et al. propose heuristic hard negatives \[Li et al. 2023\]. Kaufman et al. define leakage as the use of information in training that will not be available at prediction time and argue for a strict learn-predict separation \[Kaufman et al. 2012\]. Our design follows both: negatives are co-traders in the same bucket, features are point-in-time, and held-out windows are separated by event time. We also report that evaluation constructions themselves can inflate results (our own artifacts are documented in the experiment record).

### 2.6 Pre-registration

Nosek et al. argue that fixing questions and analysis plans before outcomes are seen separates confirmatory from exploratory work, with practical fallbacks when data already exist \[Nosek et al. 2018\]. We looked for security or measurement papers on blockchain data that pre-register their analyses and did not find a source we could verify; we therefore cite only the general methodological case and describe our own protocol (tagged freezes, single locked runs, deviation log) in Section 5. We make no "first" claim for pre-registration.

## 3 Threat model and data

Our observer is an ordinary person with public data, and our labels are public-signal links that stand in for common control; the data are public Pump.fun trades from the MELT dataset.

**Threat model.** The observer is an ordinary person with a laptop, public chain data and public leaderboards: no insider data, no real-time access, no private keys \[RESEARCH\_PLAN §2\]. We study wallet-to-wallet links only. We never ask who owns a wallet, and the paper releases a method, not a lookup tool \[RESEARCH\_PLAN §8\]. The question is how much of common control public behavior recovers, and what cheap evasion practices change. It is a measurement, not an attribution service.

**What the labels are.** There is no ground truth for common control. Our positives are pairs linked by a public on-chain signal (shared first funder, shared token-transfer row, shared Jito bundle). Such a link is a proxy for common control, not proof of it \[E-002, E-034\]. The linkable population is small (about 12% of wallets have a bundle, swap or transfer link) and bot-heavy, so results describe that slice and not Solana as a whole \[E-002\]. The signals agree with each other far above chance (cross-signal lifts of 1,520 to 7,172 for all 6 signal pairs). Same-funder pairs are linked by another signal 15.6% of the time, against 0.010% for same-exchange pairs (known to be unrelated) and 0.001% for random pairs; but against co-trader pairs the rate is only 3.75%, about four times lower. Random negatives are therefore too easy, which is why we use hard co-trader negatives \[E-002\].

**Data.** We use the public MELT dataset (CC BY-NC) of Pump.fun trades \[DATA\_SOURCES\]. It has 30,833,764 launch-phase trades (bonding-curve rows, 2024-12-09 to 2025-02-28 UTC) and 187,697,213 trades from the first hour after migration. Together they cover 45,609 tokens with launch-phase data and 7,023,839 distinct wallets \[E-001, E-011\]. Only tokens that migrated are present, so the data are survivorship-filtered, and late-launched tokens are right-censored \[E-001\]. MELT adds a first-signer file (the funder signal), an exchange-account list and Jito bundle files \[E-001\].

The Parquet conversion matches the raw files (per-token row counts exactly, 6,000 sampled records field by field) \[E-001\]. The validation script reports 19 PASS, 2 WARN and 0 FAIL. The warnings are duplicate rows (1,043 in one token before migration, 3,750 after). Separately, 4,383 of 22,668,222 swap rows carry a token amount that differs from the sum of the per-trader amounts \[E-001\]. One duplicated token is deduplicated, and we order by block slot and index and break entry-order ties explicitly \[E-001\]. SOL is conserved per token over the 45,589 tokens of the PnL layer, recomputed independently from raw files for 14 sampled tokens with 0 mismatches \[E-001\]. The PnL layer has 20 fewer tokens than the launch-phase data, and the sources do not explain the gap \[TODO: authors to explain\].

**Windows.** Windows are set on event time and fixed in code. Every edge and feature uses only events with `after_ts < timestamp <= until_ts`. A lookahead audit passes on real data for development and validation, and a deliberately peeking builder fails it \[E-019\].

Table 1. Dataset and population counts by window \[E-004, E-008, E-009, E-011, E-033, E-034\].

| Measure | Development | Validation | Locked test |
| --- | --- | --- | --- |
| Dates (UTC, first to last day inclusive) | 2024-12-01 to 2025-01-14 | 2025-01-15 to 2025-02-13 | 2025-02-14 to 2025-03-01 |
| Tokens first traded | 18,625 | 22,630 | 4,354 |
| Wallets first buying 20+ tokens | 36,780 | 38,283 | 10,846 |
| Wallets with 40+ tokens | 15,098 | 14,973 | 3,064 |
| Seed anchors (20+ tokens first bought) | 71 | 84 | 50 |
| Seed anchors kept at the H1 primary cell | 70 | 83 | 49 |
| Deny-list accounts | 580 | 518 | 296 |
| Wallets with 40+ tokens after the deny-list | 15,011 | 14,806 | 3,015 |
| Flagged by the template filter (densest 10%) | 1,502 | 1,481 | 302 |
| Positives used: funder / transfer / bundle (cap 10,000) | 10,000 / 10,000 / 10,000 | 10,000 / 10,000 / 10,000 | 10,000 / 5,468 / 9,994 |
| Swap positives (labeled case only) | 10,000 | 3,721 | 2,397 |

Counts are from the dataset summary \[E-011\]. The locked-test window opens with a market collapse, so it is a regime-shift stress test \[E-023\]. The windows are half-open in code, so some documents quote each end one day later (15 Jan, 14 Feb, 2 Mar).

Over the whole data, the signal gate counts 5,663,461 funder pairs, 1,498,846 transfer pairs, 805,332 bundle pairs and 741,479 swap pairs, and 865,900 wallets (12.3% of 7,023,839) have a bundle, swap or transfer link \[E-002\]. In the locked-test window 118,161 wallets are eligible (5 or more swaps) and the co-trader negative pool has 825,200 pairs \[E-033\]. Development positives are capped at 10,000 per signal and scored at about 3:1; validation and test are scored at 10:1 \[X-25, E-033\]. Wallet-activity facts for the whole data: 54.7% of wallets traded exactly one token, 344,685 traded 5 or more, 10,330 traded 100 or more, and the median token has 233 trades and 130 distinct traders \[E-011\].

**Population filters.** A wallet is eligible in a window if it has at least five swap trades in it (primary floor 5; sensitivity 1, 3, 5, 10) \[E-030\]. We remove a deny-list of MELT's exchange accounts and hubs (accounts paired with more than 100 distinct wallets in the window's edge tables; the limit was not tuned) \[E-008\]. On validation the deny-list holds 518 accounts and removes 30% of swap, 20% of transfer and 5% of bundle pairs; development (580 accounts) removes 36%, 15% and 8%, and the test window (296 accounts) 31%, 28% and 9% \[E-008\]. A template-bot filter (the densest 10% by distance to the tenth nearest unlinked neighbor) is a declared sensitivity \[E-009\]. A first version of the filter flagged 95.1% of development wallets and 94.8% of validation wallets and was abandoned. The retained version flags 10% by design but unevenly: on development 4.5% of wallets with 40 to 79 tokens and 30.7% of wallets with 200 or more (25.8% and 19.6% for the heaviest group on validation and test) \[E-009\].

**KOL seeds.** Seeds come from four public KOL leaderboard lists: one current page and three archived snapshots dated February to March 2025. They give 175 distinct seed wallets, of which 142 appear in MELT and 80 meet the activity rule of 100+ swaps and 50+ tokens \[E-004\]. Seeds are pseudonymized as KOL\_nnn and are not reproduced. All lists post-date the development and validation windows, so the anchors were chosen with hindsight (survivorship) and may have behaved differently at the time \[X-18\]. Of the 115 wallets on the 20 February 2025 list, 62 had already traded 50 or more tokens before that date \[E-004\]. A seed wallet is an anchor in a window if it first bought at least 20 tokens there. That gives 71, 84 and 50 anchors in the three windows \[E-004\]. The H1 primary cell later keeps 70, 83 and 49 of them \[E-016, E-021, E-023\].

## 4 Methods

Three designs answer three questions: a placebo-matched count test for H1, a held-out-signal link-recovery evaluation for H2, and a frozen-model perturbation for H3.

Table 4. Hypotheses, tests, decision rules and outcomes.

| Hypothesis | Question | Statistic and decision rule | Evidence class and windows | Outcome |
| --- | --- | --- | --- | --- |
| H1 (RQ-b) | Do KOL anchors have more recurring early wallets than size-matched placebos? | Placebo-fitted size-adjusted log-ratio at e = 15, m = 5, events arm. Class: excess, deficit, equivalent within 25%, or inconclusive. Tier: strong (primary and all 18 cells excess), partial, none. One primary test per window; later stages only if stage 1 passes. | Confirmatory: validation (one run, window already inspected, X-01) and locked test (one run, underpowered). Development exploratory. | Not supported, tier none. Deficit: -0.193 (-0.265, -0.125) on validation, -0.230 (-0.421, -0.056) on the test \[E-021, E-023\]. |
| H2 (RQ-a) | Does B2 separate signal-linked pairs from hard co-trader negatives better than the best label-free baseline? | AUPRC difference, B2 minus the best of A0, S0, AS0, at 10:1. A cell's p is the larger of its full and restricted one-sided p; Holm at 0.05 over nine cells; H2 holds for a signal if its configuration C cell passes. | Confirmatory: locked test, one run. Development and validation exploratory (validation tuned on, X-28). | Supported for transfer (+0.604, Holm-adjusted p 0.021). Not supported for funder (+0.278, 0.322) or bundle (+0.168, 0.275) \[E-034\]. |
| H3 (RQ-c) | Does each of four evasion practices lower the frozen model's recovery? | AUPRC drop (control minus perturbed) on the same pairs, paired component bootstrap with 1,000 resamples, one-sided p, Holm over the four practices in the transfer cell, configuration C. Funder, bundle, dose grids and the symmetric run are descriptive. | Exploratory simulation on validation (exposed, X-28). | Jitter supported but tiny (+0.006, adjusted p 0.004). Delayed entry reversed (construction artifact, X-43). Rotation and fresh wallet not supported, wide intervals \[E-042, E-043, E-044\]. |
| H4 (stretch) | Does a language model add value on ambiguous pairs? | AUPRC difference against B2 with an interval excluding 0 (planned). | Stretch work. | Not run; no result is claimed \[D66\]. |

The four practices of H3 differ from the proposal, which named split bundles and exchange-funded fresh wallets; the protocol replaced those with practices the data can implement \[D63\].

### 4.1 H1 design (RQ-b)

**Question and objects.** Do the same wallets enter before a KOL anchor more often than size-matched ordinary wallets would? An *event* of anchor *a* on token *t* means *a* first bought *t*, was not its first buyer, and spent at least 1 SOL. A candidate is a non-creator, non-deny-listed non-seed wallet. A *recurrer at level m* is a candidate that bought before *a* on at least *m* events, with ties dropped. R\_a(m) counts recurrers, and crowd c\_a is the mean number of earlier buyers per event \[E-014\].

**Placebos.** The placebo pool holds eligible non-seed, non-deny-listed wallets under the same floors. Each anchor receives up to 4 placebos from its cell of tokens decile, events decile and median-entry-rank quintile (the "events" arm). A robustness arm adds a crowd quintile. Bins follow one canonical rule: sort by value, then wallet address, so ties are broken by address and not by chance \[X-07\].

**Parameters.** We chose the minimum events e and the recurrence level m from placebo-only diagnostics, without looking at the KOL contrast. The rule gave e = 15 and m = 5 \[E-014\]. The declared grid is e in {10, 15, 20} by m in {4, 5, 6}, in the events and crowd arms (18 cells). The development KOL contrast had already been seen, so the choice is blind procedurally and not epistemically \[X-09\]. The choice was not revisited on validation or test, although the rule applied to validation would have picked e = 10 \[E-020\].

**Size-adjusted statistic.** The first primary statistic, a per-slot rate, was not size-proof: recurrers grow roughly as events^1.38 and crowd^0.76 \[E-015\]. We replaced it before any run of the new statistic \[X-10\]. In each window we fit, by ordinary least squares on the placebo pool only, log(R + 0.5) = a\_m + b1\_m log(events) + b2\_m log(crowd). We take each anchor's residual minus the mean residual of its placebos, d\_k, and report D = mean(d\_k). D = 0 means no difference at equal size, and D < 0 means fewer recurrers than expected. No seed anchor enters the fit, so a real excess is not absorbed, and the fit is redone in every window \[E-014\]. Intervals are percentile bootstraps over anchors (2,000 resamples, seeded from the cell name, coefficients held fixed) \[E-014\]. The per-slot rate and the raw count are secondaries that never override D \[E-014\].

**Calibration and power.** We drew pseudo-seed anchors from the pool, matched 4 placebos each and computed D, 300 times, with no KOL information \[E-014\]. The mean over draws sits within +-0.006 of 0 on development and validation and within +-0.011 on the test window. The bootstrap false-positive rate over the nine grid cells is 3% to 10% across the three windows (9%, 9% and 4% at the primary cell), against 5% expected; each rate comes from 100 draws, so it is coarse \[E-014, E-020, E-022\]. The minimum detectable effect is MDE = 2.8 x SE, shown as a ratio. At the primary cell it is 1.125 on development, 1.154 on validation and 1.325 on the test window (49 anchors) \[E-014, E-020, E-022\].

**Equivalence.** The margin is Delta = log 1.25. It is conventional, because no adversary-gain model exists \[X-13\]. A statement of equivalence within 25% needs a window MDE at or below Delta and a 95% interval inside (-Delta, +Delta). Otherwise the class is "no difference detected, not powered for equivalence" \[E-023\]. For every cell we also report the smallest supported margin and a pass/fail table at fixed margins \[E-021\].

**Classes and tiers.** A cell is *excess*, *deficit*, *equivalent* or *inconclusive* by its interval. The tier is *strong* if the primary cell and all 18 grid cells are excess, *partial* if only the primary is, and *none* otherwise \[E-021, E-023\]. One primary test is run per window \[E-021\]. Later stages run only if stage 1 passes \[X-22\].

### 4.2 RQ-a design

**Labels as public-signal links.** The positive class for a signal is the set of pairs with an edge of that signal built as of the window end. Funder pairs share a non-exchange first signer in a cluster of 2 to 100 wallets. Transfer pairs share a token-transfer row of 2 to 20 wallets. Bundle pairs share a MELT bundle of at most 20 wallets \[E-027, E-034\]. Swap-linked pairs (one multi-wallet swap row) are excluded from every headline and from the confirmatory family. Wallets that share one transaction share its timestamps, so every behavior group separates them by construction \[X-27\]. Positives are capped at 10,000 per signal with a seeded draw \[E-033\].

**Hard co-trader negatives.** A negative is a pair whose wallets first bought the same token in the same 30-second bucket (bucket offsets 0 and 15) and share no edge of any signal. Negatives are drawn 10:1 against positives, stratified by the activity decile of the less active wallet \[E-024, E-033\]. Because the negatives are co-active by construction, early co-occurrence is uninformative against them \[E-025\]. The 100:1 sets are secondary. A calibration check redraws negatives at offsets never used in training (7 s and 22 s) and finds no dependence \[E-031, E-036\].

**Baselines.** The naive baseline is the shared-token count. B0 is early-buyer co-occurrence against a permutation null (K = 10); its AUC is a coverage effect \[E-024, E-025\]. The label-free baselines are A0 (similarity of activity), S0 (of median trade size) and AS0 (of both), with nothing fitted. AS0 alone reaches AUC 0.78 to 0.91 on development and is the bar a model must beat \[E-026\]. B1 is a graph heuristic of logistic weights on edge signals and common neighbors, undefined in configuration C \[E-028\].

**B2 and its grid.** B2 is a histogram gradient-boosting classifier with native handling of missing values, no scaling and no class weights. Its grid has 16 configurations: learning rate {0.05, 0.1}, depth {3, 5}, minimum leaf size {20, 100} and L2 {0, 1}, with up to 300 iterations and early stopping. The early-stopping split is random over rows, not wallet-disjoint inside a fold, and differs from the frozen specification (a development hold-out fold) \[X-54\]; it only sets the number of boosting rounds, leaves the outer folds and the locked-test pairs unaffected, and its effect was not measured \[E-028; X-21 second reading\]. Development uses 3 wallet-disjoint folds. Five folds of connected components were infeasible, since hard negatives link 45% to 89% of wallets into one component, so straddling pairs are dropped and the evaluated ratio is about 3:1 \[X-25\]. The 3 best configurations by mean out-of-fold AUPRC go forward. The reported development number is optimistic by that selection. Validation then picks one of the 3 per cell by AUPRC at 10:1 \[E-028, X-28\].

**Pair features.** Features are symmetric in the two wallets and use no identifiers. Thirty behavior features (P01 to P30) and six edge features (G01 to G06) were fixed in writing before implementation \[E-027\]. One symmetric rule removes each pair's qualifying shared token (the earliest shared token with entry times within 30 s) from every shared-token feature, for positives and negatives alike \[X-23\].

| Group | IDs | What it measures |
| --- | --- | --- |
| ACT | P01-P04 | activity gap, minimum, maximum; token-breadth gap |
| SIZE | P05-P09 | gaps and levels of median and IQR of log SOL spent; P09 is the AS0 distance |
| STYLE | P10-P12 | holding time, share sold, median entry percentile |
| OVERLAP | P13-P16 | shared tokens, Jaccard, overlap coefficient, hypergeometric z |
| TIMING | P17-P21 | share and median gap of co-entries within 1, 5, 30 s |
| LEADLAG | P22-P23 | consistency and size of one wallet entering first |
| SLOT | P24-P25 | trades in the same or adjacent block slots |
| EARLY | P26-P28 | B0 z, raw co-early count, null expectation |
| TOD | P29-P30 | hour-of-day cosine and Jensen-Shannon distance |
| EDGE | G01-G06 | edges of other signals, common neighbors, path length (A and B only) |

Rows follow the pair-feature specification \[E-027\]. P09 uses the development window's standard deviations in every window \[E-034\].

**Configurations A, B, C.** In A (leave one signal out) the label signal's edge features and every behavior feature it contaminates are removed. In B (leave a tier out) tier 1 (swap, transfer, funder) is pooled as one label with all tier-1 edge features removed, or bundle is the label with all tier-1 edge features removed. **C is behavior only**: no edge feature at all \[E-028, E-034\]. Swap and bundle contaminate TIMING, LEADLAG, SLOT and EARLY, which are therefore removed when either is the label \[E-027\]. The ten modeling cells are C and A for four signals, B tier 1 (scored per signal) and B bundle. Edge features are inflated in A and B, because negatives are unlinked under every signal \[X-26\]. **Only C counts for the verdict.**

**Held-out signals.** Each configuration trains on development pairs and evaluates on later windows, so the label signal is held out of the features. Two checks accompany every cell: a wallet-disjoint row (validation pairs whose wallets were never in training) and a restricted evaluation (positives that co-trade within 30 s, against all negatives) that makes the co-trade condition symmetric \[E-027, E-028\].

**Metrics and inference.** The primary statistic is the AUPRC of B2 minus that of the best of A0, S0 and AS0 on the same pairs, at 10:1. AUPRC depends on the class ratio, so we compare differences, not levels \[E-034\]. We also report AUC, recall at 1% false-positive rate and coverage \[E-024\]. Intervals come from a paired bootstrap that resamples connected components of positive pairs and resamples negatives independently. The locked test uses 2,000 repetitions for the nine family cells \[E-034, X-31\]. A cell's one-sided p is the larger of its full-evaluation p and its restricted-evaluation p. Holm correction at 0.05 runs over nine cells (C, A and B for funder, transfer, bundle) \[E-034\]. H2 holds for a signal if its configuration C cell is supported \[E-034\]. A language-model comparison on ambiguous pairs is planned stretch work and is not reported here \[D66\].

### 4.3 RQ-c simulation (H3)

The simulation asks how much of the frozen model's separation survives if the operator changes one wallet of a linked pair. It is a simulation. It says nothing about real evasion, adaptive adversaries or any person \[E-042\].

**Four practices.** Each acts on the evader's wallet-token rows at a declared primary strength \[E-042\]:

- *size jitter*: multiplicative log-normal noise on trade size, sigma = 0.5;
- *delayed entry*: an independent uniform delay of up to 300 s on each first buy;
- *periodic address rotation*: a new address every 10 tokens, the pair scored by the mean over the evader's addresses (primary) or the maximum (observer's best case, a sensitivity) \[D64\];
- *fresh wallet*: only trades after a cut at half of the window's time span.

Each practice also has a three-point dose grid \[E-042\].

**Frozen models and design.** The models are the B2 models of the locked-test run: trained on development, configuration chosen on validation, **never re-fitted** \[E-042\]. The simulation runs on the validation window, which is already exposed \[X-28\], so it is exploratory by design \[E-042\]. One wallet of each positive pair, picked by a seeded coin flip, applies the practice. Its partner and all negatives stay untouched, and features are recomputed by the same code path as the control \[E-042\]. A symmetric sensitivity also perturbs one wallet of every negative pair. This separates an evasion effect from a general reaction to unusual profiles \[E-042\].

**Statistic and family.** The effect is the control AUPRC minus the perturbed AUPRC on the same pairs. A paired component bootstrap uses 1,000 resamples, and p = (1 + number of resamples with drop <= 0) / (resamples + 1). A practice is *supported* if its drop at the primary strength has a Holm-adjusted one-sided p below 0.05 over the four practices in the transfer cell (configuration C). A practice is *reversed* if recovery rises, which is an artifact check and not a finding. Funder and bundle cells, dose grids and the symmetric sensitivity are descriptive \[E-042\]. The delayed-entry reversal turned out to be an artifact of the qualifying-token rule \[E-043, X-43\].

## 5 Pre-registration and record-keeping

Every confirmatory result here comes from one run under a tagged protocol, and every window's exposure and every departure from plan is recorded.

**Freeze means tag.** Hypotheses, parameters, statistics and decision rules were committed and tagged before each confirmatory run. A later change is a dated deviation, never an edit under a tag \[RECORD\_KEEPING\_STANDARD\].

| Tag | What it froze | Confirmatory run |
| --- | --- | --- |
| `pre-minactivity`, `prereg-frozen` | pre-minactivity (10aaa78, 9 Oct 14:53): repository state before the placebo-only parameter rule (D28) was written, after development threshold sweeps had been run (E-012, E-013); prereg-frozen (c2d3fdb, 9 Oct 15:40): H1 design with placebo-only parameter rules, declared grid and Amendment A, set after the development contrast had been seen \[X-09, X-10, E-014\] | none |
| `validation-protocol` (fe918bf) | single validation run, classes and tiers | E-021, 9 Oct |
| `locked-test-protocol` (0e23556) | single locked-test run; no equivalence claim if MDE exceeds Delta | E-023, 9 Oct |
| `rqa-locked-test-protocol` (651e990), 20 Oct | H2 statistic, nine-cell Holm family, larger-of-two p, frozen model choices | E-034, 20 Oct |
| `rqc-simulation-protocol` (b22dd88), 2 Nov | four practices, strengths, family and gates | E-042, 2 Nov |

**Single guarded runs.** The RQ-a and RQ-c scripts refuse to run without a go string, a clean working tree and a HEAD equal to the tagged commit; the H1 script checks the go string only. All three refuse a second logged run, and each result file is written once \[E-021, E-023, E-034, E-042\]. The RQ-a and RQ-c runs were each preceded by a rehearsal on validation under a different go string, never logged; the RQ-a rehearsal reproduced all 1,105,122 saved cell-pair scores to 1e-6 \[E-035\]. Replays of E-034 and E-036 with `--no-log` reproduced the results exactly. The E-042 replay was killed for low memory before it finished, so its reproduction rests on the rehearsal and the real run agreeing exactly \[X-42\].

**Deviation log.** The deviation log has 54 entries (X-01 to X-54). By our count they are 23 protocol changes, 7 errors, 12 limitations, 1 reporting rule and 11 process lapses, and each records whether results had been seen. The ones that shape interpretation are:

- X-01 and X-02: the validation window had been inspected, and earlier text calling it untouched was wrong;
- X-04 and X-10: a biased first statistic and the switch to the size-adjusted one;
- X-25 to X-28: the fold change, inflated edge features, swap contamination and tuning on validation;
- X-31 and X-32: the bootstrap unit and four protocol corrections made before any test score existed;
- X-43: the delayed-entry artifact.

**Window exposure.** The table states what each window was exposed to.

| Window | H1 (RQ-b) | RQ-a (H2) | RQ-c (H3) |
| --- | --- | --- | --- |
| Development | everything; 1,921 logged exploratory development tests by 10 Oct (follow-up tests are logged separately); KOL contrast seen before the rules were fixed \[X-09\] | proxies, baselines, features, B1 and B2 out of fold, ablation, all exploratory \[E-024 to E-029\] | not used |
| Validation | **inspected** by exploratory tests before the freeze: anchored test, proxy models, deny-list effect, anchor counts \[X-01\]; then run once \[E-021\] | **tuned on** from 10 Oct (one of 3 B2 configurations per cell) and read again for sensitivity, offset and failure checks \[X-28, E-030 to E-032\] | simulation run here, already exposed, exploratory \[E-042\] |
| Locked test | counts, deny-list and placebo-only preparation only \[E-022\]; run once, underpowered \[E-023\] | labels and counts only \[E-033\]; scored once \[E-034\]; then exploratory secondary analyses on the same window \[E-036\]; no further confirmatory claim possible | not touched \[E-042\] |

The validation H1 run is therefore pre-registered but not blind. The locked test is the only window never inspected for H1, and it is underpowered \[X-01, X-03\]. For H1 we describe convergence of three windows with this exposure, not a clean validation result \[X-02\]. Seeds come from leaderboards dated after the first two windows \[X-18\].

**Independent verification.** Each result has a verify script that recomputes its quantities from PnL rows or raw sources without the producing code. We showed each script to fail on corrupted input, with a `--selftest` or `--corrupt` mode that damages scores, features or logged results \[E-033, E-036, E-042\]. Examples:

- The locked-test verifier recomputed 36 full and restricted rows with scikit-learn, re-implemented the bootstrap for 33 rows including all family cells, and checked Holm, classes and verdict \[E-034\].
- The simulation verifier rebuilt the rows of 720 sampled evader wallets from the raw PnL table \[E-042\].
- The pair-feature verifier recomputed P01 to P30 for 480 sampled pairs in plain Python with 0 mismatches \[E-027\].

Limits are stated in each script. The verifiers check scores and features, not model fitting, which rests on determinism and replay \[E-028\]. On 3 Nov the second author ran the E-034 and test-preparation verifiers on a clean checkout and read the model, feature, fold and matching code; his sign-off is conditional on three open questions (Section 10) \[X-21 second reading\].

Software and provenance. Python 3.14.0, numpy 2.5.3, pandas 3.0.6, scipy 1.18.1, scikit-learn 1.9.1 and duckdb 1.5.6. Every random draw is seeded from a CRC32 of the cell name. Derived tables carry SHA-256 hashes in the provenance file, and the exploration log has 1,921 rows (the preparation and run logs have 102, 118, 102 and 118). Rebuilt parquet files can hash differently from the originals even when their content is identical, so a reproduction check should compare content digests, not file hashes \[provenance; X-21 second reading\].

## 6 Results: H1 (RQ-b)

H1 asks whether KOL-anchored events have more recurring early wallets than size-matched placebo anchors. A recurrer is a wallet that entered a token before the anchor on at least 5 events. The primary statistic is the size-adjusted residual of log(recurrers + 0.5), fitted on the placebo pool against log events and log early crowd, and averaged as a log-ratio over each anchor's matched placebos. A value of 0 means no difference and a positive value means more recurrers than placebos. The primary cell is e = 15 minimum events, m = 5, events-matched arm, chosen by a placebo-only rule written before any confirmatory run \[E-014\].

The result is negative in all three windows. At equal size, KOL anchors have fewer recurrers than placebos. H1 is not supported in the predicted direction, and the H1 outcome tier is "none" in both confirmatory windows \[E-021\]\[E-023\]. Two limits apply to every number below. The validation window had been inspected by earlier exploratory tests before the H1 design was frozen (X-01). The seeds come from leaderboards dated after the development and validation windows, so they are hindsight-selected survivors (X-18).

What this section does not cover. RQ-b as written also asked how far ahead of the KOL the recurring wallets enter. The analysis plan had three stages: recurrence (this section), specificity of the recurring group, and lead time. Stages 2 and 3 were conditional on stage 1 and were not run on the confirmatory windows because stage 1 failed (X-22). The diagnostics in 6.4 are exploratory development reads. For orientation only, the raw early-entry profile on development has 71 anchors with a median of 156 recurrer wallets each, the median anchor has at least one recurrer before it in 97% of its events (at least three in 91%), and the median lead over the recurrers' before-events is 81 s with 45% within 60 s (148 s over all candidates' before-events) \[E-011\]; validation gives 53 s and 100 s \[E-011\]. These profiles are raw, not size-adjusted, so the size effect in Table 6.1b applies to them. Per-candidate testing was not pursued: with 823,953 tests a candidate can be flagged at BH q < 0.05 only if it was before the anchor on at least 24 shared events, even when it preceded the anchor on every one of them (r0 = 0.5) \[E-011\]. Two earlier designs were also negative. A premise pilot on nine high-gain wallets found none with a predecessor wallet recurring in 3 or more of 5 events (low power) \[E-003\]. A test of linked wallets of KOL anchors found no excess entry (mean excess -0.020 on development, -0.069 on validation, no anchor with BH q < 0.05); it also exposed the validation window (X-01) \[E-005\].

### 6.1 Primary cell by window

&#91;embedded content: Figure 2. results/threshold\_sweep.md, validation\_run.md, locked\_test\_run.md (primary cell, events arm); MDE from placebo\_diagnostics.md, validation\_prep.md, test\_prep.md \[E-016, E-021, E-023\]\]

| Window | Seed anchors at the primary cell (e >= 15 events) | Estimate (95% CI) | Class | Caveat |
| --- | --- | --- | --- | --- |
| Development (exploratory) | 70 \[E-016\] | -0.181 (-0.251, -0.113) \[E-016\] | deficit; 18 of 18 cells deficit \[E-016\] | contrast already seen when parameters were chosen (X-09); cannot support a confirmatory claim \[E-016\] |
| Validation (confirmatory, single run) | 83 \[E-021\] | -0.193 (-0.265, -0.125) \[E-021\] | deficit; 18 of 18 cells deficit \[E-021\] | window inspected by exploratory tests (X-01); MDE 1.154 \[E-020\] |
| Locked test (confirmatory, single run) | 49 \[E-023\] | -0.230 (-0.421, -0.056) \[E-023\] | deficit; 14 of 18 cells deficit; the four cells that include 0 are all at m = 4 \[E-023\] | underpowered, MDE 1.325 \[E-022\]; pool fit differs from development in every cell \[E-023\] |

On the development window the estimate means about 17% fewer recurrers at equal size \[E-016\]; the validation and test estimates correspond to about 18% and 21% fewer (exponentials of -0.193 and -0.230). The validation run was done once at the commit tagged `validation-protocol`, with input checksums recorded \[E-021\]. The locked test was run once at the tag `locked-test-protocol`, in the only window never inspected for H1 \[E-023\]. All three windows agree in sign and class at the primary cell. We report them side by side and do not pool them (X-03).

The secondary statistics on validation point the same way or are flat. The per-slot rate gives -0.276 and the crowd-matched arm -0.177 \[E-021\]. The raw count gives -0.029 (-0.148, +0.082) \[E-021\], which is flat; why it differs from the adjusted statistic is explained in Table 6.1b and the paragraph after it. The adjusted statistic is the declared primary, supported by the placebo-only scaling check (6.3).

Table 6.1b. The same data, three comparisons (e = 15, m = 5; log-ratio of anchors minus matched placebos, 95% interval) \[E-016, E-021, E-023\].

| Window | Matched on token count only (loose arm), raw count | Events-matched, raw count | Events-matched, size-adjusted (primary) |
| --- | --- | --- | --- |
| Development | +0.371 (+0.168, +0.566) | -0.010 (-0.125, +0.112) | -0.181 (-0.251, -0.113) |
| Validation | +0.318 (+0.143, +0.497) | -0.029 (-0.148, +0.082) | -0.193 (-0.265, -0.125) |
| Locked test | -0.048 (-0.317, +0.217) | -0.145 (-0.352, +0.054) | -0.230 (-0.421, -0.056) |

The three columns disagree, and the size-balance lines show why: seed anchors are bigger than ordinary wallets. Where placebos are matched only on token count (the loose arm), anchors have about 50% more events than their placebos on development and validation and about 30% more on the test window (log-ratio of events +0.422, +0.429 and +0.270), so they show an apparent excess of raw recurrers on development and validation; on the test window the raw count is flat. Matching on events and entry rank removes that imbalance and the raw count becomes flat, but the anchors then have a larger early crowd than their placebos (+0.120, +0.259 and +0.134 in log-ratio), so flat is not equal. The fitted residual adjusts for both events and crowd and gives a deficit in all three windows. A reader who looked only at a raw count would see an excess, no difference or a deficit depending on the matching, which is why the statistic was settled on placebo data alone before any confirmatory run (6.3) \[E-012, E-015, E-016, E-021, E-023\].

The locked test has 49 seed anchors and a placebo-only minimum detectable effect of 1.325 \[E-022\]. That is above the declared 25% margin, so the protocol allows no equivalence statement for this window \[E-022\]\[E-023\]. The test also depends on the grid: four of the six m = 4 cells do not separate from 0 \[E-023\]. The pool fit (log recurrers on events and crowd) differs from development in every cell, for example b\_crowd 0.25 to 0.62 against 0.72 to 0.80 on development \[E-022\]. We report that as an instability of the regime, not as something to correct. The locked test corroborates the sign and class of validation. It cannot carry the claim on its own.

### 6.2 Equivalence and what is ruled out

&#91;embedded content: Figure 3. Equivalence sensitivity tables in results/threshold\_sweep.md, validation\_run.md, locked\_test\_run.md (all 27 cells per window) \[E-016, E-021, E-023\]\]

The pre-registered rule has two parts. Equivalence within 25% needs the interval to lie inside the margin and the placebo-only MDE to be at most the margin \[E-020\]. On validation the MDE is 1.154, below the margin \[E-020\]. Two statements follow \[E-021\]:

- An excess of recurrers above 25% is ruled out on validation.
- Two-sided equivalence within 25% is not met. The smallest margin the interval supports is 1.304.

So validation excludes a large positive effect, but it does not show that KOL anchors and placebos are the same: the lower end of the interval (-0.265) lies beyond the margin (-0.223), so equivalence within 25% is not shown. On the locked test the same rule gives no equivalence statement, because the MDE exceeds the margin \[E-023\]. We therefore make the "excess above 25% ruled out" statement for validation only. The margin has no principled derivation (X-13), which is why the sensitivity curve is shown.

The size of the deficit depends on the cell and the window. The smallest margin the interval supports (rho\_min) is 1.304 at the primary validation cell and runs from 1.151 to 1.558 across the 27 validation cells; in the crowd arm at m = 4 it is 1.151 to 1.191, inside a 20% margin. On development the primary value is 1.285, and the events arm at m = 4 gives 1.200 to 1.214. On the test the primary is 1.523 and the range is 1.289 to 2.297 \[E-016, E-021, E-023\]. "18 of 18 cells show a deficit" is a statement about the sign. The size ranges from within about 15 to 20% to about a factor of two.

### 6.3 Calibration of the statistic

&#91;embedded content: Figure 4. Null-contrast tables in results/placebo\_diagnostics.md, validation\_prep.md, test\_prep.md, section 3 (declared grid cells) \[E-014, E-020, E-022\]\]

Before any confirmatory run, a placebo-versus-placebo null was built from pseudo-seeds drawn from the real KOL bins and compared with bin-matched placebos \[E-014\]. The null contrast is centered on 0 within +-0.006 \[E-014\]. The bootstrap false-positive rate over the nine grid cells is 3% to 9% on development (9% at the primary cell), above the nominal 5% at the top of the range, from 100 draws per cell \[E-014\]. The development MDE is 1.125 \[E-014\]. Two problems found in this step were corrected before validation: an error in the size-balance diagnostic (X-05) and a missing eligibility rule for anchors without earlier buyers (X-06).

The calibration also settled which statistic is primary. The first sweep divided by the arithmetic mean of the placebos, which is biased negative under the null, and its numbers are superseded (X-04) \[E-012\]. A placebo-only scaling check then found that the recurrer count does not scale in proportion to events and crowd: the slopes are 1.34 to 1.42 on events and 0.73 to 0.79 on crowd \[E-015\]. A raw or per-slot comparison is therefore size-confounded, and the primary became the placebo-fitted residual (Amendment A, X-10). That change came after the development contrast had been seen, though its evidence was placebo-only (X-10). The null is calibrated for a log-linear model, and anchors share tokens. A quadratic fit in the same covariates gives -0.184 against -0.181, so the functional form is not what drives the result \[E-017\].

### 6.4 Diagnostics that look for the cause

All of this section is exploratory, on the development window, after the H1 contrast had been seen. None of it changes a class. It rules out some explanations and leaves the cause open.

- **Timing and functional form \[E-017\].** KOL anchors enter at the same entry percentile (-0.002) and slightly earlier in age (-0.21, interval includes 0) \[E-017\]. The timing imbalance predicts a gap of -0.001 against the measured -0.181, and a quadratic fit gives -0.184 \[E-017\]. Entering the timing terms into the placebo fit moves the estimate from -0.181 to -0.133 (-0.204, -0.067), about a quarter smaller and still a deficit; residual deciles also show some non-linearity at the low end \[E-017\]. Neither fully explains the deficit.
- **Specificity of the recurring group \[E-018\].** Own-anchor minus placebo is -0.001 to +0.007, and own minus other KOLs is +0.016 to +0.030, all intervals including 0 \[E-018\]. The Jaccard overlap between KOLs is 0.13 to 0.14, below the KOL-to-placebo overlap of 0.19 to 0.22 \[E-018\]. The recurring wallets look like a general early-buyer pool, not a KOL-specific group. The group of an anchor's first-half recurrers is clearly early on second-half events (before-share 0.65 to 0.69), but so are other KOLs' groups (0.64 to 0.66) and placebos' groups (0.65 to 0.69) \[E-018\].
- **Counting groups instead of addresses \[E-037\].** With recurrers counted as signal-linked groups, the estimate is -0.180 (-0.247, -0.116) against -0.181 at address level, a difference of +0.000 (-0.010, +0.010) \[E-037\]. All 18 cells stay a deficit. Counting groups gives no sign that rotation among wallets linked by funder, bundle or transfer explains the gap. Dropping the ten most-recurring groups gives a deeper deficit, -0.240 (-0.341, -0.146). The pre-declared group-size control was raised (earlier groups of seed anchors are about 0.4% smaller than placebos', log-difference -0.004), so the group-level result is somewhat harder to read; the estimate itself is unchanged (+0.000) \[E-037\].
- **Repeat followers \[E-038\].** Repeat wallets entering after the anchor are at placebo level, +0.032 (-0.101, +0.171) \[E-038\]. The shortfall concerns wallets entering before the KOL wallet only. This is not a positive control, since no excess was found. At a one-hour horizon followers are +0.131 (-0.001, +0.266), and the first-hour crowd after seed anchors is about 12% larger than after placebos (+0.111, interval +0.019 to +0.201), with a paired difference between predecessors and followers of +0.213 (+0.095, +0.336) \[E-038\]. This is the only positive-direction signal among the follow-ups; it is exploratory and not a primary result.
- **Dilution by a transient crowd \[E-039\].** The time-adjusted first-time share is lower before seed anchors, -0.0115 (-0.0168, -0.0062) \[E-039\], and refitting with turnover covariates deepens the deficit to -0.2143 (-0.2835, -0.1492) \[E-039\]. A more transient earlier crowd does not explain it.

Trade size and token type were not examined \[E-017\], and rotation through unlinked wallets is not measured here \[E-037\]. The cause of the deficit stays open.

&#91;embedded content: Figure 5. Equivalence sensitivity tables, events and crowd arms (18 cells per window), in results/threshold\_sweep.md, validation\_run.md, locked\_test\_run.md \[E-016, E-021, E-023\]\]

The grid panels show 18 of 18 deficit cells on validation and 14 of 18 on the locked test \[E-021\]\[E-023\].

### 6.5 What the statistic can see

&#91;Figure: planted-effect detection by number of planted recurrers, and the statistic's response to rotation of the existing crowd; proposed addition, not in PAPER\_OUTLINE.md Fig 2 to 5\]

A planted-effect check (exploratory, development window, placebo anchors only) asks how large a real recurring group must be for the frozen statistic to report it \[E-041\]. The median pseudo-seed has 158 recurrers \[E-041\]. Twenty planted recurrers, each on 40% of events, are detected in 94% of draws (mean contrast +0.144), 12 in 66% and 5 in 21% \[E-041\]. At 80% of events per planted wallet, 20 planted wallets are detected in only 61% of draws (mean contrast +0.093), below the 80% criterion fixed in advance, so detection is not monotone in the planted share; we do not explain that \[E-041\]. The H1 result therefore speaks to large recurring groups of about 20 wallets entering on 40% of events and says little about smaller groups or other patterns.

Rotation acts in the other direction. If the same slots sit behind rotating addresses, the recurrer count is unchanged and the detected excess is at most 1% \[E-041\]. If 10% of the already-early slots move to fresh addresses, the contrast is -0.151, and 25% gives -0.421 \[E-041\], against a measured -0.181 \[E-016\]. A count of addresses is blind to a recurring group that rotates addresses and falls with address churn among wallets that are already early. A deficit of this size is compatible with modest rotation. It is not evidence that rotation occurs: E-039 found a lower share of new wallets before seed anchors, which points away from dilution but does not test rotation of established wallets \[E-041\]. Planted wallets are independent of tokens and timing, and real ones are not \[E-041\].

## 7 Results: RQ-a (H2)

H2 is supported for transfer-linked pairs only: in the locked test a behavior model fixed beforehand beat the best label-free baseline for transfer, and did not for funder or bundle \[E-034\]. H2 asks whether a gradient-boosting model (B2) on behavioral pair features separates signal-linked wallet pairs from hard co-trader negatives better than the best label-free baseline. Four limits apply to every number below. The positives are pairs linked by a public signal (funder, transfer, bundle), a proxy for common control and not proven same-owner pairs; swap is a labeled case only and never enters a headline \[E-027, X-27\]. The linkable population is small (about 12% of wallets) and bot-heavy \[E-002\]. The data are one platform and one period, and the negatives are hard co-traders (same token, first buys within 30 s, linked by no signal), stratified on the less active wallet's activity only \[E-024\]. The validation window was used to choose among three B2 configurations per cell, so validation numbers are hold-out reads exposed to model choice, not clean confirmation \[X-28\]. The second author has read the model, feature, fold and matching code and re-run the E-034 and test-preparation verifiers; his sign-off awaits three questions (Section 10) \[X-21\]. Configuration C (behavior only) is the only configuration that counts; A and B carry edge features inflated by the negative sampler \[X-26\]. We compare differences against the baseline on the same pairs, never AUPRC levels across windows, because development is scored at about 3:1 and validation and test at 10:1 \[X-25, E-028\].

### 7.1 Baselines

Early-buyer co-occurrence (B0, a permutation-null score) is weak. Its development AUC is 0.610 for funder, 0.622 for transfer and 0.562 for bundle \[E-024\]. The bare indicator "score defined" already has AUC 0.57 to 0.65, and among covered pairs B0 is at or below chance (funder 0.25, transfer 0.42, bundle 0.46) \[E-025\]. B0's AUC is therefore a coverage effect: co-entry does not separate linked pairs from co-traders, who are co-early by construction \[E-025\]. The naive shared-token count is similar (AUC 0.554, 0.645, 0.524 for funder, transfer, bundle) \[E-026\].

Label-free similarity of activity and trade size is a much stronger bar. The combined score AS0 reaches development AUC 0.909 (funder), 0.812 (transfer) and 0.781 (bundle) on the 10:1 baseline pair sets \[E-026\]; on the out-of-fold sets of the B2 comparison (about 3:1) AS0 has AUC 0.908, 0.806 and 0.778, see 7.2. It beats B0 by +0.19 to +0.30 AUC across funder, transfer and bundle, and it beats the better single baseline (A0 or S0) by only +0.015 to +0.027 \[E-026\]. For transfer the gain over S0 alone is +0.017 and its interval includes 0 \[E-026\]. Recall at 1% FPR is 0.15 to 0.33, and the ranking is stable across activity floors and the template filter (the recall is not: at floor 1 it falls to 0.05 to 0.10) \[E-026\]. The reading is that linked wallets are alike in activity and order size, as if one script ran them. AS0 is the best baseline in every full evaluation on development, validation and the locked test \[E-028, E-034\].

The graph heuristic B1, which uses only edges of other signals, is far below AS0 for funder and transfer and below it for bundle on development and validation: development AUPRC 0.22 to 0.40 \[E-028 step 1\] and validation AUPRC 0.09 to 0.45 across the funder, transfer and bundle cells (full, restricted and wallet-disjoint evaluations) \[E-028 step 2b\]. B1's inputs are inflated in its favor (X-26), so its weakness is not a sampler artifact \[E-028\]. \[Figure: baselines, AUC and recall at 1% FPR per signal for naive, B0, A0, S0, AS0, B1 and B2; PAPER\_OUTLINE Fig 6.\]

### 7.2 B2 on development and validation

On development (3 wallet-disjoint folds, out of fold, selected by grid and so optimistic), B2 in configuration C beats AS0 for every signal. The AUPRC difference is +0.165 for funder, +0.204 for transfer and +0.207 for bundle, all with paired 95% intervals above 0; AUC is 0.966, 0.959 and 0.871 against 0.908, 0.806 and 0.778 \[E-028 step 1\]. In the restricted evaluation (co-trading positives only) the differences are +0.146, +0.127 and +0.209, so the gain is not explained by the co-trade qualification artifact on development \[E-028 step 1\].

On the later validation window, with B2 trained on all development pairs and scored at 10:1, the differences are +0.334 (funder), +0.406 (transfer) and +0.306 (bundle), again all with intervals above 0. AUC is 0.965, 0.966 and 0.962 against 0.884, 0.739 and 0.873 for AS0 \[E-028 step 2b\]. The restricted evaluation gives +0.319, +0.296 and +0.308. On wallet-disjoint pairs (no wallet among the cell's development training wallets) it gives +0.326, +0.471 and +0.279 \[E-028 step 2b\]. The three candidate configurations differ by at most 0.01 AUPRC on validation \[E-028 step 2b\]. Table 5 sets the three windows side by side.

**Table 5. B2 minus best label-free baseline (AS0), AUPRC, configuration C. Full evaluation with 95% interval, then restricted evaluation.**

| signal | development (out of fold, about 3:1) \[E-028 step 1\] | validation (10:1, tuned on, X-28) \[E-028 step 2b\] | locked test (10:1) \[E-034\] |
| --- | --- | --- | --- |
| funder | +0.165 \[+0.130, +0.211\]; +0.146 | +0.334 \[+0.277, +0.388\]; +0.319 | +0.278 \[+0.155, +0.432\]; +0.140 |
| transfer | +0.204 \[+0.103, +0.343\]; +0.127 | +0.406 \[+0.184, +0.491\]; +0.296 | +0.604 \[+0.228, +0.627\]; +0.569 |
| bundle | +0.207 \[+0.170, +0.271\]; +0.209 | +0.306 \[+0.275, +0.336\]; +0.308 | +0.168 \[+0.005, +0.537\]; +0.164 |

Descriptively, funder and bundle are smaller on the test than on validation and transfer is larger; no pooled inference is made \[E-036\].

### 7.3 Confirmatory locked test

The pre-registered family has nine cells: configurations A, B and C for funder, transfer and bundle (B uses tier 1 for funder and transfer). B2 was fixed before the window (14 Feb to 2 Mar 2025) was read: trained on development, configuration chosen on validation. The test was run once. The statistic is the AUPRC difference against the best of A0, S0 and AS0 at 10:1. The p-value of a cell is the larger of the full-evaluation and restricted-evaluation one-sided p-values, followed by Holm at 0.05 over nine cells \[E-034, X-32\]. A cell therefore passes only if the restricted evaluation also excludes zero.

**Table 6. Confirmatory family of nine cells \[E-034\].**

| cell | difference, full \[95% CI\] | restricted \[95% CI\] | p (larger of two) | Holm-adjusted p | class |
| --- | --- | --- | --- | --- | --- |
| C: funder | +0.278 \[+0.155, +0.432\] | +0.140 \[-0.052, +0.311\] | 0.0805 | 0.3218 | not supported |
| **C: transfer** | **+0.604 \[+0.228, +0.627\]** | **+0.569 \[+0.024, +0.625\]** | 0.0035 | **0.0210** | **supported** |
| C: bundle | +0.168 \[+0.005, +0.537\] | +0.164 \[-0.016, +0.554\] | 0.0550 | 0.2749 | not supported |
| A: funder | +0.253 \[+0.121, +0.419\] | +0.117 \[-0.093, +0.290\] | 0.1224 | 0.3223 | not supported |
| A: transfer | +0.617 \[+0.325, +0.648\] | +0.604 \[+0.218, +0.661\] | 0.0005 | 0.0045 | supported |
| A: bundle | +0.314 \[+0.174, +0.559\] | +0.310 \[+0.163, +0.571\] | 0.0005 | 0.0045 | supported |
| B (tier 1): funder | +0.256 \[+0.067, +0.438\] | +0.130 \[-0.165, +0.358\] | 0.1779 | 0.3223 | not supported |
| B (tier 1): transfer | +0.473 \[+0.306, +0.508\] | +0.357 \[+0.106, +0.412\] | 0.0005 | 0.0045 | supported |
| B: bundle | +0.143 \[-0.031, +0.527\] | +0.139 \[-0.055, +0.540\] | 0.1074 | 0.3223 | not supported |

Four of nine cells pass Holm (transfer in A, B and C; bundle in A only; funder in none) \[E-034\]. Only the three configuration C cells count for the H2 verdict. The A and B passes are not behavioral gains, because their edge features are inflated by the negative sampler \[X-26, E-034\]. **H2 is supported for transfer only: in configuration C, a model fixed beforehand separated transfer-linked pairs from hard co-trader negatives better than the best label-free baseline (AUPRC difference +0.604, Holm-adjusted p 0.021) \[E-034\].** H2 is not supported for funder (adjusted p 0.322) or bundle (adjusted p 0.275) \[E-034\]. These two cells fail because the restricted evaluation's interval includes 0 and the rule takes the larger of the two p-values \[E-034\]. We report this as is. It is not a failure of the test, and no cell was rerun \[E-034\]. Every AUPRC-difference point estimate is positive in the full, restricted and wallet-disjoint evaluations \[E-034\]; the AUC picture is less uniform (Table 6b). A token-cluster bootstrap check agrees for funder and transfer (p 0.001); bundle C is borderline (lower bound -0.000, p 0.028) \[E-034\]. The result is for one window with a regime shift at its end, and the score is a ranking of pairs, not a recovery rate of owners \[E-034\].

Table 6b. Locked test, configuration C, full evaluation at 10:1: levels and operating points beside the difference \[E-034\].

| signal | positives | B2 AUPRC | AS0 AUPRC | B2 AUC | best-baseline AUC | B2 recall at 1% FPR | B2 recall at 5% FPR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| funder | 10,000 | 0.738 | 0.460 | 0.954 | 0.869 | 0.401 | 0.805 |
| transfer | 5,468 | 0.860 | 0.256 | 0.974 | 0.691 | 0.665 | 0.909 |
| bundle | 9,994 | 0.608 | 0.440 | 0.894 | 0.898 | 0.358 | 0.573 |

Differences hide levels. For funder and transfer B2 has the higher AUC. For bundle its AUC (0.894) is slightly below the best baseline's (0.898) although its AUPRC is higher; the AUPRC difference is +0.168 with an interval of +0.005 to +0.537, and bundle C does not pass. At a 1% false-positive rate B2 recovers 40% (funder), 67% (transfer) and 36% (bundle) of linked pairs, and 81%, 91% and 57% at 5%; these are ranking measures on proxy labels, not recovery rates of owners. Part of the transfer difference is the baseline falling (a descriptive comparison across windows with different pair sets): AS0's transfer AUPRC is 0.420 on validation and 0.256 on the test (and 0.688 on development, scored at about 3:1 and not comparable), against B2's 0.860 on the test \[E-028, E-034\]. The transfer interval (+0.228 to +0.627) is wide and skewed, resting on 5,468 positives of which 2,916 are co-trading pairs \[E-033, E-034\]. The wallet-disjoint evaluation (descriptive; no wallet from the cell's development training set) gives +0.358 \[+0.209, +0.481\] for funder, +0.605 \[+0.253, +0.640\] for transfer and +0.161 \[+0.017, +0.532\] for bundle on the test, and +0.326, +0.471 and +0.279 on validation \[E-028, E-034\].

### 7.4 Robustness

**Activity floor and template filter.** On validation, the configuration C gain stays between +0.274 and +0.549 across the eight variants (floor 1, 3, 5, 10, each with the template filter off and on), with every interval above 0. The pre-written rule gives STABLE for funder, transfer and bundle on validation, the window the configuration was chosen on \[E-030, X-28\]. The thinnest margin is a lower bound of +0.083 (transfer, floor 10), and the restricted funder gain at floor 1 falls from +0.319 to +0.223 \[E-030\]. The template filter changes the gain by about 0.01 at the primary floor, but it is a heuristic of unknown recall \[E-030\].

**Bucket offset.** B2's score and its separation of positives from negatives do not depend on the 30-second offset used to draw negatives. AUC differences are -0.001 to +0.000 on validation, and the Kolmogorov-Smirnov distance is 0.003 to 0.008. This includes the offsets 7 s and 22 s never used in training \[E-031\].

**Locked-test secondaries (exploratory, after the confirmatory result; they cannot change a class).** Across the same eight variants, transfer's difference ranges from +0.541 to +0.655 and the rule gives STABLE (smallest lower bound +0.048 in the full evaluation) \[E-036\]. In the co-trading-restricted evaluation, which the confirmatory rule also requires, the transfer interval includes 0 in 2 of the 8 variants (floor 3, and floor 10 with the template filter) \[E-036\]. Funder (+0.162 to +0.565) and bundle (+0.112 to +0.348) are positive in every variant but FRAGILE by the E-030 rule: the smallest lower bounds are -0.070 for funder (floor 10) and -0.001 for bundle (floor 5 with the template filter) \[E-036\]. The offset check is again offset-free (AUC differences -0.001 to -0.004, KS at most 0.014) \[E-036\]. Variant intervals use 500 repetitions, not 2,000 \[X-33\]. The funder and bundle non-support should therefore be read as "not shown at floor 5 in this window". These results are a limit on that non-support, not a rescue of it \[E-036\].

&#91;embedded content: Figure 7. results/rqa\_test\_secondary.md, section 1, full evaluation, configuration C \[E-036\]\]

**Size-matched negatives (development).** With unlinked negatives matched to the positives on trade-size gap, the size-gap KS is 0.036, 0.022 and 0.028 (funder, transfer, bundle). S0's AUC falls to 0.514, 0.489 and 0.506 against 0.820, 0.789 and 0.705 on the primary negatives \[E-040\]. The gain remains in all three signals: +0.331 \[+0.279, +0.385\] (funder), +0.332 \[+0.181, +0.474\] (transfer) and +0.274 \[+0.220, +0.337\] (bundle), against +0.165, +0.204 and +0.207 on the primary negatives \[E-040\]. The larger matched difference is mostly the best baseline collapsing, and transfer loses the most AUC (0.959 to 0.917), so part of its separation did lean on size \[E-040\]. Only median size is matched, and this is development with the X-25 folds \[E-040\].

### 7.5 What drives the gain, and what the model measures

**Group ablation (development, exploratory).** For funder and transfer, which have no shared-trade label construction, the gain is spread over redundant groups. Leaving out any single group costs at most about 0.03 AUC (largest 0.032, transfer without size). Alone, trade size gives AUC 0.933 (funder) and 0.910 (transfer), shared-token overlap 0.918 and 0.891, time of day 0.895 and 0.779, and activity 0.895 and 0.893. Timing, lead-lag, same-slot and early-entry features alone are weak (0.38 to 0.71) \[E-029\]. For bundle, trade size carries the gain: size alone gives 0.855, and without size AUC is 0.783, level with AS0 at 0.778 \[E-029\]. Funder positives show the same near-identical-script profile as bundle (same trade-size IQR in 33.5% of funder and 30.8% of bundle positives against 0.7 to 0.8% of negatives), so this is not shown to be construction \[E-029\].

&#91;embedded content: Figure 8. results/ablation\_dev\_read.md, full evaluation, configuration C (funder, transfer, bundle) \[E-029\]\]

**Failure analysis (validation, group statistics only).** The 100 highest-scoring negatives per cell are near-twins of linked pairs: median absolute log activity ratio 0.087, 0.096 and 0.000 (funder, transfer, bundle) against 1.674, 1.372 and 1.744 for all negatives. Hour-of-day cosine above 0.999 holds in 64.0%, 27.0% and 89.0% of them against 0.7%, 0.4% and 0.7% \[E-032\]. The 100 lowest-scoring positives are asymmetric or uncovered: median absolute log activity ratio 2.435, 1.298 and 2.035 against 0.231, 0.258 and 0.182; hour-of-day cosine median 0.466, 0.611 and 0.405 against 0.985, 0.907 and 1.000; median shared tokens left 0, 2 and 0 \[E-032\]. The locked test repeats the pattern: for funder the top negatives have a median log activity ratio of 0.146 against 0.182 for all positives, and the bottom positives are mostly undefined on timing (defined for 35% of funder, 8% of transfer and 0% of bundle) \[E-036\].

A high B2 score therefore means the two wallets behave like one script (similar activity, trade size and daily schedule). Linked wallets with different roles score low, and unlinked look-alike co-traders score high. Some of those negatives may be related through something the signals do not record, which no model result can remove \[E-032\]. B2 measures same-script similarity, not common control or ownership \[E-032, E-034\].

Distinctiveness of behavior (exploratory; trained on development, scored on validation). Two checks ask whether behavior is distinctive at all, before any signal label is used \[E-006, E-007\]. Each eligible wallet's tokens are split into two halves, and the halves are matched among 3,000 candidates. The other half is the top-ranked match for 27.9% of wallets (interval 26.3% to 29.6%; chance 0.03%), is in the top 10 for 60.1%, and the mean reciprocal rank is 0.389. With 500 candidates top-1 is 51.6%. It rises with activity: 23.0% for wallets with 40 to 79 tokens, 33.3% for 80 to 199 and 48.4% for 200 or more. Interleaving the halves, an easier bound, gives 77.4%. Second, a model trained on same-wallet halves and applied to signal-linked pairs against co-trader negatives has AUC 0.940 (funder), 0.790 (transfer), 0.681 (swap) and 0.659 (bundle); activity alone gives 0.689, 0.535, 0.372 and 0.389, and with the deny-list and template filter the values are 0.921, 0.798 and 0.783 for funder, transfer and bundle \[E-007\]. The swap row rests on 19 clusters (interval 0.530 to 0.999) and the transfer interval is 0.770 to 0.922, so the cross-wallet rows are read as direction \[E-007\]. These are measures of how distinctive behavior is within one slice, using matched halves of the same wallet; they identify no person. \[CHECK Walker: dual-use framing of the same-wallet result; wording follows RQA\_WORDING.\]

### 7.6 Construction artifacts found and disclosed

The evaluation had artifacts, found by us after designing it. X-25 and X-26 were found before any model was fitted; X-27 was found by an ablation after the first model's swap result; X-43 was found after the simulation run \[E-027 to E-029\].

- **Co-trade qualification.** The qualifying token is excluded for 100% of negatives but only 57.8% (funder), 73.8% (transfer) and 76.8% (bundle) of positives. Timing features are defined for 33.8, 69.8 and 30.1% of positives against 10.1, 34.7 and 16.0% of negatives \[E-027, X-23, X-24\]. One overlap feature (P16) is undefined for 25.6% of positives (all signals pooled, swap included) against 1.9% of negatives. On validation the qualifying token is excluded for 49.5, 60.9, 86.2 and 96.5% of funder, transfer, bundle and swap positives against 100% of negatives, and timing features are defined for 32.7, 62.0 and 35.7% of positives against 11.0, 25.8 and 8.2% of negatives \[E-027, E-028\]. The restricted evaluation controls this. The gain survives it on development and validation; on the locked test the restricted evaluation is where the funder and bundle cells fail \[E-028, E-034\].
- **Edge-feature inflation.** Negatives are unlinked under every signal, so edge indicators are 0 for all of them, which inflates configurations A and B only \[X-26\]. Only C is read as behavioral, and the A and B passes in Table 6 are excluded from the verdict \[E-034\].
- **Swap positives.** Swap positives share one transaction, so every behavior group separates them (one-group-only AUC at least 0.985) and 96.4% have a near-identical hour-of-day profile against 1.5% of negatives \[E-029, X-27\]. Overlap was suspected and ruled out as the carrier: swap AUC is 0.998 without it \[E-029\]. Swap is reported as a labeled case only.
- **Development folds.** The specified connected-component folds cannot exist, so three wallet-disjoint folds drop straddling pairs, keeping all positives but losing about two thirds of negatives (about 3:1) \[X-25\]. Development AUPRC levels are not compared with validation or test.
- **Other disclosed lapses.** The first offset-check run was not reproducible because of row order \[X-30\]. The locked-test protocol text had four corrections before any test score existed \[X-32\]. Some secondary runs were stopped and restarted before any number was seen \[X-33\].

Table 5 and the nine-cell family (Table 6) are the evidence for H2. The model's gain is an association with strongly self-similar wallet pairs in a bot-heavy proxy population, and the confirmatory result holds for transfer only.

## 8 Results: RQ-c (H3)

In this exploratory simulation, for transfer-linked pairs, four simple evasion practices do not lower the recovery of the frozen behavior-only model in this window, apart from a statistically supported but tiny drop for size jitter \[E-042\]. For funder- and bundle-linked pairs, which were descriptive only, fresh wallet and address rotation do lower the score and many pairs become unscorable (8.5).

### 8.1 Design

H3 asks whether four simple practices (size jitter, delayed entry, address rotation, fresh wallet) lower the recovery of linked wallet pairs by the frozen model; the design is in section 4.3. One wallet of each positive pair applies the practice, its partner and all negatives stay untouched, the pair features are recomputed by the same code as the control, and the drop is AUPRC(control) minus AUPRC(perturbed) on the same pairs, with a paired component bootstrap and Holm correction over the four practices at 0.05 \[E-042\]. It was run once on the validation window, which is already exposed to model choice (X-28), so the result is exploratory; the locked test was not touched \[E-042\].

### 8.2 Primary result

Table 8.1 shows the primary cell: transfer-linked pairs, configuration C, control AUPRC 0.826 \[E-042\]. A positive drop means recovery falls.

| Practice (primary strength) | Drop in AUPRC \[95% CI\] | Holm-adjusted p | Verdict |
| --- | --- | --- | --- |
| Size jitter (sigma 0.5) | +0.006 \[+0.003, +0.013\] | 0.0040 | supported, tiny |
| Delayed entry (up to 300 s) | -0.017 \[-0.061, -0.006\] | 1.0000 | reversed |
| Address rotation (10 tokens per address) | -0.017 \[-0.066, +0.011\] | 1.0000 | not supported |
| Fresh wallet (cut at half the window) | +0.004 \[-0.069, +0.118\] | 1.0000 | not supported |

All values from \[E-042\]. Jitter is the only practice with a supported drop, and it is under one percentage point of AUPRC; the dose grid moves it from +0.002 at sigma 0.25 to +0.016 at sigma 1.0 \[E-042\]. The fresh-wallet cell dropped 1,345 of 10,000 pairs (8,655 kept), and its control AUPRC on the kept pairs is 0.824, not 0.826 \[E-042\]. Scoring rotation by the maximum over the evader's addresses (the observer's best case, biased upward by construction) gives drops of -0.074 (-0.159, -0.032) for transfer, -0.002 (-0.021, +0.017) for funder and -0.012 (-0.018, -0.005) for bundle; a negative drop there is expected and is not a finding \[E-042\].

The rotation and fresh-wallet intervals are wide (rotation reaches +0.011, fresh wallet reaches +0.118), so for those two practices the result makes no claim either way \[E-042\].

### 8.3 The delayed-entry reversal is a pair-construction artifact

Delayed entry raised recovery (drop -0.017, and -0.042 at a delay of up to 3,600 s) \[E-042\]. We diagnosed this from the saved artifacts before quoting it \[E-043\]. The refitted model reproduces the saved control and perturbed scores exactly, so the recomputation is not at fault \[E-043\].

The rise does not come from lead-lag behavior, which was the hypothesis declared in advance. Perturbing only the lead-lag features lowers recovery (+0.0119), while perturbing only the overlap features (-0.0101) or only the timing features (-0.0099) raises it \[E-043\]. It sits entirely in the 22.6% of pairs whose shared-token count grew: perturbing only those 2,261 pairs gives -0.0197 \[-0.0778, -0.0090\], whereas the 73.2% with an unchanged count give +0.0001 \[-0.0059, +0.0208\] \[E-043\].

The likely mechanism is that the pair features exclude from every shared-token feature the one token that qualified the pair as co-traders (first buys within 30 s; X-43). A random delay of up to 300 s usually pushes that token's gap beyond 30 s, so the token is no longer excluded and returns to the shared set. The frozen model reads the larger overlap as evidence of a link. This mechanism is inferred from the split and from a median change of +1 shared token, not checked token by token \[E-043\]. We therefore report the delayed-entry row as a construction artifact (X-43), not as a finding about evasion. On pairs the delay does not touch this way, there is no detectable effect \[E-043\].

### 8.4 Do rotation and fresh wallet carry the artifact?

We checked both rows for the same route \[E-044\]. They do not carry it in the same form: under rotation and fresh wallet a pair's shared-token set can only shrink, so no subset has a larger set, and for fresh wallet no pair had an increase \[E-044\]. Every total drop reproduced E-042 exactly \[E-044\].

For transfer rotation (-0.0172 \[-0.0555, +0.0107\]) no feature group is the route; perturbing only the overlap group gives +0.0275, which runs the other way \[E-044\]. A small rise is concentrated in pairs with 5 or more addresses (11.2% of pairs): -0.0210 \[-0.0319, -0.0051\]. Pairs with 2 to 4 addresses give +0.0038 \[-0.0537, +0.0250\] \[E-044\]. We cannot explain this rise and make no claim from it. For transfer fresh wallet (+0.0035 \[-0.0649, +0.0997\]; 200 bootstrap resamples here against 1,000 in E-042, hence the different interval) the total is indistinguishable from zero and no group explains it \[E-044\]. One caveat remains: the exclusion rule was not tested directly for rotation, since a block without a qualifying token keeps all its shared tokens, a possible small contamination not isolated here \[E-044\].

### 8.5 Symmetric sensitivity

When the same practice is also applied to one wallet of every negative pair, the drops are +0.005 for jitter, +0.112 for delayed entry, +0.110 for rotation and +0.210 for fresh wallet \[E-042\]. This is descriptive. It suggests the frozen model reacts to unusual profiles in general, not specifically to a linked pair being disguised; in the primary design only linked pairs are changed, and the effects there are small \[E-042\]. Since delayed entry also changes the shared-token set of negatives, the symmetric delay figure may carry the same construction caveat. This is our inference and was not tested: E-043 analyzed the positive pairs only. The funder and bundle cells are also descriptive. Fresh wallet lowers bundle-linked recovery most (+0.121, with 3,947 of 10,000 pairs dropped), and the funder and bundle fresh-wallet drops run mainly through pairs whose shared-token set shrinks, which is the intended effect of that practice \[E-042, E-044\].

Funder and bundle rows (descriptive, no Holm correction) \[E-042\]. For bundle-linked pairs three of the four practices lower the score with an interval above 0: fresh wallet +0.121 (+0.079, +0.170), rotation at 5 tokens per address +0.073 (+0.054, +0.092), rotation at the primary strength +0.028 (+0.021, +0.037) and jitter +0.016 (+0.012, +0.020); delayed entry raises it (-0.031 \[-0.036, -0.026\]), and we did not test whether the delay artifact explains that. For funder-linked pairs fresh wallet gives +0.049 (+0.013, +0.084), and +0.178 (+0.016, +0.346) when the cut is moved to 0.75 of the window. Funder rotation is inconclusive (+0.021 \[-0.006, +0.060\]). The statement "no supported drop" therefore belongs to the transfer cells that carried the pre-specified test, and it should not be read for funder or bundle. Fresh wallet also removes pairs from scoring: 1,345 of 10,000 transfer pairs, 4,434 funder pairs and 3,947 bundle pairs have no trades after the cut and cannot be scored. A fresh-wallet evader is therefore invisible to this pipeline for about 13%, 44% and 39% of pairs, which the AUPRC drop does not count. Timing and slot features are undefined for a large share of perturbed pairs (37% to 83%, depending on practice and signal) \[E-042\].

### 8.6 What this does and does not show

It shows that, for transfer-linked pairs in configuration C, these four practices, at our assumed strengths, applied to one wallet of a pair, do not produce a supported drop in recovery of this frozen model in this window, apart from a tiny one for jitter \[E-042\]. It does not show that evasion does not work in practice. Specifically:

- **Simulation, not observed evasion.** The practices, strengths and evader rule are our assumptions; no real evader was observed \[E-042\].
- **Frozen model, non-adaptive evader.** The model was not re-fitted on perturbed data, and the evader does not respond to the model, so adaptive adversaries and adaptive defenders are out of scope \[E-042\].
- **One draw, one window.** There is one random draw of evaders and noise, one validation window already exposed to model choice (X-28), configuration C only, proxy labels and a bot-heavy subset \[E-042, E-044\].
- **Wide intervals.** For rotation and fresh wallet the intervals include both a sizeable drop and a rise, so these rows say nothing either way \[E-042\].
- **Unexplained rise.** The small transfer rotation rise in pairs with 5 or more addresses is not explained \[E-044\].
- **Replay not completed (X-42).** The replay was stopped by the system for low memory; reproduction rests on a full-size rehearsal and the real run agreeing exactly, and on the independent verifier passing \[E-042\].
- **A drop measures reliance, not adversary effort.** It shows how much the frozen model leans on the behavior a practice changes \[E-042\].

## 9 Discussion

Public behavior recovers one kind of wallet link well, transfer-linked pairs, and the recovery is largely a measure of how alike two wallets act; it did not recover the early-buyer pattern the KOL hypothesis predicts, and, for those transfer-linked pairs, four simple evasion practices did not remove it beyond a tiny size-jitter effect in an exploratory simulation.

**What behavior reveals.** For transfer-linked pairs a model fixed beforehand separated linked pairs from look-alike co-traders better than the best label-free baseline, in the one window whose scores had not been read \[E-034\]. On development, activity and trade-size similarity already reach AUC 0.81 for transfer, which is why the label-free baseline is the right bar \[E-026\]. On the locked test the baseline falls to AUC 0.69 and AUPRC 0.256 against the model's 0.974 and 0.860, so it does not account for most of the transfer separation there \[E-034\]. The ablation shows the model's signal spread over redundant groups of behavior (size, overlap, activity, time of day) \[E-029\]. The failure analysis says what a high score means: the two wallets behave like one script (similar activity, order size and daily schedule). Linked wallets with different roles score low, and unlinked look-alikes score high \[E-032\]. We therefore read the score as same-script similarity, and we do not read it as evidence of common control. For funder and bundle, the evidence is not enough: the gain is positive in every evaluation but the co-trading-restricted interval includes zero on the locked test, and the secondary analyses call both fragile \[E-034, E-036\]. We report them as not supported.

**What behavior does not reveal.** The most widely repeated claim in this setting, that the same wallets buy before a known influencer, found no support. At equal size, KOL anchors have fewer recurring early wallets than matched placebos in all three windows \[E-016, E-021, E-023\]. Several explanations were checked and none accounts for the gap: entry timing, the log-linear form, counting groups instead of addresses, a transient early crowd \[E-017, E-037, E-039\]. The recurring wallets look like a general early-buyer pool rather than a KOL-specific group \[E-018\]. The cause is open. One reading we cannot exclude is modest address rotation, because a count of addresses cannot see a recurring group that rotates addresses \[E-041\]. This is a limit on what the statistic can see, not evidence that rotation occurs. The seeds were chosen in hindsight, so the result says nothing about how those wallets behaved at the time \[X-18\].

**Evasion.** Changing one wallet of a transfer-linked pair by size jitter, delayed entry, rotation or a fresh wallet did not produce a supported drop in recovery beyond a tiny jitter effect \[E-042\]. For funder- and bundle-linked pairs the descriptive rows show that fresh wallet lowers recovery and makes many pairs unscorable, and that rotation lowers bundle-linked recovery (funder rotation is inconclusive) \[E-042\]. The intervals for rotation and fresh wallet are wide, so for those two we claim nothing either way, and the delayed-entry reversal is an artifact of how pairs are constructed \[E-043\]. Perturbing the negatives as well produces much larger drops, which is consistent with a model that reacts to unusual profiles in general; this is descriptive and may carry the same construction caveat \[E-042\]. A drop measures how much the frozen model leans on the behavior a practice changes, not how hard evasion is for a real adversary.

**What this means for privacy threat models.** Our results do not say Solana wallets are easy or hard to link. They say that in a bot-heavy slice of one platform, wallets joined by a transfer behave alike enough for a simple model to find them, that this signal is carried by several redundant groups of behavior, and that insider-ring claims built on recurring early buyers around influencers need a calibrated placebo before they carry weight. Commercial tools that publish no accuracy for such clusters would need the same kind of evaluation.

**Methodological lessons.** The link-recovery evaluation was easy to inflate: dropped negatives in the development folds, edge features that separate unlinked negatives by construction, and swap labels that share one transaction all raised scores without any behavioral signal \[X-25, X-26, X-27\]. The delayed-entry reversal is a fourth case \[X-43\]. We found each through written specifications, independent verification scripts and a restricted evaluation, and disclosed them \[E-027 to E-029\]. Any future linking study should treat these as default hazards.

**Future work.** Replication on other platforms and periods, earlier leaderboard snapshots to reduce hindsight selection (W2-13), labels closer to common control, and an adaptive evader paired with a retrained model would address the main limits (Section 10). The planned comparison with a fine-tuned language model on the same pair features has not been run and no result is claimed \[D66\].

## 10 Limitations

Every result here is a measurement of one slice of one platform, with proxy labels and exposed windows; the items below say how far each number can be pushed.

- **Proxy labels.** Positives are pairs linked by a public signal, not proven same-owner pairs, and negatives are co-traders that are co-active by construction. We report "recovery of signal-linked pairs", never owner accuracy \[RESEARCH\_PLAN §6; E-002\].
- **Bot-heavy subset.** The linkable population is about 12% of wallets and bot-heavy; template-bot filtering is a heuristic of unknown recall \[E-002, E-009, E-030\].
- **One platform and period.** Pump.fun migrated tokens, Dec 2024 to Mar 2025, with a regime shift at the end. We make no claim beyond that slice \[RESEARCH\_PLAN §6\].
- **Hindsight-selected KOLs.** Seeds come from leaderboards dated Feb to Mar 2025, after the development and validation windows. They are successful wallets chosen in hindsight and may have behaved differently at the time \[X-18\]. Earlier snapshots (W2-13) remain a to-do.
- **Survivorship in seeds.** The same selection means H1 compares survivors with placebos matched only on activity, events and entry rank \[X-18; RESEARCH\_PLAN §6\].
- **Window exposure.** The validation window was inspected by exploratory tests before the H1 design was frozen, so the H1 validation run is pre-registered but not blind \[X-01\]. The validation window was later used to choose a B2 configuration, so RQ-a validation numbers are hold-out reads that were tuned on \[X-28\]. The locked test is the only window never inspected for H1 and was used once for RQ-a \[E-023, E-034\]. Development was explored extensively: 1,921 logged development tests by 10 Oct, plus follow-up tests logged separately \[RESEARCH\_PLAN §6\], and an unknown number before the log existed \[X-20\].
- **Underpowered locked test for H1.** The locked test has 49 seed anchors and a minimum detectable effect of 1.325 (validation 1.154, development 1.125) \[RESEARCH\_PLAN §6; E-022, E-023\]. The headline H1 statement therefore rests on agreement across three windows with their exposure history, not on any single clean window \[X-03\].
- **Optimistic intervals.** The development RQ-a read is optimistic by grid selection \[RESEARCH\_PLAN §6\], exploratory reads use a component bootstrap rather than the specified token-cluster bootstrap \[X-16, X-31\], and the equivalence margin of log 1.25 has no principled derivation \[X-13\].
- **Construction artifacts.** Development folds drop about two thirds of the negatives, so the evaluated ratio is about 3:1 \[X-25\]. Edge features inflate configurations A and B, so only C counts for the verdict \[X-26\]. The swap label is contaminated by construction and is never a headline \[X-27\]. The delayed-entry row of the simulation is an artifact of pair construction \[X-43; E-043\].
- **Cause of the H1 deficit is open.** Diagnostics rule out several explanations, but modest rotation of the early crowd could produce a deficit of the measured size \[E-017, E-037 to E-041\]. The H1 statistic cannot see a recurring group that rotates addresses \[E-041\].
- **H2 coverage.** Funder and bundle are not supported on the locked test and are fragile in the secondary analyses; they must never be described as near misses \[E-034, E-036\].
- **Model fitting verified by determinism only.** Verify scripts check features and scores, not the fitting itself \[PAPER\_OUTLINE C10, C16\].
- Planned and not done (X-45 to X-53). The cost of linking to an attacker (compute, API calls, dollars per linked pair) was not measured. Collecting leaderboard snapshots dated before each window (W2-13) and reporting results by snapshot date, strata for creation-block buyers and snipers, and regeneration of every number from a clean checkout on a second machine (M10) are not done. The headline metric for RQ-a changed from precision and recall per tier to the AUPRC difference against the best label-free baseline.
- **Second-author reading is conditional.** On 3 Nov Ninad ran the E-034 and test-preparation verifiers on a clean checkout (36 result rows and 33 bootstrap rows recomputed with no mismatch), and read the model, feature, fold and matching code against the specification; he found the leakage matrix and the wallet-disjoint folds as described \[X-21 second reading\]. His sign-off is conditional on three questions; answers were drafted from the code on 12 Nov and await his confirmation: (1) P09 uses one pair of standard deviations, computed once from the primary development variant, for every configuration, signal and window, and the locked-test run refuses to start if that file differs; (2) B2's early-stopping split is random over rows and not wallet-disjoint, which differs from the specification's development hold-out fold (X-54); it only sets the number of boosting rounds, and its effect was not measured; (3) removing one qualifying token per pair is deliberate (X-23), but the removed token is the earliest near-simultaneous shared token, not always the token that created a negative pair, so the restricted evaluation governs. He does not expect any of the three to change the result. He also found a line-ending defect in the verification chain (hashes taken from CRLF copies fail on a LF checkout): it affects one logged input checksum, four of the five seed-file checksums in the hand-off manifest and the data manifest's own line endings, and it does not touch the results; the test-preparation verifier therefore passed 9 of its 10 checks.
- **Simulation, not observed evasion.** RQ-c perturbs data under assumed practices, with a frozen model and an already-exposed validation window. It says nothing about real evasion \[E-042, X-28\]. The replay check of the simulation was not completed \[X-42\].
- **H4 not run.** The language-model comparison (H4) is stretch work. Walker approved it on 2 Nov (D66); its protocol is drafted (D67) but was not accepted in the repository record as of the last STATUS update (2 Nov; due 11 Nov, W2-48), and nothing has been scored \[STATUS.md §4; X-40\]. No H4 result is claimed. \[CHECK with Walker whether the protocol was accepted after 2 Nov.\]

## 11 Ethics, dual use, availability

The study measures relationships between wallets and never identifies a person; five items below are still open and are marked.

**No identification of persons.** The study measures wallet-to-wallet relationships at stated evidence tiers. It never links a wallet to a real-world identity and never searches for who owns a wallet or for a person's associates. Results are statistical and are never a verdict about a person \[RESEARCH\_PLAN §8\].

**KOL handling.** Influencers appear only as pseudonymous identifiers (KOL\_nnn). No names or handles appear in the paper or in tracked repository files, results or prompts. The 175 seed wallets \[RESEARCH\_PLAN §4\] come from public leaderboards, and the registry holds only wallet and identifier. Offensive vanity addresses are never printed.

**No lookup tool.** We release the method, not an attribution service. No lookup tool and no real-time output are released.

**Dual use.** Activity-and-size similarity already separates bot clusters from co-traders, with AUC 0.78 to 0.91 on development \[E-026\]. An attacker could use such baselines to cluster wallets, and a defender could use the RQ-c practices to test exposure. In our simulation, for transfer-linked pairs, four simple practices do not lower recovery of the frozen model beyond a tiny size-jitter effect, while descriptive rows show that fresh wallet lowers funder- and bundle-linked recovery and rotation lowers bundle-linked recovery \[E-042\]. This is not evidence that evasion works or fails in practice (Section 10).

**Release plan.** Planned: code and aggregate results (counts, pseudonymous identifiers, intervals) with seeds and versions. Not released: wallet-level tables, seed addresses and the KOL registry \[RESEARCH\_PLAN §9\]. This plan conflicts with the hand-off exception below if the repository itself is made public. \[TODO: Walker to decide how the git history containing seed addresses is handled before any public release; this conflict is the drafting agent's inference, not stated in the project documents.\]

**Seed handling, a disclosed override.** On 2 Nov, Walker overrode the no-seeds-in-git rule so that the second author could start. The seed files and the locked-test artifacts are tracked in the private repository's hand-off folder, which has two collaborators and no forks \[X-41, D65\]. They remain in the git history even if the folder is later removed from the tip. The folder should be removed once Ninad has his copies \[STATUS.md §5\].

**Data license and terms of use.** MELT is public and is cited and obtained from its publishers under CC BY-NC. Derived-data licensing is still to be checked against that license \[RESEARCH\_PLAN §9\]. The terms-of-use review of the leaderboard source and of using archived copies (W2-10) is open. \[TODO: outcome of the W2-10 review.\]

**Ethics determination.** Confirming with the course instructor that the study is not human-subjects research (W2-17) is open, with its original due date long past. The determination must also be told about the X-41 override. \[TODO: W2-17 confirmation and date.\]

**AI-assistance disclosure.** Claude Code (Anthropic) was used throughout. It wrote and modified code, tests, verification scripts and documents, executed analyses and proposed designs, while Walker made and recorded the decisions. Safeguards: an independent verify script for the confirmatory results and for most other results, the main ones shown to fail on corrupted inputs; confirmatory runs under pre-written protocols with go-string guards; audits of documents against results; and disclosed agent errors and lapses \[X-02, X-04, X-05, X-14, X-15, X-29\]. The authors are responsible for every claim. The working prompts exist in session transcripts on Walker's machine and are not in the repository. \[TODO: Walker to decide how and in what form the prompts are submitted.\] \[TODO: CRediT contributions statement; Ninad's column is incomplete.\]

## 12 Conclusion

Separate wallets do not always mean separate identities, but what recovers them is narrower than commonly assumed. In a bot-heavy slice of Solana memecoin trading, a behavior-only model separates transfer-linked pairs from look-alike co-traders better than activity-and-size similarity alone, confirmed once on a window whose scores had not been read \[E-034\]. The same test does not support funder or bundle links \[E-034\]. The assumed early-buyer signal around influencers was not found: anchors have fewer recurring early wallets than size-matched placebos, in two confirmatory windows \[E-021, E-023\]. In an exploratory simulation, four simple evasion practices applied to one wallet of a transfer-linked pair did not lower recovery of the frozen model beyond a tiny effect, with two rows inconclusive and one an artifact; descriptive rows show that fresh wallet lowers funder- and bundle-linked recovery and rotation lowers bundle-linked recovery \[E-042, E-043\]. These are measurements of one platform and period, with proxy labels, hindsight-selected seeds and windows with a known exposure history (Section 10). The main contribution beyond the numbers is the evaluation itself: held-out signals, hard negatives, single guarded runs and a record of every artifact we found in our own design. A fine-tuned language-model comparison remains planned and unreported.

## Appendix A Evidence index

Every one of the 44 register entries is listed with where this paper reports it. Classes follow the proposal in the project's paper evidence table (12 Nov 2026), which is not yet a decision; placements reflect this draft; the register is supplementary material. Register classes differ for E-014 and E-015 (P/A and P) and for E-042 to E-044 (all exploratory); the labels below are the proposed paper classes.

| ID | What it tested | Class | Reported in |
| --- | --- | --- | --- |
| E-001 | Data layer validation: parsed data reproduce the dataset's own features for 282 of 311 sampled tokens (the 29 mismatches are top-N PnL features the paper does not use) | audit | Sec. 3 |
| E-002 | Signal gate: how many signal-linked pairs exist; linkable population | exploratory | Sec. 3 and Sec. 10 |
| E-003 | Whale pilot (premise test) | exploratory | Sec. 6 (premise pilot, null) |
| E-004 | KOL seed overlap with the dataset, aggregate counts per window | descriptive | Sec. 3 |
| E-005 | KOL-anchored test (old H3), superseded | superseded | Sec. 6 (earlier design, null) |
| E-006 | Pseudo-pair linkability (same-wallet time halves, proxy) | exploratory | Sec. 7.5 |
| E-007 | Pseudo-pair transfer to cross-wallet pairs | exploratory | Sec. 7.5 |
| E-008 | Deny-list v1 (hubs, exchange accounts) | preparation | Sec. 3 |
| E-009 | Template-bot filter v1 (failed) and v2 | preparation | Sec. 3 and deviations |
| E-010 | Feature ablation, first version, superseded in detail by E-029 | exploratory | register only |
| E-011 | Dataset summary, early-entry profile, H1 power check | descriptive | Table 1; Sec. 6 (early-entry profile, power) |
| E-012 | Threshold sweep v1 (biased), superseded | superseded | Sec. 6.1 (Table 6.1b) and 6.3 |
| E-013 | Event-matched placebos, stage 2b v1, superseded by E-018 | superseded | register only |
| E-014 | Placebo-only diagnostics, parameter selection, null calibration | calibration | Sec. 6.3; Fig 5 |
| E-015 | Placebo-only scaling check (size adjustment) | calibration | Sec. 6.3 |
| E-016 | H1 stage 1 on the declared grid, development | exploratory | Sec. 6.1 (Fig 2, dev panel) |
| E-017 | H1 gap diagnostics (timing, residuals, linearity) | exploratory | Sec. 6.4 |
| E-018 | H1 stage 2b specificity v2 (development) | exploratory | Sec. 6.4 |
| E-019 | Lookahead audit on real data (point-in-time edge builders) | audit | Sec. 3 |
| E-020 | H1 validation-window preparation (calibration, MDE) | preparation | Sec. 6.2 |
| E-021 | H1 stage 1, validation, single run | confirmatory | Sec. 6.1 (headline) |
| E-022 | H1 locked-test preparation (counts and calibration only) | preparation | Sec. 6.1 (MDE) |
| E-023 | H1 stage 1, locked test, single run | confirmatory | Sec. 6.1 (headline) |
| E-024 | B0 first development read (early-buyer co-occurrence) | exploratory | Sec. 7.1 |
| E-025 | B0 coverage diagnostic | exploratory | Sec. 7.1 |
| E-026 | Activity-only, size-only and combined baselines (A0, S0, AS0) | exploratory | Sec. 7.1 |
| E-027 | Pair-feature computation and independent verification | preparation | Sec. 4; Sec. 7.6 |
| E-028 | B1 and B2 development reads, validation hold-out | exploratory | Sec. 7.1, 7.2 |
| E-029 | B2 group ablation (development) | exploratory | Sec. 7.5; Fig 7 |
| E-030 | Sensitivity to activity floor and template filter | exploratory | Sec. 7.4 |
| E-031 | Calibration check: negative-sampler offset | exploratory | Sec. 7.4 |
| E-032 | Failure analysis (group-level statistics only) | exploratory | Sec. 7.5 |
| E-033 | RQ-a locked-test preparation (labels and counts, no scores) | preparation | Sec. 4.2 and 7.3 (Table 6b) |
| E-034 | RQ-a locked-test run (H2 confirmatory, single run) | confirmatory | Sec. 7.3 (headline) |
| E-035 | Run-script rehearsal on validation | audit | Sec. 5 |
| E-036 | Locked-test secondary analyses | exploratory | Sec. 7.4; Fig 8 |
| E-037 | Follow-up F-01: group-level recurrence | exploratory | Sec. 6.4 |
| E-038 | Follow-up F-02: mirror (repeat followers after the anchor) | exploratory | Sec. 6.4 |
| E-039 | Follow-up F-03: crowd turnover among earlier buyers | exploratory | Sec. 6.4 |
| E-040 | Follow-up F-04: size-matched negatives | exploratory | Sec. 7.4 |
| E-041 | Follow-up F-05: planted-effect check on the H1 statistic | exploratory | Sec. 6.5 and Sec. 10 |
| E-042 | RQ-c evasion simulation (four practices, frozen models) | pre-specified simulation, single run | Sec. 8.2 (primary table) |
| E-043 | Why delayed entry raises recovery (construction artifact) | diagnosis | Sec. 8.3 |
| E-044 | Whether rotation and fresh-wallet rows carry the same artifact | diagnosis | Sec. 8.4 |

**Deviations (X-01 to X-**54) by type. Types follow the project's deviation log; the next entry is X-55.

- **Limitations and independence disclosures (L,** 12): X-01, X-09, X-13, X-18, X-22, X-26, X-27, X-28, X-43, X-45, X-47, X-53.
- **Errors found and corrected (E,** 7): X-02, X-04, X-05, X-14, X-15, X-30, X-44.
- **Protocol changes (P,** 23): X-06, X-07, X-08, X-10, X-11, X-12, X-16, X-17, X-23, X-24, X-25, X-31, X-32, X-40, X-41, X-42, X-46, X-48, X-49, X-50, X-51, X-52, X-54.
- **Reporting rule (R, 1):** X-03.
- **Process lapses (S, 11):** X-19, X-20, X-21, X-29, X-33, X-34, X-35, X-36, X-37, X-38, X-39.

## References

Each entry was opened and its title, authors, venue and year confirmed from the page or record named.

- Beres, F., Seres, I. A., Benczur, A. A., Quintyne-Collins, M. (2020). Blockchain is Watching You: Profiling and Deanonymizing Ethereum Users. arXiv:2005.14051. [link](https://arxiv.org/abs/2005.14051)
- Chegenizadeh, M., Rafati Niya, S., Tessone, C. J. (2025). Heuristic-Based Address Clustering in Cardano Blockchain. arXiv:2503.09327. [link](https://arxiv.org/abs/2503.09327)
- Deuber, D., Gruber, J., Humml, M., Ronge, V., Scheler, N. (2023). Argumentation Schemes for Blockchain Deanonymization. arXiv:2305.16883. [link](https://arxiv.org/abs/2305.16883)
- Ding, W., Luo, Y., Xu, J. (2025). Decompose Market Manipulation Strategies: Evidence from On-chain Meme Coin Market. Working paper (venue taken from the URL only). [link](https://sbfc.sydney.edu.au/2025/papers/SBFC2025_4G3_P154.pdf)
- Harrigan, M., Fretter, C. (2016). The Unreasonable Effectiveness of Address Clustering. IEEE ATC'16; arXiv:1605.06369. [link](https://arxiv.org/abs/1605.06369)
- Hu, S., Huang, T., Ilhan, F., Tekin, S. F., Eisenhauer, G., Loper, M. L., Liu, L. (2026a). Matching Accounts on Blockchain via Pseudo Fine-tuning of Language Models. ACM Trans. Intell. Syst. Technol. 17(1). DOI 10.1145/3773906 (confirmed from Crossref metadata; abstract-level description only). [link](https://doi.org/10.1145/3773906)
- Hu, S., Tekin, S. F., Xu, Y., Liu, L. (2026b). MELT: A Behavioral Trace Dataset for High-Risk Memecoin Launch Detection. arXiv:2602.13480. [link](https://arxiv.org/abs/2602.13480)
- Kamat, A. U. (2026). Coordinated Sniper Cohorts on Pump.fun: Detection of 1,012 Persistent Wallet Rings and a Contamination-Adjusted Estimate of Coordination-Specific First-Hour Buyer-Flow Lift. arXiv:2607.02795 (v4; abstract states all numerical results are withdrawn). [link](https://arxiv.org/abs/2607.02795)
- Kaufman, S., Rosset, S., Perlich, C., Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. ACM TKDD 6(4). DOI 10.1145/2382577.2382579. [link](https://doi.org/10.1145/2382577.2382579)
- Li, J., Shomer, H., Mao, H., Zeng, S., Ma, Y., Shah, N., Tang, J., Yin, D. (2023). Evaluating Graph Neural Networks for Link Prediction: Current Pitfalls and New Benchmarking. arXiv:2306.10453 (venue not confirmed). [link](https://arxiv.org/abs/2306.10453)
- Liu, Z., Zhu, H. (2022). Fighting Sybils in Airdrops. arXiv:2209.04603. [link](https://arxiv.org/abs/2209.04603)
- Luo, Y., Feng, Y., Xu, J., Liu, Y. (2026). Resisting Manipulative Bots in Meme Coin Copy Trading: A Multi-Agent Approach with Chain-of-Thought Reasoning. WWW '26; arXiv:2601.08641. [link](https://arxiv.org/abs/2601.08641)
- Meiklejohn, S., Pomarole, M., Jordan, G., Levchenko, K., McCoy, D., Voelker, G. M., Savage, S. (2013). A Fistful of Bitcoins: Characterizing Payments Among Men with No Names. IMC '13, pp. 127-140. DOI 10.1145/2504730.2504747. [link](https://smeiklej.com/files/imc13.pdf)
- Nosek, B. A., Ebersole, C. R., DeHaven, A. C., Mellor, D. T. (2018). The preregistration revolution. PNAS 115(11):2600-2606. DOI 10.1073/pnas.1708274114. [link](https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500)
- Reid, F., Harrigan, M. (2011). An Analysis of Anonymity in the Bitcoin System. arXiv:1107.4524. [link](https://arxiv.org/abs/1107.4524)
- Szwajcok, N., Tsuchiya, T., Liu, E., Soska, K., Payer, M., Christin, N. (2026). Meme Coin Factories: Uncovering Large-Scale Manipulations on pump.fun. arXiv:2609.10246. [link](https://arxiv.org/abs/2609.10246)
- Victor, F. (2020). Address Clustering Heuristics for Ethereum. FC 2020, LNCS, pp. 617-633. DOI 10.1007/978-3-030-51280-4\_33 (Crossref record only). [link](https://doi.org/10.1007/978-3-030-51280-4_33)
- Xu, J., Livshits, B. (2019). The Anatomy of a Cryptocurrency Pump-and-Dump Scheme. USENIX Security 2019. [link](https://www.usenix.org/conference/usenixsecurity19/presentation/xu-jiahua)
- Zhou, C., Chen, H., Wu, H., Zhang, J., Cai, W. (2024). ARTEMIS: Detecting Airdrop Hunters in NFT Markets with a Graph Learning System. WWW 2024. DOI 10.1145/3589334.3645597 (Crossref record only). [link](https://doi.org/10.1145/3589334.3645597)

Open checks on these references: Hu et al. (2026a), Zhou et al. (2024) and Victor (2020) were confirmed by metadata, not full text; the Ding et al. venue rests on the URL; the Li et al. venue is unconfirmed; for Meiklejohn et al. and Reid and Harrigan, the multi-input description rests on the introduction or a snippet.

## Appendix B Novelty positioning (working table, remove before submission)

This table is for Walker and Ninad to decide which novelty claims the paper makes. "Confidence" is the related-work agent's assessment after a web and arXiv search only.

| Our claim | Closest prior work | What is new | What is not new or not claimed | Confidence |
| --- | --- | --- | --- | --- |
| A behavioral-feature model recovers linked Solana pairs better than the best label-free baseline against hard co-trader negatives; confirmed on the locked test for transfer only | Hu et al. 2026a; Beres et al. 2020; Li et al. 2023 | Chain and domain; co-trader hard negatives with activity-and-size baselines; single-run confirmatory family with explicit non-support for funder and bundle | Behavior as a linking signal; pseudo-pair training; hard negatives as a principle. Hu et al. 2026a read at abstract level only | Medium |
| Signal-linked pairs are a small, bot-heavy population; labels are proxies | Hu et al. 2026b (no validation of links); Luo et al. 2026 | MELT-style links as proxy labels for an explicit held-out recovery evaluation, artifacts documented | The link heuristics belong to MELT; no claim of true common control | Medium-high |
| Anchors do not have more recurrers than size-matched placebos | Ding et al. 2025; Luo et al. 2026; Kamat 2026 (numbers withdrawn) | Placebo-matched, size-adjusted test around publicly tracked trader anchors, with calibration and equivalence analysis | Early-buyer rings as a concept; a negative result with hindsight seeds and an underpowered test window | Medium; search limited to web and arXiv |
| Early co-occurrence and a graph heuristic add little beyond activity and size similarity | Kamat 2026; Liu and Zhu 2022 | Permutation-null and hard-negative test of co-occurrence as linkage evidence | Co-occurrence and union-find clustering as methods | Medium |
| Simple evasion practices barely reduce recovery of a frozen model | None found on Solana; Szwajcok et al. 2026 describe creator-address obfuscation as an attack | Simulation of evasion practices against a frozen behavior-only linker | Simulation only; one reversal is an artifact; no claim about real evasion | Medium-low; shallow search |
| Pre-registered single-run protocol with leakage matrix and deviation log | Nosek et al. 2018; Kaufman et al. 2012 | The full protocol applied to an on-chain linking measurement | Pre-registration and leakage control as principles; no "first" claim | Low for any "first" claim: do not claim |
| No published Solana clustering heuristics | Victor 2020; Chegenizadeh et al. 2025 (other chains) | Nothing beyond: we found none | Absence in a limited search is weak evidence; commercial tools exist and were not read | Low-medium |
