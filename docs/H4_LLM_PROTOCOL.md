# H4 language-model comparison: protocol (stretch work; hypothesis H4)

**Status: DRAFT of 2 Nov 2026 (decision D67). Not accepted, not frozen, nothing run.** Walker and Ninad decide section 2 (recommendations are given, as for the RQ-c protocol). After acceptance: register entry opened as proposed, script and independent verifier written, a rehearsal that is never logged, then the file is committed and tagged `h4-llm-protocol`, and the single scored run waits for Walker's explicit go. Nothing is scored on validation before then. Task W2-48.

## 1. What is being tested, in plain words
H2 showed that a gradient-boosting model (B2) separates pairs that a public signal links from look-alike strangers using behaviour alone. H4 asks whether **a language model, fine-tuned on the same training pairs and shown the same information, separates them better.** If it does not, that is the answer and it is reported as such; the stretch work is cut first and never delays H1, RQ-a or RQ-c (D22).

The comparison is deliberately narrow. The language model gets **exactly the information B2 gets** (the configuration C pair features, written as numbers), so a gain could only come from how it uses that information, not from extra data. It is not a tool for identifying anyone, it never sees an address, name or free text, and it decides nothing alone.

**Why the frozen text needs fixing.** `docs/PREREGISTRATION.md` says H4 is tested "on ambiguous pairs (no tier-1 evidence)" with the "locked test agreeing in sign". Both parts no longer fit: (a) our labels *are* the public-signal links, so pairs with no public-signal evidence have no label (the label design of RQ-a, X-26); the behaviour-only analogue of "no tier-1 evidence" is configuration C, which hides the signal from the model; (b) the locked test was opened once for H2 (E-034) and cannot be a clean confirmation window again. This protocol replaces that text with decision 1 and decision 3 below, as a dated deviation (X-number to be assigned at acceptance).

## 2. Decisions for Walker and Ninad (recommendation first; none accepted yet)
| # | Decision | Recommendation and why |
|---|---|---|
| 1 | **What "ambiguous pairs" means** | **Configuration C (behaviour only) on the validation pair sets of E-028 step 2b**, transfer as the primary cell (the only signal that passed H2); funder and bundle run and reported as descriptive. Swap excluded (X-27); configurations A and B not run (inflated, X-26). Same pairs for every comparator. |
| 2 | **Input given to the model** | **Primary: the 30 behaviour features P01 to P30 of the pair, written as rounded numbers** (fixed template, fixed precision, missing values written as "n/a"): the same information as B2, so the question is about the method, not the data. A labelled variant with a richer shared-token timeline only if time allows. **Never** an address, a name, a token name or any free text (plan: attacker text cannot steer it). |
| 3 | **Windows and the locked test** | **Train on development only; compare on validation; do not use the locked test.** Validation is already exposed to model choice (X-28), so H4 is **exploratory by design** and makes no confirmatory claim; the locked test stays used up for H2. If you want a confirmatory H4 instead, it needs a second-use protocol, its own tag and a go, and it would blur the single-use rule: not recommended for stretch work. No tuning on validation. |
| 4 | **Model and licence** | **Qwen2.5-7B** (fits in fp16 at about 15 GB of the 32 GB V100, X-40); Llama-3.1-8B as fallback. **Not yet confirmed:** the exact licence of the chosen checkpoint and that its training cutoff is before 1 Dec 2024 (the plan asks for both); Ninad confirms from the model card before the first run and the protocol records the answer. |
| 5 | **Training** | **LoRA in fp16** (X-40) on the **development training pairs of the same cell** (for the transfer cell: transfer-linked positives and hard co-trader negatives, as B2's `C:transfer` training set, same labels). Validation pairs and locked-test pairs are never in training (a leak test checks this). One declared training configuration (rank, learning rate, epochs written here before the first run) with early stopping on a **development** held-out fold; no grid searched on validation. Pseudo-pairs (a wallet's two time halves) from the plan are **dropped**: they add a different label type and their own artefacts. |
| 6 | **Comparators** | On the same validation pairs: **B2 as frozen in E-034** (the transfer cell of configuration C), the **best label-free baseline** (A0, S0, AS0), and the **same model zero-shot and with a structured prompt, no fine-tuning** (the lesson of Luo et al., `docs/PRIOR_WORK.md`: report whether fine-tuning, not just prompting, matters). Primary comparison: fine-tuned model against B2. |
| 7 | **Effect measure and rule** | **AUPRC difference (fine-tuned model minus B2)** at 10:1 on the validation transfer pairs, paired component bootstrap with 1,000 resamples (as E-042), AUC and cost per pair (GPU seconds and tokens) reported. **H4 is supported** if the one-sided 95% lower bound of the AUPRC difference is above zero; otherwise it is reported as not beating B2 (also if it only ties). Single primary cell, so no multiplicity adjustment; funder, bundle, comparators descriptive. |
| 8 | **How many pairs are scored** | **Decide after a measured throughput check** (zero-shot, 200 development pairs: seconds and tokens per pair, never validation): full validation transfer set (110,000 pairs) if affordable, otherwise a **seeded subsample of positives with all negatives at 10:1 drawn from the same set**, size fixed in the protocol before the run and the same for every comparator. B2's number is recomputed on the same subsample, never taken from E-034. |
| 9 | **Single run and guards** | Same pattern as M8 and M9: go string `RUN-H4-LLM-ONCE`, clean tree, HEAD equals the commit tagged `h4-llm-protocol`, one logged scored run, result file written once; a rehearsal on development pairs with a different go string is never logged. |
| 10 | **Data handling** | **Only numeric pair features and numeric pair ids leave this machine** for Explorer: no wallet address, no seed list, no KOL information, no locked-test data. Adapters and checkpoints are not committed (size) but their sha256 is recorded. Walker confirms the university-cluster use is covered by the open ethics and terms-of-use items (W2-17, W2-10) before the first transfer. |
| 11 | **Prompt archive** | Every prompt template and the exact serialisation code are archived with the result (also feeds the course AI-use disclosure, W2-32). |

## 3. Design (as recommended; to be fixed at acceptance)
- **Pairs.** The validation pair sets of E-028 step 2b (floor 5, deny-list, no template filter, positives capped at 10,000 per signal, hard co-trader negatives at 10:1), configuration C features exactly as saved (`verify_pf_pairs_val.parquet`); training pairs from the development pair sets of the same cell.
- **Serialisation.** One fixed text template per pair (feature name, rounded value), orientation-fixed (the features are symmetric by construction, `docs/PAIR_FEATURES_SPEC.md`, but P22 depends on pair order in its last floating bit, found in E-042, so the pair order of the saved tables is kept); the model scores with the token probability of a fixed answer word (calibrated by the rank only: AUPRC and AUC need no threshold). 512 tokens or fewer.
- **Gates (stop if they fail).** G1: B2 recomputed on the evaluation pairs reproduces the E-034 and E-028 step 2b numbers (on the full set) or equals the independent recomputation (on a subsample). G2: no pair of validation or test appears in the training file (set intersection is empty). G3: no string that looks like an address or a name appears in any serialised input. G4: scoring the same pair twice gives the same score (determinism; inference seeded, fp16 documented). G5: the verifier's `--selftest` detects corruptions.
- **Verifier.** `scripts/verify_h4_llm.py`, independent: rebuilds the serialised inputs for a sample from the saved features, re-scores the sample from the saved adapter, recomputes all metrics with sklearn from the saved scores, re-implements the bootstrap, and checks the logged rows equal the result rows.

## 4. Threats and limits (to be stated with the result)
- Same information as B2 and a modest, bot-heavy slice of one platform and period (STATUS section 5): a language-model gain would be surprising and a tie is the expected outcome; either is reported.
- Validation is exposed (X-28): no confirmatory claim is possible; the result is exploratory by design.
- The construction artefacts of the pair sets (X-26, X-43: the exclusion of each pair's qualifying shared token) feed both models; a model may learn them. A gain over B2 would need a check that it does not come from such an artefact (section 5, descriptive).
- Fine-tuning variance: one training run per cell; a seed repeat is reported only if time allows.
- Cost per pair is measured on the V100 allocation of the course and is not a general cost.

## 5. Statistic, secondaries (descriptive; nothing chosen from them)
Paired AUPRC difference with interval; AUC; precision at fixed recall; zero-shot and structured-prompt comparisons; by-quartile score movement against B2 as in E-043 (where do the two models disagree); feature-group removal for the language model by blanking a group of features in the prompt (which groups it uses, compared with B2); cost per pair.

## 6. Before the run: tasks and time (proposal)
| Step | Who | Due |
|---|---|---|
| 1. Walker and Ninad decide section 2; D and X numbers assigned | Walker, Ninad | Wed 11 Nov |
| 2. Model card check (licence, cutoff) recorded; throughput check on 200 development pairs | Ninad | Thu 12 Nov |
| 3. Register entry (proposed), scoring and training scripts, verifier, leak and address tests | agent, Ninad | Sun 15 Nov |
| 4. Fine-tune on development pairs; rehearsal on development pairs (never logged) | Ninad | Tue 17 Nov |
| 5. Commit, tag `h4-llm-protocol`, push; Walker's go | Walker | Wed 18 Nov |
| 6. Single run, verifier, close-out (register, milestone file MX, STATUS, outline) | Ninad, agent | Fri 20 Nov (code freeze M10) |
If step 2 shows that the planned scoring does not fit the allocation by about 15 Nov, the subsample size shrinks (decision 8) before anything else is cut; if even that does not fit, H4 is reported as not run (cut order: stretch first, D22).

## 7. Not decided here
Whether to run a richer timeline variant; whether to repeat the training with a second seed; whether a confirmatory use of the locked test is wanted (recommended against); the collector checks S1, S2, S3, E1 (still on hold).
