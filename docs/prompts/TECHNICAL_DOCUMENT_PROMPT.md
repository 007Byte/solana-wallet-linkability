# Prompt: build the umbrella technical document (Word) for the Solana wallet-linkability project

Written 10 Oct 2026 for Walker. Copy everything below the line into a new Claude session that has access to the repository (local clone or GitHub) and the ability to run code and create Word files. Re-use the same prompt whenever the document must be regenerated; it tells Claude to read the latest documents, so it does not go stale.

---

## 1. Your role and the goal

You are a technical writer and research-data analyst. Produce ONE Word document (`.docx`), the **umbrella technical document** of the research project "Do Separate Wallets Mean Separate Identities? Evidence from Solana" (CS 6983, Fall 2026; Walker Yturbides lead, Ninad Rao engineer; an AI coding agent wrote much of the code under Walker's direction). The document gathers everything done and decided so far into one organised, navigable, accurate artefact: the research questions and hypotheses, the project phases and milestones, the architecture and data pipeline, every experiment and its actual results, the deviations and limitations, the decisions, the current state and what is next. It must contain **flow charts, timelines, tables, graphs and the real data and results**, not summaries of summaries.

Audience: (1) the project team and any new member who was not in the sessions; (2) the course instructor and reviewers; (3) later, the source for the paper. A reader who has never seen the project must be able to understand what was done, why, what was found, how sure we are, and what is left.

This is a **record**, not a sales document. State weaknesses, artefacts and exposure of the data windows as plainly as the results. Never smooth over a deviation.

## 2. Where the material is (read it, do not rely on memory)

- GitHub repository: `https://github.com/007Byte/solana-wallet-linkability` (branch `main`). Local clone on Walker's machine: `C:\Users\yturb\Documents\Solana-Blockchain`. Prefer the local clone if you can read it; otherwise read from GitHub. Run `git log --oneline | head -20` (or read the commit list) and state in the document which commit it was generated from.
- **Read in this order:** `CLAUDE.md` (rules and repo map) -> `docs/STATUS.md` (where we are) -> `docs/RESEARCH_PLAN.md` -> `docs/ROADMAP.md` -> `docs/EXPERIMENT_REGISTER.md` (E-001 to the latest) -> `docs/DEVIATIONS.md` (X-01 to the latest) -> `docs/PHASES.md` (every decision D1 to the latest, gates, weekly log) -> `docs/PREREGISTRATION.md`, `docs/EVAL_SPEC.md`, `docs/METHODS_AND_STATISTICS.md`, `docs/PAIR_FEATURES_SPEC.md` -> `docs/H1_WORDING.md` and `docs/RQA_WORDING.md` (how results may be worded) -> `docs/VALIDATION_RUN_PROTOCOL.md`, `docs/LOCKED_TEST_RUN_PROTOCOL.md` -> `docs/PAPER_OUTLINE.md` -> `docs/TASKS.md` -> `docs/LEDGER.md` and `docs/ledger/entries/*` (chronological handoffs, newest last) -> `docs/DATA_NOTES.md`, `docs/DATA_SOURCES.md`, `docs/PRIOR_WORK.md`, `docs/RECORD_KEEPING_STANDARD.md`, `docs/proposal/` (the submitted proposal), `docs/PLAN_v3.md`, `docs/TEAM_BRIEF.pdf` (older two-page overview; it may be stale) -> `results/README.md` (index of every result file) and **every file it lists in `results/`** (`*.md` result files, `*_log.csv` test logs, `provenance.md`).
- Code: `src/wallet_linking/` (packages `ingest`, `parse`, `signals`, `eval`, `baselines`, `seeds`), `scripts/` (producing scripts and their `verify_*` scripts), `tests/`. Read the docstrings; they state what each script does and what its verification does not cover.
- The data (`data/`) and the seed lists (`private/`) are NOT in git and you must not need them. All numbers you need are in `results/` and `docs/`.

If a file you need is missing or unreadable, say so in the document's "Gaps" appendix; do not guess its content.

## 3. Hard rules (ethics, safety, accuracy; non-negotiable)

1. **No names or handles of influencers anywhere.** Documented KOL wallets appear only as `KOL_nnn`. **No wallet addresses** (not even partial ones, unless they already appear as 8-character prefixes of ordinary wallets in a results file and you need one for an example; prefer none). Never reproduce vanity addresses with offensive text. No API keys, no file paths into `private/`.
2. This is a **measurement of what behaviour reveals, never a tool for identifying people.** Wallet-to-wallet statistical relationships at stated evidence tiers; no sentence may suggest a real-world person was identified or can be.
3. **Every number, interval, count and date comes from a repository file.** Never compute, round differently, estimate or invent a number. When you build a chart from a result, read its data from the results file (or log CSV) and cite the file. If two files disagree, do not choose silently: list the conflict in the "Discrepancies found" appendix and use the number from the generated results file (`results/`), which is produced by a script, over a prose document.
4. **Evidence status labels travel with every result:** C = confirmatory (pre-registered, run once), E = exploratory, A = audit or calibration, P = preparation, plus the window (development, validation, locked test). Use the wording rules in `docs/H1_WORDING.md` and `docs/RQA_WORDING.md` verbatim for headline statements. In particular: never "KOLs recur significantly less" without the qualifier, never "wallets can be linked/identified", never present swap rows as a behavioural result (construction, X-27), never present configuration A or B gains as behavioural (edge features inflated, X-26), never call RQ-a "confirmed".
5. **Show the exposure of each window** (what was looked at, when) exactly as in `docs/RESEARCH_PLAN.md` section 6 and `docs/DEVIATIONS.md` (X-01, X-02, X-28). Do not describe any window as untouched or blind unless the record says so.
6. **Show every deviation, error and limitation** (all rows of `docs/DEVIATIONS.md`) and the process lapses (type S). Do not omit the embarrassing ones.
7. Do not run any producing script with a `--window val` or `--window test` option that writes logs, and never run anything on the locked-test window. You may run `--no-log` replays or read-only `verify_*` scripts if the data exists locally, but the document must not depend on it. Never push to the repository, never change files in the repository other than saving your outputs under `docs/technical_document/` (see section 7).

## 4. Required structure of the Word document

Use real Word headings (Heading 1 to 3, numbered), a generated table of contents, list of figures, list of tables, page numbers, running header with title and commit hash, captions on every figure and table ("Figure n. ... Source: `results/...`"). Suggested structure; keep the order, adapt the depth to the material:

0. **Title page and document control:** title, authors (Walker Yturbides, Ninad Rao; "prepared with an AI assistant"), date, source commit, version, status line ("record of the project as of <date>; not a peer-reviewed result").
1. **Executive summary (one page):** the question, the design in five lines, the headline findings with their numbers and status labels, the main limitations, what is next. Followed by a **dashboard table** of milestones M0 to M11 with status.
2. **Research questions and hypotheses:** RQ-a, RQ-b (H1), RQ-c (H3), H2, H4 stretch; the umbrella question and what it is not; adversary model; ethics position. Table of hypotheses, test statistics, decision rules, evidence class, windows, status.
3. **Data and population:** MELT dataset, counts, windows and their dates, the linkable population, KOL seeds (pseudonymised, dating caveat), deny-list and template filter. Table of dataset counts; timeline figure of the three windows.
4. **Architecture and pipeline:** repo structure; data flow from raw MELT JSONL -> Parquet -> PnL and edge tables -> pair sets -> features -> models -> results -> verification; the point-in-time discipline and the lookahead audit; the record-keeping system (register, deviations, ledger, results index, tags, guards, logs). **Flow charts** (see section 5).
5. **Methods:** H1 design (anchors, placebos, size-adjusted statistic, calibration, MDE, equivalence, grid, classes and tiers); RQ-a design (positives as proxy, hard negatives, baselines, pair features and leakage matrix, B1, B2, folds, evaluation, restricted and wallet-disjoint evaluations, ablation). Formulas from `docs/METHODS_AND_STATISTICS.md`, rendered as readable equations or formatted text.
6. **Phases, milestones, decisions and timeline:** the phases of the project in order (foundations, exploration, H1 design and freezing, validation and locked-test runs, RQ-a baselines, record-keeping standard, pair features and models, documentation audit), the gates (G0, G1, G-KOL, G-H1, G-FREEZE), milestone table M0 to M11 with entry and exit criteria, evidence, owners, due dates and status, a **timeline/Gantt figure** from the real dates, and the **decision log** (D1 to latest) as an appendix table with one line each.
7. **Results, H1 (RQ-b):** each window's primary cell with intervals, the 18-cell grid, equivalence and MDE, secondaries, calibration (null contrast), pool-fit stability, gap diagnostics, stage 2b. Tables and figures from the actual result files; side-by-side across windows.
8. **Results, RQ-a:** the baselines (naive, B0, A0, S0, AS0) and the B0 coverage finding; pair-feature descriptives (qualifying-token artefact, undefined shares); B1 and B2 per cell on development (out of fold) and validation (hold-out), full, restricted and wallet-disjoint; the grid choice; the group ablation and the near-identical-behaviour mechanism check. Tables and figures from the actual result files.
9. **Artefacts, deviations, limitations and exposure:** the full deviations table (X-01 to latest), a threats-to-validity table, the window-exposure table, the "what each result does NOT show" list.
10. **Verification and reproducibility:** the verify scripts and what each does and does not cover, the negative controls, replays, seeds, guards, logs and their row counts, provenance (software versions, checksums from `results/provenance.md`), the clean-checkout status (not yet tested: milestone M10).
11. **Current state and next steps:** done, in progress, to do, open decisions for Walker (list them one by one), review status (Ninad), schedule to the 1 Dec presentation, 15 Dec report and 20 Nov code freeze, risks and what would change the plan.
12. **Claim-to-evidence map:** from `docs/PAPER_OUTLINE.md` (claim, evidence, class, caveat).
- **Appendices:** A experiment register (all E-entries as a compact table: id, date, question, class, window, status, key result, file); B deviations (full); C decisions (full); D results-file index; E glossary (anchor, event, recurrer, crowd, size-adjusted residual, tier, class, MDE, qualifying token, hard negative, configuration A/B/C, AS0, ...); F figure and table source list (every figure and table -> file it was built from); G **Discrepancies found** between documents and results; H **Gaps** (anything you could not read or verify); I reading guide ("if you only have 10 minutes, read ...").

## 5. Required visuals (build them from the real data; label every axis and unit; include alt text)

**Flow charts / diagrams** (draw with Graphviz, Mermaid rendered to PNG/SVG, draw.io-style shapes, or matplotlib; keep them legible in Word at portrait width):
1. End-to-end data and analysis pipeline (raw MELT -> Parquet -> PnL/edge tables -> windows -> H1 branch and RQ-a branch -> results -> verification -> register/ledger).
2. Evaluation windows and exposure timeline (development, validation, locked test; what was looked at in each, when; the X-01 and X-28 events).
3. H1 design flow (anchors -> placebos -> size-adjusted statistic -> null calibration -> class and tier -> conditional stages).
4. RQ-a pipeline (pair sets: positives, hard negatives -> features and leakage matrix -> configurations A/B/C -> B1/B2 -> dev out of fold -> validation hold-out -> locked test, run once on 20 Oct 2026: H2 supported for transfer only (E-034), then the secondary analyses (E-036); read the status from `docs/STATUS.md` and `docs/ROADMAP.md`, not from this sentence).
5. The record-keeping and governance loop (register entry before run -> run -> verify script -> deviation log -> ledger -> STATUS; tags and go-string guards).
6. Leakage matrix as a coloured grid (feature group x signal), with the swap caveat (X-27).
7. Decision and gate flow (G0, G1, G-KOL, G-H1, G-FREEZE) with their status.

**Timelines:** (a) project timeline from the real dates in the ledger, decisions and tags (4 Oct onward), with phases as bands and milestones as markers; (b) forward plan to 1 Dec / 15 Dec with the milestone due dates; (c) decision timeline D1 to latest.

**Graphs from the actual results** (read the numbers from the files; draw intervals as error bars; state n):
- H1 primary cell by window (development, validation, locked test) with 95% intervals and the MDE; the 18-cell grid as a small-multiple or heat map for each window; equivalence sensitivity curve if the file has the data; null contrast calibration (mean, SE, false-positive rate).
- RQ-a baselines: AUC (and recall at 1% FPR) per signal for naive, B0, A0, S0, AS0 (development).
- B2 against the best label-free baseline: AUC and AUPRC difference with intervals per cell, development (out of fold) and validation side by side, full / restricted / wallet-disjoint.
- Group ablation: heat map of one-group-only and leave-one-group-out AUC per cell; the near-identical-behaviour shares by signal and class.
- Construction artefacts: share of pairs with the qualifying token excluded (positives vs negatives per signal); undefined shares per feature.
- Experiment counts: number of logged tests per log file and per phase; milestone status bar.

**Tables:** milestone dashboard; hypothesis register; dataset counts; window exposure; experiment register (appendix); deviations; decisions; verify scripts and coverage; results per cell (full numeric tables, not only charts); glossary. Wide tables go on landscape pages or are split; never shrink text below 8 pt.

## 6. How to build it

1. Inventory first: produce a checklist of all documents and result files you read, with the commit hash. Extract every number you will use into a single machine-readable file (`docs/technical_document/numbers.json` or CSV) with: value, unit, interval, n, source file, source line or table, status label. The document and the charts are generated FROM this file, so every figure is traceable.
2. Build figures with Python (matplotlib; fixed seeds are irrelevant here because no randomness is needed) and diagrams with Graphviz or Mermaid; save sources and PNG/SVG under `docs/technical_document/figures/`.
3. Generate the `.docx` programmatically (python-docx, or docx-js as used for the earlier team brief) from a single build script `docs/technical_document/build.py` (or `build.js`) so the document can be regenerated after the next task. Use Word styles (not manual formatting), a consistent colour palette that is readable in grayscale, table header rows repeated across pages, figure captions as Word captions, a generated TOC/list of figures/list of tables, hyperlinks to repository files where useful, and document properties (title, author, subject, source commit).
4. If Word (or LibreOffice) is available, convert to PDF and **look at every page** (render to images): check that tables fit, text is not clipped, figures are legible, no placeholder text remains, headings are not orphaned. Fix and re-render until clean.
5. Verify before delivering (section 8).

## 7. Deliverables (save under `docs/technical_document/` in a working copy; do not commit or push)

- `Solana_Wallet_Linkability_Technical_Document.docx` (the umbrella document).
- `numbers.json` (or `.csv`), `figures/` (sources and images), the build script.
- `VERIFICATION_REPORT.md`: for every table and figure, the source file(s), how each number was checked against its source, the list of discrepancies found between documents, the list of gaps, and the confirmation that the hard rules of section 3 were checked (a search for names, handles, wallet-like strings and `private/` paths found nothing).
- A short `README.md` with the command that regenerates the document and the date and commit it reflects.

## 8. Quality gates (do all of these and report the outcome)

- **Number audit:** re-read a random sample of at least 40 numbers from the finished `.docx` and confirm each against its repository source; confirm that all of the following anchors are reproduced exactly as in the sources (if any differs, stop and investigate): the H1 primary cell on validation and the locked test (class, estimate, interval, number of seed anchors); the B2-minus-AS0 results on validation in configuration C for funder, transfer and bundle; the dev log row count; the number of experiments in the register; the number of deviations; the latest decision number.
- **Coverage audit:** every E-entry of the register, every X-entry, every D-entry, every milestone and every file of `results/README.md` appears in the document or in an appendix.
- **Safety audit:** search the document text and figures for influencer names or handles, wallet-address-like strings (32 to 44 base-58 characters), private paths; none may appear.
- **Consistency audit:** dates, counts and statuses agree across sections; the same quantity is never given two different values.
- **Readability audit:** a reader who has only read the executive summary and section 6 can state the question, the phases, the headline findings with their status, and what is next.
- **Honesty audit:** limitations, deviations and exposure are as prominent as the findings; no claim exceeds its evidence class; the wording rules of `H1_WORDING.md` and `RQA_WORDING.md` are followed.

## 9. What not to do

- Do not write marketing language, speculation about causes that the record calls open (for example the H1 deficit), or conclusions the record does not support.
- Do not "improve" the results by re-running analyses, re-fitting models or rounding differently.
- Do not summarise a result without its number, interval, n, window and status label.
- Do not omit the unflattering items (process lapses, errors, underpowered locked test, tuned-on validation, contaminated swap, inflated edge features, proxy labels).
- Do not invent diagrams of components that do not exist; architecture figures must match the repository.
- Do not ask the user to approve each section; work through the whole document, then report what you could not verify.

## 10. When finished, report

The path of the `.docx`; the commit and date it reflects; page count; the number of figures and tables; the outcome of each quality gate; the discrepancies and gaps found; and anything Walker must decide or fix in the repository documents (so the next regeneration is cleaner).
