# M10 regeneration on a second machine (W2-53)

Run 2026-12-01T04:27:55+00:00 on `darwin`, Python 3.13.12, commit `028b4da4f9d4`, working tree NOT CLEAN.

**26 of 31 verifiers passed.** 1 need attention.

Comparison is by recomputed numbers and content digests, never by file hash: rebuilt Parquet files hash differently from the originals even when their rows are identical (X-55 and the second reading of 3 Nov).

| Result | Status | Detail | Seconds |
|---|---|---|---|
| `verify_ablation_dev_read` | **PASSED** | 4 checks | 53 |
| `verify_b0_dev_read` | **PASSED** | 7 checks | 20 |
| `verify_baselines_dev_read` | **PASSED** | 5 checks | 3 |
| `verify_denylist` | **PASSED** | 1 checks | 4 |
| `verify_edges` | **PASSED** | 6 checks | 81 |
| `verify_followup_followers` | **PASSED** | 123 checks | 15 |
| `verify_followup_group_recurrence` | **PASSED** | 201 checks | 62 |
| `verify_followup_planted_effect` | **PASSED** | 7 checks | 24 |
| `verify_followup_size_matched` | **PASSED** | 17 checks | 36 |
| `verify_followup_turnover` | **PASSED** | 59 checks | 5 |
| `verify_gap_diagnostics` | **PASSED** | 2 checks | 1 |
| `verify_h1_by_source` | **ERROR** | KeyError: 'kol' | 0 |
| `verify_linking_cost` | **MISSING INPUT** | a git-ignored intermediate is not present | 0 |
| `verify_model_dev_read` | **PASSED** | 8 checks | 2 |
| `verify_model_val_read` | **PASSED** | 5 checks | 5 |
| `verify_pair_features` | **PASSED** | 5 checks | 10 |
| `verify_placebo_diagnostics` | **PASSED** | 8 checks | 7 |
| `verify_pnl` | **PASSED** | 2 checks | 1 |
| `verify_pseudopair_inputs` | **PASSED** | 1 checks | 2 |
| `verify_pseudopair_transfer` | **PASSED** | 1 checks | 4 |
| `verify_rqa_failure_analysis` | **PASSED** | 5 checks | 1 |
| `verify_rqa_locked_test_run` | **PASSED** | 8 checks | 1027 |
| `verify_rqa_offset_check` | **PASSED** | 8 checks | 10 |
| `verify_rqa_sensitivity` | **PASSED** | 7 checks | 30 |
| `verify_rqa_test_prep` | **PASSED** | 10 checks | 3 |
| `verify_rqa_test_secondary` | **PASSED** | 22 checks | 97 |
| `verify_rqc_artefact_check` | **MISSING INPUT** | a git-ignored intermediate is not present | 1 |
| `verify_rqc_delay_diagnosis` | **MISSING INPUT** | a git-ignored intermediate is not present | 1 |
| `verify_rqc_simulation` | **MISSING INPUT** | a git-ignored intermediate is not present | 1 |
| `verify_specificity_2b` | **PASSED** | 9 checks | 12 |
| `verify_sweep` | **PASSED** | 9 checks | 12 |

## Environment

| Component | Version |
|---|---|
| python | 3.13.12 |
| numpy | 2.5.5 |
| pandas | 3.1.1 |
| scipy | 1.18.1 |
| sklearn | 1.9.1 |
| duckdb | 1.5.6 |
| pyarrow | 26.0.1 |

## Content digests of `data/derived` (185 tables)

First 12 shown; the full set is in the JSON beside this file.

| Table | Content digest |
|---|---|
| `denylist_dev.parquet` | `0d3fa547bd812481` |
| `denylist_test.parquet` | `fedda74d4fcaef34` |
| `denylist_val.parquet` | `8cd369e63d4f4abd` |
| `edges_bundle.parquet` | `8abc5c64cd758bce` |
| `edges_funder.parquet` | `f4272087151337ed` |
| `edges_swap.parquet` | `7f81379ef640bf2a` |
| `edges_transfer.parquet` | `320b7c1e4d295f95` |
| `followup_f01_anchors_addr_crowd.parquet` | `ee90c04179b9e4b9` |
| `followup_f01_anchors_bundle.parquet` | `45192947c20fd18a` |
| `followup_f01_anchors_drop_top10.parquet` | `4f4407f2a7da4fe8` |
| `followup_f01_anchors_funder.parquet` | `a278f4e447d52665` |
| `followup_f01_anchors_identity.parquet` | `6f28702674a69385` |

## What this does and does not show

- It shows that a clean checkout of the code, with the declared dependencies, reproduces every logged number from the saved inputs.
- It does not rebuild the derived tables from the raw MELT files; those come from `--data`. A full rebuild is hours of compute and is a separate exercise.
- Per-verifier output is in `results/m10_logs/`.
