# Proposal v3: data sources, definitions, LLM design, dataset table, prior-work lessons

- **When:** 2026-10-09 08:49
- **Who:** Walker + agent
- **Task:** PROPOSAL-V3
- **Commits:** (none yet)

## What changed
Walker reviewed proposal v2 and asked for: a list of data sources (now and later) and the long-term resources; a definition of the live product and its building blocks (and the LLM);
lessons from arXiv 2601.08641; a defined base-rate null model and early-entry measurement, with metrics or rough ideas; the current leaderboard to be gathered and run against the database as well;
how non-wallet accounts are determined; numbered metadata; more than three design commitments; more detail on the LLM; scope limits that say what a consistent group of wallets means and what needs more data;
metrics that do not hard-wire a 30-second window (consistency first, then lead time); and a dataset table. The page limit is relaxed for now (10 pages); trim later.

- **New:** `docs/DATA_SOURCES.md` (now, next, later, with terms and verification status), `docs/PRIOR_WORK.md` (lessons from Luo et al., MELT, the TIST paper, commercial tools),
  `scripts/dataset_summary.py` and `results/dataset_summary.md`, `scripts/early_entry_profile.py` and `results/early_entry_profile.md`.
- **Spec:** `EVAL_SPEC.md` section 8 rewritten: RQ-b in three stages (recurrence, group consistency, lead time), definitions, the base-rate null model, stage 2 and 3 metrics, rough scale (v0.3 draft, needs Ninad). The 30 s co-trader window stays only as a negative-control definition inside the linking evaluation, not in the proposal's metrics.
- **Plan:** `PLAN_v3.md` section 0 gained the live-product layers and the mapping from blocks to layers; section 6 gained the WalletLM structure (role, base model, QLoRA, input, output, training data, evaluation, safety).
- **Tasks:** W2-13 (more leaderboard snapshots, run each against the database), W2-14 (finalise null model and the three stages with Ninad).
- **Proposal v3 (OneDrive):** `Project_Proposal_clean_v3.docx` and `.pdf` (10 pages, no tracked changes); `Project_Proposal_working.docx` has the tracked version. Five tables: data sources, dataset at a glance, blocks to live product, WalletLM design, rough scale.

## How it was verified
- Dataset numbers come from `scripts/dataset_summary.py` (counts match `docs/DATA_NOTES.md`: 45,609 and 45,792 tokens, 30,833,764 and 187,697,213 trades, 7,023,839 wallets). The 41,470 in the MELT paper is a different count (3,906 of our tokens lack MELT's feature rows); stated as such, not reconciled to the unit.
- Early-entry numbers come from `scripts/early_entry_profile.py` (development and validation windows only, deny-listed accounts and creators removed). **Descriptive, raw, before any null model: no claim rests on them.**
- Luo et al.: read from the arXiv HTML (v3) through a summarizing fetch; the PDF text was unreadable. Their method details are used qualitatively; every number from the paper is marked "verify" in `PRIOR_WORK.md` and none is in the proposal.
- The LibKey scholarly connector was available but needs an OAuth login by Walker; not used. NOT verified: the "WalletLM training cutoff" claim (the base model's cutoff has to be checked before 1 Dec 2024).

## State left behind
- Raw profile (development window): 71 anchors, 8,405 events; 217,657 candidate wallets before an anchor at least once; 4,716 on 5+ events; median lead time 148 s (81 s for recurrers); only 3% of recurrers are first-ten buyers in half their tokens. About 156 recurrers per anchor, so 97% of events contain one by chance: group consistency is meaningless without the null. This is the strongest argument for building the null model (W2-03, W2-14) before any RQ-b claim.
- Current leaderboard page: 50 wallets, 23 in MELT, 19 of its wallets meet the activity rule (some are also on archived lists); already part of the 175 and 142. The step that is NOT done: more snapshots (W2-13), because our fetch tool cannot reach the archive; Walker has to save them.

## Handoff: next steps for whoever picks this up
- Ninad: read `EVAL_SPEC.md` section 8 and agree or amend the null model and the three stages (W2-14), review `parse/denylist.py`, `parse/templates.py`.
- Walker: save more Wayback snapshots; terms-of-use review (W2-10); decide the swap tier (W2-12); trim the proposal to the page limit once content is final.

## Do not redo
- Do not quote the raw early-entry counts as findings. Do not put numbers from Luo et al. into any document before checking the paper's tables.

## Open questions
- Is a 3-stage RQ-b (recurrence, group consistency, lead time) what Ninad wants to build, and does the pre-registration need new hypotheses (H3 is worded for linked wallets)? H3 in `PREREGISTRATION.md` has not yet been rewritten to the staged form; it must be before the locked test.
