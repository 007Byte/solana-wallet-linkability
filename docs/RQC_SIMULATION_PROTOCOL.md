# RQ-c evasion simulation: protocol (M9; hypothesis H3)

**Status: decisions accepted by Walker on 2 Nov 2026 (all eight as recommended, decision D63). NOT yet frozen.** Nothing described here has been run. The file is committed and tagged `rqc-simulation-protocol` only after the script and its independent verifier exist and the checks of section 5 pass in a rehearsal (section 7); after the tag any change is a dated deviation (`docs/DEVIATIONS.md`), never an edit. Written in the shape of `docs/RQA_LOCKED_TEST_PROTOCOL.md` so the protocols read the same way. Due date of M9: 15 Nov 2026.

## 1. What is being tested, in plain words
H2 showed (for transfer-linked pairs) that behaviour alone separates pairs that a public signal links from look-alike strangers. H3 asks the next question: **if the operator of a linked pair changes how one of the two wallets behaves, how much of that separation disappears?** We replay four practices on real trade records, re-compute the pair features, re-score the pairs with the models that were fixed before (nothing is re-fitted) and measure the drop in recovery against an unperturbed control.

This is a **simulation**. It measures how a model trained on unperturbed behaviour reacts to our own, simple versions of four practices. It says nothing about whether anyone really evades, about how well an adaptive adversary or an adaptive defender would do, or about any person. The scope caveat that travels with every result (`docs/STATUS.md` section 5) applies in full: one platform, one period, a small bot-heavy linkable subset, proxy labels.

**Hypothesis (frozen text, `docs/PREREGISTRATION.md`):** each simulated practice lowers recovery under configuration C; the effect size per practice is the result.

## 2. Decisions (all eight accepted by Walker as recommended, 2 Nov 2026, D63)
| # | Decision | Recommendation and why |
|---|---|---|
| 1 | **Window for the simulation** | **Validation (15 Jan to 14 Feb 2025).** It is already exposed (model choice, X-28), so a simulation there cannot spoil a clean window, and it is labelled exploratory. The locked test is used up for H2 (no further confirmatory claim is possible on it); re-reading it would blur that result. The models stay exactly those of E-034 (trained on development, validation-chosen configurations), so the control reproduces E-028 step 2b. |
| 2 | **Cells and signals** | **Configuration C only.** Primary cell: **transfer** (the only signal that passed H2). Funder and bundle are run and reported but descriptive. Swap is excluded (X-27). Configurations A and B are not run: their edge features are inflated (X-26) and the "fresh wallet" practice breaks the funder edge by construction. |
| 3 | **Practices** | **Four:** size jitter, delayed entry, periodic address rotation, fresh wallet. "Split bundles" (named in the early plan) is dropped: it changes the bundle label, not behaviour, so under configuration C it has no effect to measure. Fresh wallets "funded through an exchange" is operationalised as a clean break of the history (the funder link is irrelevant to configuration C). |
| 4 | **Strengths** | One **primary strength** per practice, declared here, and a three-point dose grid (section 3). The primary values describe a moderate, easy-to-do effort; they are fixed before any run and not chosen from any outcome. |
| 5 | **Who evades** | **One wallet of each positive pair** (chosen by a seeded coin flip) applies the practice; its partner and all negatives stay untouched. This is the realistic case (strangers do not evade). A symmetric sensitivity (the same practice applied to one wallet of every negative pair too) separates an evasion effect from a generic effect of noise. |
| 6 | **Effect measure and rule** | Drop in AUPRC (and AUC) of the frozen model on the validation pairs, perturbed against control, paired component bootstrap, 1,000 resamples. H3 is **supported for a practice** if the drop at the primary strength has a one-sided p below the Holm threshold over the four practices (alpha 0.05), in the transfer cell. All effect sizes are reported whatever the verdict. |
| 7 | **Rotation scoring** | A rotated pair becomes several pairs (the partner with each address of the evader). **Amended 2 Nov, before the tag (D64):** primary: the pair's score is the **mean** over the evader's addresses (the typical-address reading). The maximum over the addresses is a labelled sensitivity (the observer's best case): a best-of-several score has an upward bias that the control's single score does not have, so it is expected to rise and cannot serve as the test (found in a 300-pair rehearsal of the code, not chosen from any result; Walker approved the change on 2 Nov). Original text of this decision: primary maximum, sensitivity mean. |
| 8 | **Single run and guards** | Same pattern as M8: go string `RUN-RQC-SIMULATION-ONCE`, clean tree, HEAD equal to the commit tagged `rqc-simulation-protocol`, one logged run, result file written once; a rehearsal on the same window with a different go string is never logged. |

## 3. Design
- **Population and pairs.** The validation pair sets of E-028 step 2b exactly (primary variant: floor 5, deny-list, no template filter, positives capped at 10,000 per signal, hard co-trader negatives at 10:1); the pairs are the control.
- **Models.** B2 per cell, trained on all development pairs with the configuration chosen on validation in E-028 step 2b (frozen: `results/model_val_read.md`), exactly as `scripts/rqa_locked_test_run.py --window val` does; no re-fit, no new choice. The control scores must reproduce the logged E-028 step 2b numbers (gate G1).
- **Where perturbations act.** On the wallet-token rows of the evader wallet in the validation window (first-buy time and block slot, swap count, SOL spent, last sell time, entry rank within the token). Features of the pair are then recomputed by the same code path as the control (`eval/pairfeatures.py`); P09 keeps the development standard deviations. Everything else is untouched.
- **The four practices (primary strength; dose grid):**
  1. **Size jitter:** every trade size of the evader is multiplied by exp(e), e normal with mean 0 and standard deviation sigma; primary sigma = 0.5; grid 0.25, 0.5, 1.0.
  2. **Delayed entry:** each first buy of the evader is delayed by an independent uniform delay on [0, D] seconds (block slot shifted by delay / 0.4 s; the entry ranks and entry percentiles of the affected tokens are recomputed); primary D = 300 s; grid 30 s, 300 s, 3,600 s.
  3. **Periodic address rotation:** the evader's tokens, in order of first buy, are cut into consecutive blocks of k tokens and each block is a separate address; the pair (a, b) becomes (a, b_1) ... (a, b_n), all labelled linked; primary k = 10; grid k = 20, 10, 5. The share of addresses below the activity floor of 5 swaps is reported; they stay in (an evader who rotates into tiny addresses is the point).
  4. **Fresh wallet:** the evader's wallet is replaced by a new one that holds only the trades after a cut at fraction q of the validation window's time span; primary q = 0.5; grid 0.25, 0.5, 0.75. (The new wallet has no funder link; configuration C does not use it.)
- **Seeds.** All random draws use `eval/matching.cell_seed` with names that include the practice, the strength, the signal and the pair key; the bootstrap seed namespace is `rqc_boot`.
- **Control and paired difference.** Control and perturbed readings use the same negatives (negatives untouched in the primary design) and the same positives; the drop is computed on the same pairs and resampled together.

### 3a. Operational clarifications (2 Nov 2026, written before any code and before any run; they fix how the four practices act on the data, they do not change a decision of section 2)
The feature pipeline works on wallet-token rows (first-buy time and block slot, total SOL spent, swap count, last sell time, entry rank and token buyer count) and a table of the block slots in which a wallet traded. The practices therefore act as follows.
- **Unit of perturbation.** The evader's wallet-token rows and its block-slot rows (token by token). Only the pairs that contain an evader are re-scored; negatives, partners and every other wallet keep their control rows and control scores, so the paired drop is computed on the same negatives.
- **Size jitter:** the multiplicative noise is applied to each wallet-token total of SOL spent (the unit of the size features), one independent draw per wallet-token.
- **Delayed entry:** one independent delay per wallet-token; the evader's first buy, last sell and all its trades in that token move by the same delay (block slots by delay / 0.4 s). The evader's own entry rank in the token is recomputed against the unchanged first-buy keys of all other wallets; other wallets' ranks and the token's buyer count stay as in the control (second-order effects on partners are ignored and stated).
- **Periodic address rotation:** blocks of k consecutive tokens (by first-buy time) become separate addresses with their own wallet-token rows, block-slot rows and swap-count total (activity); a block with fewer than 5 swaps stays in and is counted in the coverage table.
- **Fresh wallet:** token-level cut: the evader's tokens whose first buy is before the cut time (fraction q of the validation window's time span) are removed; the new wallet's activity is the swap-count total of the tokens kept.
- **Identity (strength zero)** passes the same code path with no change and must reproduce the control rows of the evader pairs exactly (gate G1).

## 4. Statistic, decision rule, secondaries
- **Statistic:** drop = AUPRC(control) minus AUPRC(perturbed), per practice at the primary strength, per signal; AUC drop alongside. 95% percentile interval and one-sided p = (1 + number of resamples with drop <= 0) / (resamples + 1).
- **Family:** four practices in the transfer cell (configuration C), Holm at 0.05. A practice is **supported** (recovery lowered), **not supported** (interval includes zero or the drop is not positive), or **reversed** (recovery rises: reported as an artefact check, not as a finding).
- **Descriptive, never classifying:** funder and bundle cells; the dose grids (drop against strength); the restricted evaluation (co-trading positives against all negatives); the symmetric sensitivity; the maximum-aggregation sensitivity for rotation (observer's best case); coverage tables (share of perturbed wallets or pairs with an undefined feature, share of addresses below the floor).
- **Wording (applied mechanically, to be added to a wording file at close-out):** for a supported practice, "In a simulation on the validation window, [practice] applied to one wallet of each transfer-linked pair lowered the model's separation of linked pairs from co-trader pairs by [drop] AUPRC (adjusted p [p])." Never: that evasion works or fails in the real world; any statement about a person; any advice to evade; any pooled claim across practices.

## 5. Gates and checks (stop if they fail)
- **G1, identity:** with strength zero (no perturbation) the control reproduces the logged E-028 step 2b numbers of the validation window (point estimates to four decimals) and the saved scores to 1e-6, as the E-035 rehearsal did.
- **G2, the perturbation is what it says:** an independent verifier rebuilds the perturbed profile features for 200 sampled evader wallets per practice at the primary strength from the raw rows with its own code and must equal the script's (1e-9); an unperturbed partner or negative must be bit-identical to the control.
- **G3, nothing else moves:** the perturbed pair tables differ from the control only in rows of pairs with an evader wallet; counts of positives and negatives are unchanged (rotation: one scored positive per original pair).
- **G4, the verifier fails on corruption:** a `--selftest` that damages scores, a perturbed feature and a logged drop must be detected.

## 6. Threats and limits (to be stated with the result)
Simulation of four simple practices chosen by us, not observed behaviour; the model is not adapted to evasion (no adaptive defender, no adaptive adversary); only one wallet per pair evades; labels are a proxy for common control in a bot-heavy population; one window that is already exposed to model choice (X-28), so the result is exploratory by design; configuration C only; the primary strengths are our assumptions and the dose grids show their influence; a drop measures the model's reliance on the perturbed behaviour, not the effort an adversary needs. Dual-use: the practices are generic and the result is reported as exposure of public behaviour, never as guidance.

## 7. Before the run: tasks and time
| Step | Task | Who | When |
|---|---|---|---|
| 1 | Walker accepts or changes the decisions of section 2 | Walker | **done 2 Nov (all accepted as recommended, D63)** |
| 2 | Open the register entry (proposed) with the final rules; add the decision line | Claude | **done 2 Nov (E-042 proposed, D63)** |
| 3 | Write `scripts/rqc_simulation.py` (guards, perturbation harness, control, bootstrap), `scripts/verify_rqc_simulation.py` (independent rebuild, self-test) and the guard tests | Claude | 5 to 9 Nov |
| 4 | Rehearsal on the validation window (different go string, never logged): G1 to G4 pass | Claude | 9 to 10 Nov |
| 5 | Commit, push, tag `rqc-simulation-protocol` (the text frozen) | Claude on Walker's word | 10 Nov |
| 6 | Walker's go; run once; verifier; replay with `--no-log` | Claude | 11 to 13 Nov |
| 7 | Close-out: milestone file, ROADMAP, STATUS, PAPER_OUTLINE; wording sentence | Claude | 14 to 15 Nov |
If the harness for one practice (most likely delayed entry, which needs entry ranks and slots recomputed) is not verified in time, that practice is dropped from the confirmatory family before the tag and reported as not done, never run unverified.

## 8. Not decided here
Whether to run the same practices on the development window as a second, exploratory read; whether an adaptive defender (a model re-fitted on perturbed data) is worth a follow-up; how the results are drawn in the paper.
