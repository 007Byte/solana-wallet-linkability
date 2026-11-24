# Session of 23 to 24 Nov: the H4 logged run, fine-tuned model not better than B2

- **When:** 2026-11-24_1600
- **Who:** Ninad Rao + Claude
- **Task:** MX (H4 stretch), protocol steps 5 and 6
- **Commits:** protocol acceptance and tag; `train_h4.py` correction (X-57); `results/h4_llm_run.json`

## What changed

- **The protocol was accepted, corrected and tagged.** Walker accepted section 2 verbally on
  23 Nov and asked me to tag in his absence. I made the acceptance edits (status line, section 2
  heading, decisions 4, 7 and 8 recording the answers already obtained) and tagged
  `h4-llm-protocol`. The replacement of the frozen PREREGISTRATION text is recorded as X-56.
- **A fault was found and fixed before the run (X-57).** The memory fixes from the 13 Nov
  rehearsal had been applied with `sed` on the cluster and never committed, so the repository
  copy of `train_h4.py` still held the pre-rehearsal configuration. Copying it to the cluster
  overwrote the fixed one and the first two attempts failed out of memory at 31.2 GB with
  40,370,176 trainable parameters against the rehearsal's 10,092,544 (jobs 12088610 and
  12091347). The first tag therefore pointed at code that contradicted its own decision 5; the
  script was corrected and the tag deleted and recreated on the corrected commit.
- **Training, single run.** 31,433 development `C:transfer` pairs after the wallet-disjoint
  split, fold coverage 39.9%. Early stopped at step 1400 with the best checkpoint at step 1000,
  stopping-fold loss 0.14624. 5 h 39 m on a V100-SXM2-32GB. Adapter sha256
  `a661c0c82cdc15e4d61e1599736588874a8c0b468c08214c6349d6ccc2703f6d`. The saved configuration
  matches decision 5 field for field.
- **Scoring, three jobs.** 110,000 validation transfer pairs per comparator. G3 and G4 pass on
  every pass. 0.0773, 0.0706 and 0.0830 GPU seconds per pair for fine-tuned, zero-shot and
  structured prompt.
- **The logged comparison**, go string `RUN-H4-LLM-ONCE`, clean tree, HEAD at the tag:

  | comparator | AUPRC | AUC | pAUC | P@FPR 1e-3 | R@P=0.90 | P@100 | distinct scores |
  |---|---|---|---|---|---|---|---|
  | fine-tuned | 0.8040 | 0.9638 | 0.3567 | 0.9495 | 0.3359 | 0.9900 | 841 |
  | zero-shot | 0.1787 | 0.7049 | 0.0124 | 0.0594 | 0.0000 | 0.0589 | 87 |
  | structured prompt | 0.1412 | 0.6717 | 0.0037 | 0.0755 | 0.0000 | 0.0800 | 81 |
  | B2 | 0.8260 | 0.9655 | 0.4162 | 0.9588 | 0.4338 | 1.0000 | 109,719 |

  Primary: AUPRC difference (fine-tuned minus B2) **-0.0113**, two-sided interval -0.0480 to
  +0.0472, one-sided 95% lower bound **-0.0441**. 1,000 resamples, seed 20261103.
  **Verdict: not better than B2.**

## How it should be read

- **A tie, not a loss.** The interval straddles zero and is wide relative to the gap. All eight
  secondary metrics point the same way and every one of their intervals includes zero, so the
  verdict does not depend on the choice of metric. That is what the operating-point metrics were
  added for.
- **The usable number is recall at a precision floor.** At 90% precision B2 recovers 43.4% of
  transfer-linked pairs and the fine-tuned model 33.6%. Zero-shot and the structured prompt
  recover **nothing** at that floor. That contrast is more interpretable than any AUPRC.
- **Fine-tuning works; prompting does not.** From 0.1787 zero-shot to 0.8040 fine-tuned, against
  a floor of 0.0909 at 10:1. The structured prompt is *worse* than no prompt (0.1412), which is
  the Luo et al. lesson decision 6 was built to test.
- **Cost.** About 5 h 39 m of training and 7 GPU-hours of scoring, against minutes for B2, for a
  result indistinguishable from it.

## Not verified

- **Fine-tuning variance is the size of the gap.** The 13 Nov rehearsal, same configuration and
  seed, gave 0.8151; this run gives 0.8040, a spread of 0.0111 against a measured gap to B2 of
  0.0113. One training run per cell was declared (section 4), and no seed repeat was run, so the
  deficit cannot be distinguished from retraining noise.
- **fp16 quantisation.** B2 produces 109,719 distinct scores across 110,000 pairs; the fine-tuned
  model produces 841 and zero-shot 87. Heavy ties penalise AUPRC because tied pairs cannot be
  separated. Part of the gap may be score resolution rather than discriminative ability; this was
  not measured.
- The adapter was not re-scored by the verifier, because it lives on Explorer and was not
  transferred; the sha256 is recorded from `train_meta.json` rather than recomputed here.

## State left behind

- `results/h4_llm_run.json` and its `.scores.parquet`, written once. Score files, pair files and
  the B2 column are in `data/derived/` and are not committed (decision 10).
- Adapter at `$HOME/h4_adapter` on Explorer, not committed (size), sha256 above.
- Jobs: training 12095xxx; scoring 12107898, 12107899, 12107901.

## Open questions

- The paper says H4 "has not had its protocol accepted or its single logged run, and no H4 result
  is claimed" (Section 8). That is now wrong in both halves and needs rewriting before the report.
- Whether to report the variance finding as a limitation or to run a second seed. A second seed
  costs another 5.5 hours and would turn "cannot be distinguished from noise" into a measurement.
  My view: report it as a limitation; the result is a tie either way.

## Do not redo

- The logged run is single-use. `combine_h4.py` refuses to overwrite `results/h4_llm_run.json`,
  and a second run would be a deviation, not a refresh.
