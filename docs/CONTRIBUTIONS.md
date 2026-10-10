# Contributions and AI-assistance disclosure

Maintained as work happens; the paper's contributions statement (CRediT roles) and the course's AI-use disclosure are written from this file. Roles are those of the CRediT taxonomy. The entries below are what the repository record supports (ledger entries name who did the work: "Walker + agent" means Walker directed and decided, the AI agent implemented under that direction, results were verified by independent scripts). Walker and Ninad should correct and complete their own rows.

## Contributors
| Role (CRediT) | Walker Yturbides | Ninad Rao | AI agent (Claude Code) |
|---|---|---|---|
| Conceptualization | research questions, hypotheses, framing, all decisions D12 to D49 | | proposals of designs and baselines on request (decisions stayed with Walker) |
| Methodology | design choices and approvals (placebo design, Amendment A, protocols) | review of bins and matching (reported approved; to be documented) | drafts of definitions, statistics and protocols; error detection (X-04 to X-06) |
| Software | direction and review | data layer, parser and baselines (assigned, W2-02, W2-03; not yet delivered) | most of `src/` and `scripts/` written on request, with tests |
| Validation | review of results, decisions on reruns | second reader (pending) | independent verify scripts for every result |
| Formal analysis | interpretation, wording decisions | | execution of analyses, tables |
| Investigation | data acquisition (MELT, leaderboard snapshots) | | |
| Data curation | seed lists, registry, private handling | | derived tables, deny-list, templates |
| Writing: original draft | proposal, decisions | | documentation (record, protocols, outcome paragraphs) |
| Writing: review and editing | | | |
| Supervision | Prof. Mohit Singhal (course) | | |
| Project administration | task board, ledger | | ledger and status maintenance |

## AI-assistance disclosure (course requirement; to be reproduced in the paper)
- **Tool:** Claude Code (Anthropic) used throughout the project, in sessions directed by Walker (ledger entries "Walker + agent"). It wrote and modified code, tests, verification scripts and documents, executed analyses, and proposed designs; Walker made and recorded the decisions (`docs/PHASES.md`, D12 onward).
- **Safeguards:** every result has an independent verify script written separately from the producing code and shown to fail on corrupted inputs; confirmatory runs follow pre-written protocols with go-string guards that only Walker's explicit instruction releases; documents were audited against the results files (9 Oct and 10 Oct audits); known agent errors and lapses are disclosed (`docs/DEVIATIONS.md`: X-02, X-04, X-05, X-14, X-15, X-29).
- **Prompts:** the working prompts exist in the session transcripts held on Walker's machine; they are not in the repository. **Open action:** decide how the course requires them to be submitted (excerpts per milestone, or full transcripts) and export them before the transcripts rotate. Owner: Walker.
- **Responsibility:** the authors are responsible for every claim; nothing in the paper rests on an unverified agent statement.
