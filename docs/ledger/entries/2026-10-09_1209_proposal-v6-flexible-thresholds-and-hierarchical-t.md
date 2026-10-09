# Proposal v6: flexible thresholds and hierarchical test reduction

- **When:** 2026-10-09 12:09
- **Who:** Walker + agent
- **Task:** V6
- **Commits:** (none yet)

## What changed
Walker asked that the proposal not hard-wire numeric thresholds that could end the project on a technicality; criteria should be rough metrics and flexible. Agreed with one condition: thresholds may stay loose in the proposal,
but they are chosen on the development window and recorded before the validation and locked-test runs (this is also our own pre-registration rule). Applied as tracked changes on top of Walker's v5 (decision D21).

- `Project_Proposal_v6_tracked.docx` (OneDrive): v5 plus tracked edits by Claude: the earlier fact fixes (anchor definition, the 156 median, 12% versus 23.7%, template similarity measure, references [3] and [5], ethics wording, proposed prompts, snapshot-dating sentence, hourly collector on an always-on machine) and the new flexible-threshold wording
  (Table 1 criteria as forms with strong, partial or none, thresholds set on the development window, D1 written as a hierarchical approach, draft box updated).
- `Project_Proposal_clean_v6.docx` and `.pdf`: the same with all changes accepted (9 pages including references and appendices).
- Repo: D21 added to `PHASES.md`; `PREREGISTRATION.md` items 7 and 8 and `EVAL_SPEC.md` 8.3a updated to the decided form; next decision number is D22.

## How it was verified
- The tracked file validates against v5 and opens in Word (43 tracked revisions); the accepted copy was read through Sections 3 and 6.3. NOT verified: that anything remaining is final; four items are still open (D3 snapshot dating, "authors read the cited papers", the two proposed prompts, reference [3] against the ACM page).

## State left behind
- Still open in the proposal: D3, three confirmations, reference [3]. The repo still protects the RQ-a floor and uses "H1" for it, while v5 and v6 make RQ-b primary and call it H1; not yet aligned (PREREGISTRATION open item 9). The collector checks are stretch in v5 and v6 but in scope in D20; also unresolved.

## Handoff: next steps for whoever picks this up
- Walker: review v6, decide D3, answer the two realignment questions; then bring PLAN_v3, PHASES, TASKS, PREREGISTRATION and the team brief into line with the final proposal.

## Do not redo
- Do not put numeric support thresholds back into the proposal; they belong in the pre-registration, set on the development window.

## Open questions
- Which result is protected, and are the live-architecture material and feasibility checks kept as appendices?
