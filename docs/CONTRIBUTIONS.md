# Contributions and AI-assistance disclosure

Maintained as work happens; the paper's contributions statement (CRediT roles) and the course's AI-use disclosure are written from this file. Roles are those of the CRediT taxonomy. The entries below are what the repository record supports (ledger entries name who did the work: "Walker + agent" means Walker directed and decided, the AI agent implemented under that direction, results were verified by independent scripts). Walker and Ninad should correct and complete their own rows.

## Contributors
Ninad Rao's column updated 11 Dec 2026 from the record (it had read "not yet delivered" and "pending" since October); Walker's column awaits his confirmation.

| Role (CRediT) | Walker Yturbides | Ninad Rao | AI agent (Claude Code) |
|---|---|---|---|
| Conceptualization | research questions, hypotheses, framing, all decisions D12 to D49 | | proposals of designs and baselines on request (decisions stayed with Walker) |
| Methodology | design choices and approvals (placebo design, Amendment A, protocols) | review of bins and matching (reported approved; to be documented) | drafts of definitions, statistics and protocols; error detection (X-04 to X-06) |
| Software | direction and review | language-model training, scoring and verification scripts (H4, E-047); cross-platform checksum fix (X-55); repair of the E-046 verifier (X-58). The data layer first assigned to him (W2-02) was built in Walker's sessions | most of `src/` and `scripts/` written on request, with tests |
| Validation | review of results, decisions on reruns | independent reproduction of the data layer on a second machine; second reading of the H2 code and re-run of its locked-test verifiers, signed off (X-21); clean-checkout regeneration (E-048) | independent verify scripts for every result |
| Formal analysis | interpretation, wording decisions | | execution of analyses, tables |
| Investigation | data acquisition (MELT, leaderboard snapshots) | H4 throughput measurement, rehearsal and logged run (E-047); the GPU environment (resources) | |
| Data curation | seed lists, registry, private handling | | derived tables, deny-list, templates |
| Writing: original draft | proposal, decisions | | documentation (record, protocols, outcome paragraphs) |
| Writing: review and editing | | reviews of the paper drafts (revision 193, Version 2); finalizing the paper from Version 4 | |
| Supervision | Prof. Mohit Singhal (course) | | |
| Project administration | task board, ledger | | ledger and status maintenance |

## AI-assistance disclosure (course requirement; to be reproduced in the paper)
- **Tool:** Claude Code (Anthropic) used throughout the project, in sessions directed by Walker (ledger entries "Walker + agent"). It wrote and modified code, tests, verification scripts and documents, executed analyses, and proposed designs; Walker made and recorded the decisions (`docs/PHASES.md`, D12 onward).
- **Safeguards:** every result has an independent verify script written separately from the producing code and shown to fail on corrupted inputs; confirmatory runs follow pre-written protocols with go-string guards that only Walker's explicit instruction releases; documents were audited against the results files (9 Oct and 10 Oct audits); known agent errors and lapses are disclosed (`docs/DEVIATIONS.md`: X-02, X-04, X-05, X-14, X-15, X-29).
- **Prompts:** the working prompts exist in the session transcripts held on Walker's machine; they are not in the repository. **Open action:** decide how the course requires them to be submitted (excerpts per milestone, or full transcripts) and export them before the transcripts rotate. Owner: Walker.
- **Responsibility:** the authors are responsible for every claim; nothing in the paper rests on an unverified agent statement.
