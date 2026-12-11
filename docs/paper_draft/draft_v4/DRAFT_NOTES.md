# Paper Version 4 (11 Dec 2026): the latest draft

**This folder is the latest draft.** `paper_draft_v4.pdf` and `paper_draft_v4.docx` are Version 4: Version 3 (`../draft_v3/`, unchanged) plus the deviation log at 58 entries (X-58, the E-046 verifier defect, in the counts, the error class and the regeneration limitation); the direction of the early-stopping bias (X-54) in Section 4.2 and the limitations, stated as in the deviation log (it should understate B2: H2 gain conservative, H4 tilted toward the language model), not in the second author's suggested wording, which states the direction the other way; his software credit extended to the checksum fix (X-55) and the verifier repair (X-58). His requested data-layer and linking-signal software credit is not added: that code is authored by the first author in git; his reproduction of it stays under validation. Not yet applied: the other items of his review file and his evidence-table columns (files not received). Remaining markers: first author's CRediT, evidence-table classes.

Version 3 notes, kept for the record: **This folder is the latest draft.** `paper_draft_v3.pdf` and `paper_draft_v3.docx` are Version 3: Version 2 (`../draft_v2/`, unchanged) with the second author's review applied. Changes: Section 6.9 (H4 logged run, E-047); limitation on the partial second-machine regeneration (E-048) and the unchecked H3 and cost results; sign-off given (X-21) and line-ending defect fixed (X-55); provenance versions and the clean-install difference; release-plan sentence; Section 6.8 narrowed to already-selected candidate pairs; the sampled co-trader rate; E-001 machine dependence; CRediT for the second author; evidence index 48 entries; deviation summary 57 entries. Not yet applied: the other items of the second author's review file and his evidence-table columns (files not received); the X-54 direction wording (see the agent's note to Walker). Remaining markers: first author's CRediT, evidence-table classes.

## Draft v1 notes (14 Nov 2026)

Draft v1 of 14 Nov 2026 (agent, for Walker's review). Files (in this folder, for Version 2): `paper_draft_v3.docx` (Word, ACM two-column layout modeled on the CCS '24 sample paper Walker supplied), `paper_draft_v3.pdf` (export of the same file). Revision 193 (the Claude Doc and the snapshots in `docs/paper_draft/`) is unchanged and remains the full-length reference.

## How it is built (so it can be regenerated)
1. `python make_figures.py` (system Python with matplotlib) draws the seven figures from the data files in `../figures/` (the same files that built the rev 193 charts, parsed from the results files named in each caption).
2. `node build_docx.js` (needs the npm package `docx`; set `NODE_PATH` to where it is installed) turns `part1_front.md` to `part4_end.md` into `paper_draft_v3.docx`.
3. `powershell -File finalize.ps1` opens the file in Word, turns on hyphenation, saves it and exports the PDF.
The text lives in the four `part*.md` files; edit those and rebuild, or edit the .docx directly once the structure is settled.

## Format
ACM sigconf-like: US Letter, 7.0 in text block, two columns with a 0.33 in gutter, single-column title block, abstract, CCS concepts and keywords in the left column, numbered sections, booktabs tables (captions above), figures with captions below, full-width floats for wide tables and figures, numbered references in ACM style. Fonts: Times New Roman 9 pt body and Calibri headings, because Linux Libertine and Biolinum (the ACM fonts) are not installed on this machine. With the ACM fonts the page count would rise slightly. Register and deviation identifiers appear in parentheses, for example (E-034), and citations in square brackets, for example [7].

## Decisions taken in the draft (each one is Walker's to reverse)
| Decision | Why | Alternative |
|---|---|---|
| Order H1, H2, H3 everywhere (abstract, introduction, results) | H1 is the declared primary result (CLAUDE.md) and the hypothesis numbers then read in order | Lead with H2 (the title's question and the one supported confirmatory result), as the rev 193 abstract did |
| Section 5 of rev 193 (pre-registration and record-keeping) merged into Section 3.5, tag table moved to Appendix A, window-exposure table replaced by Figure 1 | Figure 1 is the planned "Fig 1" (pipeline and window exposure) and shows the exposure at a glance | Keep the exposure table in the body |
| Figures 3 and 4 of rev 193 (equivalence sensitivity, calibration) and Figure 7 (locked-test secondaries) moved to Appendix B; Figure 5 (the grid) kept in the body as Figure 3; Figure 8 (ablation) kept as Figure 4 | Body figures carry the headline and the mechanism; the others support numbers stated in the text | Any of them back in the body (about a third of a page each) |
| Figure 6 of rev 193 (baselines: AUC and recall per signal) dropped | B1 AUC and per-window B2 recall are not in the results files (W2-56) | Build it only from numbers that exist |
| Appendix B of rev 193 (novelty table) removed | marked "remove before submission" | none |
| H3 funder and bundle rows added as columns of Table 8 from `results/rqc_simulation.md` sections 3 and 4 | one table instead of scattered numbers; two numbers are new to the paper (funder jitter +0.008 and funder delayed entry -0.019) | keep prose only |
| Behavioral distinctiveness (E-006, E-007) moved from Section 7.5 to Appendix E, with the `[CHECK]` on dual-use framing kept | the framing is Walker's open decision; the evidence table proposed "register only" | drop it entirely (saves about a third of a page) or return it to the body |
| Lead-time profile (E-011) kept as Section 5.5 | RQ-b asked "how far ahead"; this is the only evidence on it, labeled raw and not size-adjusted | appendix |
| Reference-quality notes (Hu et al. read at abstract level only; Victor 2020 and Zhou et al. 2024 confirmed by metadata only; Ding et al. venue from the URL; Li et al. venue unconfirmed) moved out of the paper into this file | a submitted paper does not carry them; they remain open checks (W2-56) | keep them in the paper until checked |
| The 20-token gap, the H4 status, the seed-address git history, W2-10, W2-17, the prompts (W2-32), CRediT, Ninad's sign-off, the X-45 and X-47 decisions and the author addresses are left as highlighted `[TODO]` or `[CHECK]` markers | they need Walker's or Ninad's answer | none |

## Verification of this draft
- An independent agent checked about 800 numbers in the four part files (every table cell included) against `results/`, `followup_results/`, the register, the deviation log, the git tags and `results/provenance.md`: no number was wrong. All four `part*.md` files were then checked as the text stood; later edits were the wording fixes below, not new numbers.
- It found 14 wording problems where the condensed text went beyond the evidence (mostly caveats that rev 193 carried): H3 "barely lowered" instead of "no supported drop; two inconclusive", the symmetric-run jitter row, the planted-effect reach, the second author's 9-of-10 verifier result, the scope of the verification claims, slots versus wallets in the rotation check, the E-044 caveat, the E-037 size flag, the label on descriptive H3 rows, p-values in Table 1, the test-window excess, X-29 as a lapse, the artifact count and the E-018 quantity. All 14 are fixed.
- Two items could not be verified from the repository: "6,000 Pump.fun coins" for Ding et al. (the repository documents that figure for Luo et al. only), now removed from the sentence; and the search date of 12 Nov 2026, which comes from rev 193 Section 2.
- `pytest` passes (96 tests) with the draft folder present.

## What was cut or shortened (all still in rev 193 and the register)
- The "what this section does not cover" paragraph of H1, shortened to Sections 5.3 and 5.5.
- Per-window deny-list removal shares for development and test (validation kept), the template-filter numbers for validation and test, B1 validation AUPRC, the development restricted gains beyond Table 5, the bucket-offset KS on the test, the E-044 per-subset numbers, the planted-effect 1% rotation figure, the size-balance sentence of E-037, the one-hour follower numbers of E-038, and the 45,589-token SOL-conservation detail is kept but shortened.
- Section 2 shortened to five paragraphs; all 19 references kept.
- Limitations and ethics condensed to bullets and short paragraphs; the five ethics markers kept.

## Open items for Walker (in order of the task list)
1. The decisions due Mon 16 Nov (H4, X-45, X-47, early-stopping rerun, dual-use framing, M8): each one changes a marked sentence in Sections 8, 9 or Appendix E.
2. Ninad's review of this draft (or of rev 193) and his X-21 sign-off.
3. Whether the final paper uses this file (Word) or goes back into the Claude Doc. The Claude Doc started for draft v1 (https://claude.ai/artifact/3XgS9gYhg4JEEUahHCEth7) holds only an earlier Introduction and is superseded by this Word file; it can be deleted on Walker's word.
4. Not verified by the agent: how the PDF looks with the official ACM fonts; whether the course requires the official ACM template file.

## Revision of 17 Nov 2026: Version 2 (Walker's decisions, D68)
Answered: author e-mails; the 20-token gap (E-001 addendum, `results/pnl_token_coverage.md`); H4 status; option B for the hand-off folder; terms of use (Internet Archive now cited as [8], references renumbered); ethics determination; prompts marker removed; CRediT drafted; distinctiveness moved into the body (Section 6.7). New Sections 5.6 (E-046, H1 by leaderboard list) and 6.8 (E-045, cost of linking). The file is now 16 pages. Build note: `docx` 9.5.1 was installed outside the repo, and `postprocess.py` now adds `w:defaultTabStop` when that version omits it. Remaining markers: freeze, Ninad's sign-off, public-release plan, CRediT confirmation, evidence-table classes.
