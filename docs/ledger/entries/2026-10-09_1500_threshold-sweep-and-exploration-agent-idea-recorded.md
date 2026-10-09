# Swap tier decided; threshold sweep and fenced exploration agent proposed

- **When:** 2026-10-09 15:00
- **Who:** Walker + agent
- **Task:** DOCS
- **Commits:** (none yet; not pushed)

## What changed
Recorded a discussion that was previously only in the chat (no results, no code).

- **Decided by Walker (D24):** the swap tier is a labelled case (W2-12); G0 is treated as informally agreed (Walker says he and Ninad are aligned); the initials tables stay blank.
- **Walker's idea:** run an AI agent (for example Hermes) on the Mac mini next to Claude Code, 24/7, collecting many metrics, because fixed thresholds can hide a real effect (a steady 4 events against a cutoff of 5). Examples he wants answerable: does a group follow KOL-a but not KOL-e, and do several groups consistently appear together.
- **Agent advice (D25, proposed, not decided):** keep the goal, change the method. (a) A threshold sweep with the whole curve reported (W2-19). (b) An exploration log whose count is the correction family (W2-20). (c) A fenced exploration agent as a stretch item, only after (a) and (b) exist (W2-21): development window only, read-only, no network, keys or names, outputs labelled hypothesis-generating, promising ideas pre-registered and confirmed on validation. Reason: untracked testing across days is a forking-paths risk for H1. (d) The KOL-a versus KOL-e idea is a defined specificity test, stage 2b of H1 (W2-22).
- **Suggested answers to the open spec items, not agreed:** template filter on every confirmatory run plus an unfiltered sensitivity row; add a size-only baseline; set the H1 margin and minimum events from the development sweep (rule in `PREREGISTRATION.md` item 6).

## How it was verified
- Edits made in `docs/PHASES.md`, `docs/PREREGISTRATION.md`, `docs/TASKS.md`. Nothing was run; no numbers were produced.
- NOT verified: that Ninad agrees with D24 or the G0 reading.

## State left behind
- Open: minimum activity (MIN_ACTIVITY 5 or a stricter floor), which Walker said he will raise; whether to approve W2-19 to W2-22.
- Not done: writing the labelled-case wording into `docs/EVAL_SPEC.md`.

## Handoff: next steps for whoever picks this up
- Ask Walker whether W2-19 and W2-20 are approved, then build the sweep on the development window only (never validation or the locked test).
- Then W2-22. W2-21 only after the sweep and log exist.

## Do not redo
- Do not run an unlogged free-running exploration agent. Do not let any agent touch validation or the locked test.
