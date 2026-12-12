# Hand-off of the paper to Ninad (11 Dec 2026)

Walker hands the paper to Ninad to finalize from Version 4. The report is due **15 Dec 2026**.
This file lists everything that is still open. Each item that touches the text also appears in the
paper as a highlighted **[CHECK (Ninad): ...]** marker (yellow, bold in the .docx and PDF).

## Where things are

- **Latest draft:** `paper_draft_v4.pdf` and `paper_draft_v4.docx` in this folder, built from
  `part1_front.md` to `part4_end.md`. **Edit the part files, not the .docx.**
- **History:** Version 3 (`../draft_v3/`, 1 Dec) holds your N1 to N7 review. Version 4 adds the
  items below. `DRAFT_NOTES.md` in this folder lists the changes of both versions.
- **Record:** numbers come only from the experiment register (`docs/EXPERIMENT_REGISTER.md`), the
  deviation log (`docs/DEVIATIONS.md`, 58 entries, next X-59) and `results/`. Cite the register ID;
  never type in a number that is not there.

## What Version 4 changed (from Version 3)

1. **The deviation log is at 58 entries.** Your X-58 row is in the counts (front matter, Section 3,
   Appendix D, where the errors are now 9) and in the regeneration limitation in Section 10.
2. **X-54 direction.** Section 4.2 and Section 10 state the direction as the deviation log does: a
   leaky stopping split tends to stop later, so it should **lower** B2's held-out scores. If so, the
   H2 gain is understated (conservative) and the H4 comparison is tilted **toward** the language model.
   Your suggested wording had both directions the other way round, so it was not used. Your point
   that the direction differs between H2 and H4 is kept.
3. **Your CRediT.** The software credit now also lists the checksum fix (X-55) and the verifier
   repair (X-58). "Data layer and Parquet conversion; linking signals" was **not** added: `git log`
   shows that code authored by Walker (007Byte). Your reproduction of it stays under Validation, as
   you asked: short and exactly true.

## Open items (in the paper as markers)

| # | Where | What to do |
|---|---|---|
| 1 | Title block note | Remove the note's draft wording and every marker before submission. |
| 2 | Section 4.2, B2 paragraph | Confirm the X-54 direction above, or correct it in both Section 4.2 and Section 10. |
| 3 | Section 10, "Regeneration on a second machine is partial" | Run the four blocked verifiers (`verify_rqc_simulation`, `verify_rqc_delay_diagnosis`, `verify_rqc_artefact_check`, `verify_linking_cost`) with the files in the OneDrive folder `Solana_Project_Backup/2026-12-01_for_Ninad_M10_intermediates` (hash list in its `MANIFEST_sha256.txt`; Walker shares the folder). Then update or drop the bullet and update E-048. |
| 4 | Author contributions | Walker confirms his own roles, and whether the course instructor goes in an acknowledgment or as supervision. |
| 5 | Appendix, evidence index heading | Apply the classes from your `paper_evidence_table_ninad.csv`. **That file never reached Walker's machine**, so none of your ten raises are applied. E-047 (exploratory) and E-048 (audit) are already in. |
| 6 | Evidence index, E-001 row | "311 of 311 on the second author's machine" is only in your message. Add the run to the E-001 register entry, or drop the clause. |

## Open items (not marked in the text)

- **The repository is public since 11 Dec (D69, X-59), history included.** Two text changes follow: the
  release sentence in Section 10 ("any public release has to be a new repository made from a snapshot
  without history") is no longer true, and the deviation log now has 59 entries (front matter, Section 3
  and Appendix D say 58; X-59 is a limitation, so 14 limitations).
- **Your review file `N4_review_draft_v2.md` never arrived either.** Version 3 applied the six items
  quoted in your message (Section 6.8 narrowed and the untimed download, the past tense for sign-off
  and X-55, both E-001 machines, the sampled 3.75%, the release plan). The other items of the
  fourteen still need applying.
- **Recall at 90% precision (H4).** 33.6% for the fine-tuned model against 43.4% for B2 implies a
  difference of -0.098, but `results/h4_llm_run.json` gives -0.0898. The paper does not cite these
  figures (the slides did). Check before citing either.
- **`MANIFEST_data_sha256.txt`** in the OneDrive data folder still needs regenerating with the
  normalized hashing of X-55 (your N5).
- **A smoke test that imports every `scripts/verify_*.py`** (your N5) is not written; it is a repo
  task, not a paper one.

## Building the paper

1. `npm install docx@9.5.1` in any folder outside the repository, and set `NODE_PATH` to its
   `node_modules`.
2. `node build_docx.js` writes `paper_draft_v4.docx`.
3. `python postprocess.py` turns on hyphenation.
4. PDF: `finalize.ps1` uses Word through Windows COM, so it does **not** run on macOS. Open the .docx
   in Word for Mac and save as PDF instead, then check the page count (16 now).

If you make a Version 5, copy this folder to `../draft_v5/`, rename `v4` to `v5` in
`build_docx.js`, `postprocess.py` and `finalize.ps1`, and point `../README.md` at it.

## Checks before submission

- No `[CHECK` or `[TODO` left in the part files.
- American spelling throughout (behavior, artifact, labeled, normalized, favor).
- No wallet address in the text (no base58 string of 32 to 44 characters), and no influencer name or
  handle: influencers appear only as `KOL_nnn` (CLAUDE.md hard rules).
- The counts in the text (48 experiments, 58 deviations) match the register and the log:
  `pytest tests/test_docs_in_sync.py` checks the next numbers.
- Credit for MELT (CC BY-NC) stays in Section 3 and in reference [7].
