# Research assessment and proposed next tests

Written 10 Oct 2026, from the repository at commit `117acf5` and a targeted literature search done the same day.
Status of this note: **an assessment and a list of proposals, not a result.** Nothing here was run. Every project number below is
copied from a repository file (named beside it). Numbers about other papers come from their abstracts or summaries and must be
checked against the papers before they are cited.

Rules that still apply to everything proposed here: wallet-to-wallet relationships only, never a statement about a person; KOL
wallets appear only as `KOL_nnn`; every test is opened in `docs/EXPERIMENT_REGISTER.md` before it runs; all of the tests below are
**exploratory** (all three windows have been seen for H1) and start on the development window; the guarded confirmatory runs are
not rerun.

---

## 1. Where the project stands

### 1.1 H1 (RQ-b), the protected result

| Window | Primary cell | Class | Notes | Source |
|---|---|---|---|---|
| Validation | -0.193 (95% interval -0.265 to -0.125), 83 seed anchors | deficit, tier none, robust (all 18 grid cells deficit) | excess above 25% ruled out; window was not blind (X-01, X-02) | `results/validation_run.md`, `docs/STATUS.md` |
| Locked test | -0.230 (-0.421 to -0.056), 49 seed anchors | deficit, tier none, grid-dependent (14 of 18 cells) | regime-shift window; pool fit flagged in every cell; underpowered | `results/locked_test_run.md`, `docs/STATUS.md` |

- The hypothesis was an **excess** of repeat early entrants ahead of documented KOL wallets, beyond matched placebos. The outcome is a
  **deficit**. H1 as framed is not supported; the data point the other way.
- The cause is **not established**. On development, entry timing predicts -0.001 of the -0.181 gap, and a quadratic form leaves the
  contrast at -0.184 (`results/gap_diagnostics.md`).
- Fixed wording is in `docs/H1_WORDING.md`. A deficit is not evidence that any wallet "avoids" anything, and it is not a privacy result.

### 1.2 RQ-a (link recovery)

- B2 minus the activity-and-size baseline AS0, validation, configuration C: funder +0.334 [+0.277, +0.388], transfer +0.406
  [+0.184, +0.491], bundle +0.306 [+0.275, +0.336] (`results/model_val_read.md`).
- AS0 alone reaches AUC 0.78 to 0.98 against hard co-trader negatives on development; the early-buyer co-occurrence baseline B0 is
  0.56 to 0.62 overall and at or below chance (0.25 to 0.47) among pairs where it is defined (`docs/STATUS.md`).
- Not "confirmed": labels are on-chain heuristics (a proxy for common control); configuration A and B gains are inflated (X-26); swap
  rows are true by construction (X-27); the validation window was tuned on for RQ-a (X-28). The RQ-a locked-test protocol is still open.

### 1.3 What the results do and do not say about privacy

- RQ-a points toward **linkability** (less privacy), conditional on heuristic labels.
- H1 says a specific early-entry pattern was **not found** in these windows. It says nothing about whether those wallets are linkable.

---

## 2. Is the project on the right path?

- **Process: yes.** Pre-registration, single guarded runs, 29 logged deviations and a deficit reported as a deficit are what make the
  work credible.
- **Framing: it should shift.** The paper is "a careful measurement that found no front-running excess and moderate linkability under
  heuristic labels", not "wallets recur ahead of KOLs".
- **Do not replace H1 with a new directional hypothesis.** Both confirmatory windows are spent, the deficit has no mechanism behind it
  yet, and there is no fresh window to test a rewritten H1 on. Report the outcome of the test that was pre-registered.
- **Move the weight to RQ-a.** It holds the strongest evidence and the one confirmatory run still available.
- **Schedule.** The per-candidate null model and the language-model comparison are unbuilt, with the presentation on 1 Dec. Explaining
  the deficit and tightening RQ-a are worth more than the language-model stretch work.

---

## 3. Is it a waste of time? Is it publishable?

**Not a waste.** It could become a publishable paper with a real contribution, realistically a workshop-level or arXiv measurement
paper, not a main-track paper as it stands. This is a judgement from a quick search, not a systematic review.

### 3.1 Why it contributes

- The nearest papers use funder and bundle links without validating them; this project measures how much behaviour adds beyond
  activity and size, with leakage accounted for.
- No academic measurement of repeat entry ahead of documented KOL wallets against a matched null was found; only vendor and blog content.
- The methodological lessons transfer: biased placebos, label leakage, results that are true by construction.

### 3.2 What stands between this and an accepted paper

1. **Ground truth.** Labels are heuristics, so RQ-a shows agreement between signals, not recovery of common control. A small
   independently verified set of same-owner pairs would be the largest single gain for publishability (new data collection).
2. **The RQ-a locked test**, run once under a protocol fixed beforehand.
3. **Scope of H1.** 83 and 49 seed anchors and an unexplained deficit support "no excess found", nothing broader.
4. **One dataset, one period.**
5. **Speed.** Three close preprints appeared between July and September 2026.

### 3.3 Where it would become a waste

If the paper stretches the deficit into a behavioural story, or presents RQ-a as confirmed linkage.

---

## 4. Literature check (10 Oct 2026)

Read from abstracts or summaries only. Verify each before citing.

| Paper | What it does | What it leaves open for this project |
|---|---|---|
| MELT (arXiv 2602.13480), the data source | Links wallets by co-purchase, shared funder and Jito bundle | Reports no precision or validation of those links |
| Meme Coin Factories (arXiv 2609.10246, Sep 2026) | Clusters pump.fun creator addresses by common funder, up to three hops, across about 15 million coins | Validation is structural only; early entry ahead of promoters is not measured |
| Coordinated Sniper Cohorts on Pump.fun (arXiv 2607.02795, Jul 2026) | Finds 1,012 cohorts by early-buyer co-occurrence | Its activity-matched placebo gave larger effects than the real estimate and was set aside as biased; single author, not peer reviewed |
| Do Two On-Chain Observation Pipelines See the Same Tokens? (arXiv 2609.18975) | Shows two collectors of the same launchpad see nearly disjoint token sets | Supports reporting collector coverage; same single author |
| A Midsummer Meme's Dream (arXiv 2507.01963) | Measures wash trading, pump-and-dump and rug pulls on four chains | No wallet clustering, no influencer-related early buying |
| Blockchain is Watching You (arXiv 2005.14051) | Links Ethereum accounts from behaviour, using 129 known pairs as ground truth | Ethereum only, very small ground truth |
| Compression-Based Behavioral Similarity for Open-World Sybil Discovery (arXiv 2607.27370) | Behavioural similarity for Ethereum sybil wallets | Label source may be circular |
| Resurrecting Address Clustering in Bitcoin (arXiv 2107.05749) | Evaluates Bitcoin clustering against ground truth | Different chain model |
| Resisting Manipulative Bots in Memecoin Copy Trading (arXiv 2601.08641) | Predicts wallets worth copying; rule-based bot flags | No same-entity clustering, no early-entry measurement (already in `docs/PRIOR_WORK.md`) |

Reading:
- "Behaviour links wallets" is established; a paper claiming only that is a replication.
- The RQ-a contribution is the **evaluation**: a label-free activity-and-size bar, leakage accounting, held-out signals.
- The finding that co-occurrence alone is near chance speaks directly to the co-occurrence cohort approach.
- The placebo work has outside relevance: another group hit the same biased-placebo problem.

Action: add the 2026 preprints to `docs/PRIOR_WORK.md` and the related-work section.

Links:
- https://arxiv.org/abs/2602.13480
- https://arxiv.org/abs/2609.10246
- https://arxiv.org/abs/2607.02795
- https://arxiv.org/abs/2609.18975
- https://arxiv.org/abs/2507.01963
- https://arxiv.org/abs/2005.14051
- https://arxiv.org/abs/2607.27370
- https://arxiv.org/abs/2107.05749
- https://arxiv.org/abs/2601.08641

---

## 5. Proposed tests

None of these was found in `docs/RESEARCH_PLAN.md`, `docs/PREREGISTRATION.md`, `docs/EXPERIMENT_REGISTER.md` or `docs/TASKS.md`
(the ledger entry bodies were not all read, so check there first). Priority order.

### T1. Group-level recurrence (highest value)

- **Hint in the results.** H1 says "wallets or groups of wallets", but the statistic counts addresses. Seed anchors have fewer repeat
  early entrants, and linked pairs co-enter at or below chance. Both are what rotation across wallets would produce. H3 already
  lists per-token rotation and fresh wallets as practices to simulate, but nobody has asked whether they are present in the H1 data.
- **Test.** Collapse wallets into groups using the existing on-chain signals (funder, bundle, transfer), after the deny-list. A
  group recurs if any of its wallets enters before the anchor in at least m events. Apply the identical collapse to placebo anchors;
  use the same size-adjusted residual.
- **Outcomes.** Deficit shrinks or flips: address-level recurrence understates group-level recurrence, and the deficit is partly a
  measurement artefact of rotation. Deficit unchanged: rotation among linked wallets does not explain it, and the negative result is
  stronger.
- **Cautions.** Use signal-based groups, not B2 scores (circular otherwise). A service wallet that slips the deny-list inflates
  recurrence, so report group-size distributions. Groups stay wallet-to-wallet.
- **Why it matters.** It joins RQ-a and RQ-b, which at present do not touch.

### T1b. Crowd-turnover companion check

- **Test.** Share of first-time or one-off wallets among earlier buyers, seed anchors against placebos.
- **Outcome.** A higher share with no group-level recovery in T1 means dilution (a more transient crowd), a plain explanation for the
  deficit that is distinct from rotation.

### T2. The mirror of H1: repeat wallets entering after the anchor

- **Hint in the results.** The 21,323 anchor-wallet pairs on five or more events involve only 4,716 distinct wallets, so a recurring
  wallet is ahead of about 4.5 different KOLs on average (`docs/EVAL_SPEC.md`). That looks like a general early-buyer population.
  With the deficit, the natural question is whether the specific relationship is following, not preceding.
- **Test.** Count wallets that repeatedly enter after the anchor; same placebos, same size-adjusted residual.
- **Outcomes.** An excess of repeat followers beside a deficit of repeat predecessors is a clear asymmetric finding. No excess either
  way: seed anchors are not distinguishable from placebos in either direction.
- **Why it matters.** It doubles as a positive control, showing the statistic can detect an excess where one exists.

### T3. Size-matched negatives for RQ-a

- **Hint in the results.** Trade size carries most of the behaviour-only signal, and the SIZE group carries the bundle gain. Similar
  sizes can come from two wallets using the same trading bot with the same preset amounts: shared software, not common control.
- **Test.** Rebuild the negatives so unlinked pairs match the positives on trade-size profile; re-read B2 against AS0.
- **Outcomes.** Gain survives: the signal is more than shared tooling. Gain collapses: RQ-a is detecting tool fingerprints, which must
  be stated.
- **Note.** The template filter covers part of this, but negatives are matched on co-trading time, not on size.

### T4. Planted-effect check on the H1 statistic

- **Hint in the results.** Minimum detectable effects are large (1.154 validation, 1.325 locked test) and the pool fit was flagged in
  every locked-test cell.
- **Test.** Insert synthetic repeat entrants ahead of placebo anchors at known strengths, with and without wallet rotation; record what
  the statistic reports.
- **Outcomes.** Shows how large a real effect must be to appear, and whether rotation alone can produce a deficit.
- **Note.** A planted-recurrence test is on the task list for the per-candidate null model (W2-03), not for the primary statistic.

### Summary

| Test | Question | Reuses | Suggested order |
|---|---|---|---|
| T1 group-level recurrence | Is the deficit hiding group recurrence behind rotated wallets? | edge tables, sweep code | 1 |
| T2 mirror (followers) | Is the relationship following, not preceding? | sweep code | 2 |
| T1b crowd turnover | Is the deficit dilution by a transient crowd? | first-seen table | 3 |
| T3 size-matched negatives | Common control or shared tooling? | pair sets, B2 | 4 |
| T4 planted effect | Could the statistic have seen an excess at all? | sweep code | 5 |

If only two can be done: T1 and T2.

Already identified in the record and still open (not new): the cause of the deficit by the anchor's own trade size and token type
(`docs/STATUS.md` item 6); the RQ-a locked-test protocol and its decisions; an independently verified ground-truth set.

---

## 6. Decisions for Walker

1. Lead the report with RQ-a and present H1 as a pre-registered negative? (Recommended.)
2. Which of T1 to T4 to run, and in what order; each needs a register entry (status proposed) before it runs.
3. How much effort to spend on the cause of the deficit versus leaving it as "cause not established".
4. Add the 2026 preprints to `docs/PRIOR_WORK.md`.
5. Whether to attempt a small verified ground-truth set this semester.
6. Fix the document discrepancies listed in Appendix G of the technical document (status counts, stale tables, the pre-registration
   grid range, the provenance capture).

---

## 7. Limits of this note

- Nothing was run; no `data/` or `private/` was available. Project numbers are copied from result and status files, not reproduced.
- The literature search was targeted and short; absence of a paper is not proof none exists. Papers were read as abstracts or summaries.
- The proposals are reasoning from the pattern of results, not findings. Each could come back null.
