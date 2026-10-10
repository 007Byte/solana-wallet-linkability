# Prompt for the umbrella technical document (Word)

- **When:** 2026-10-10 08:12
- **Who:** Walker + agent
- **Task:** W2-40
- **Commits:** local commit of this entry; not pushed until Walker says so

## What changed
- New `docs/prompts/TECHNICAL_DOCUMENT_PROMPT.md`: a reusable prompt for a Claude session with repository access that builds one Word document gathering the whole project (research questions, phases, milestones, architecture, results, deviations, decisions, current state), with flow charts, timelines, graphs and tables built from the real result files. It fixes the reading order, the hard rules (no influencer names, no wallet addresses, every number from a repository file, evidence status and wording rules, exposure and deviations shown), the required structure, the required visuals, the build method (numbers file, figures, build script), the deliverables, the quality gates (number, coverage, safety, consistency, readability, honesty audits) and what not to do.
- `docs/TASKS.md` W2-40; `docs/STATUS.md` file list.

## How it was verified
- Not run: the prompt has not been executed, so the document does not exist yet. The structure was checked against `docs/STATUS.md`, `docs/ROADMAP.md`, `docs/PAPER_OUTLINE.md` and the file names it cites exist in the repository.
- `pytest` unchanged by this entry.

## Handoff
- Run the prompt in a Claude session that can read the repository (local clone or GitHub); regenerate after major tasks. If the session cannot read the local clone it must use GitHub and will report gaps.

## Do not redo
- Do not paste numbers into the prompt; it tells Claude to read the latest files so it does not go stale.

## Open questions
- The generated document is a derived view; if it conflicts with `results/` files, the results files govern and the conflict goes in its discrepancy appendix.
