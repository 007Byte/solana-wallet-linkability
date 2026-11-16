# Session of 9 to 13 Nov: H4 rehearsal complete, the fine-tuned model ties B2

- **When:** 2026-11-13_1500
- **Who:** Ninad Rao + Claude
- **Task:** MX (H4 stretch), step 3 and step 4 of the protocol
- **Commits:** `src/wallet_linking/llm/` (serialisation, training, scoring, combine, verifier); this entry

## What changed

- **Step 3 artefacts written.** `serialise.py` (one fixed template, archived under decision 11),
  `train_h4.py` (LoRA fp16, declared CONFIG), `score_h4_one.py` (one comparator per job),
  `combine_h4.py` (merge and primary comparison, decision 9 guards) and
  `verify_h4_llm.py` (independent verifier with `--selftest`). The verifier does not import the
  producing scripts: the template, the metrics and the bootstrap are re-implemented from the
  protocol text.
- **Step 4 rehearsal run, nothing logged, go string `REHEARSE` throughout.**
  - Training: development `C:transfer` cell, 31,433 pairs after a wallet-disjoint split,
    fold coverage 39.9%, 12,470 pairs in the stopping fold. Early stopped at step 1400; best
    stopping-fold loss 0.1479 at step 1000. 5 h 33 m on a V100-SXM2-32GB.
  - Scoring: 110,000 validation transfer pairs, three comparators, each as its own job.
    G3 (no address-like string) and G4 (determinism) pass on every pass.
    0.0766, 0.0717 and 0.0848 GPU seconds per pair, matching the 3 Nov throughput check.
- **Result of the rehearsal (not a logged number; the run has not happened):**

  | comparator | AUPRC | AUC |
  |---|---|---|
  | fine-tuned | 0.8151 | 0.9646 |
  | zero-shot | 0.1787 | 0.7049 |
  | structured prompt | 0.1412 | 0.6717 |
  | B2 (E-034 frozen, recomputed on these pairs) | 0.8260 | 0.9655 |

  Primary: AUPRC difference (fine-tuned minus B2) -0.00217, two-sided interval
  -0.0378 to +0.0631, one-sided 95% lower bound -0.0342, AUC difference -0.00059.
  1,000 resamples, seed 20261103. **Verdict under decision 7: not better than B2.**
- **Reading.** The difference is indistinguishable from zero rather than a loss: the interval is
  wide relative to the gap. Fine-tuning moves the model from near chance (floor 0.0909 at 10:1)
  to parity with B2; the structured prompt does not help and is slightly worse than no prompt,
  which is the Luo et al. lesson decision 6 was built to test. The cost difference is the
  substantive point: about 12.5 GPU hours against minutes for B2.

## How it was verified

- `verify_h4_llm.py --selftest` passes: the clean case stays clean and four separate corruptions
  (metric, positive count, bootstrap bound, verdict) are each caught by the check meant for them.
- B2 scores were taken from `verify_rqa_run_scores_val.parquet`, cell `C:transfer`, joined on the
  pair key `ia * 4294967296 + ib`: 110,000 of 110,000 matched, 0 missing.
- The pair file regenerated on 10 Nov is byte-identical in size (13,764,040) to the one scored on
  3 Nov, so the row order used for the B2 alignment is the one that was scored.
- `combine_h4.py` merges on `(signal, ia, ib, label)` with `validate="one_to_one"`, so a
  misalignment fails rather than passing silently.

## Not verified

- The B2 number quoted here is recomputed on the validation window, not the locked test; it is not
  the E-034 headline figure.
- `peft` 0.13.2 and `trl` 0.12.1 are about a year older than `transformers` 4.57.6. Training ran
  without error, but the combination is not one upstream tests.
- Whether the mystery cancellation of job 11774821 (12-hour limit, stopped at 4:01:44, no recorded
  reason) was pre-emption or a Slurm controller restart. Job ids reset from eight digits to three
  shortly afterwards, which is suggestive but not evidence.

## State left behind

- Adapter at `$HOME/h4_adapter_rehearsal` on Explorer (not committed, decision 10; sha256 in
  `train_meta.json`). Score files and metadata on Explorer; the rehearsal outputs are not in
  `results/` and not in the register, per decision 9.
- Scoring is now split into three jobs of about 2.3 hours each rather than one of seven, after the
  cancellation above. The partition allows two concurrent GPU jobs per user.
- Two script faults found and fixed after the rehearsal: the meta file was written as
  `h4_scores_ft.meta.json` rather than `...parquet.meta.json`, and the `adapter` field was recorded
  on passes that did not load one.

## Open questions

- **Decision 5 needs updating before the tag.** The rehearsal forced attention-only LoRA targets and
  micro-batch 2 with gradient accumulation 16: the full module set at micro-batch 8 reaches 30.9 GB
  and fails on a 32 GB card. The protocol does not yet record this.
- The protocol still reads "none accepted yet" in section 2 and there is no `h4-llm-protocol` tag,
  so `combine_h4.py` cannot pass its decision 9 guard.
- Early stopping evaluated every 200 steps of roughly 1,960; the minimum at step 1000 is therefore
  located coarsely. `eval_every_steps` of 50 would be better for the logged run.

## Do not redo

- Do not rerun the rehearsal to refresh a number: it is not a logged result and nothing depends on
  it. The logged run is a separate single-use run with the go string `RUN-H4-LLM-ONCE`.