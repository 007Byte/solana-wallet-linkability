> **ARCHIVED SNAPSHOT of 20 Oct 2026 (D60). Not maintained.** This is a verbatim copy of `docs/ROADMAP.md` as it stood before the documentation tree was simplified; nothing in it was removed. Current status: `docs/STATUS.md`; milestone detail: `docs/milestones/`. Numbers here are correct as of the snapshot date only.

# Roadmap and milestones

Each milestone says **what it proves or tests**, which hypothesis it serves, what must be true before it starts, what must exist when it ends (so that it is verifiable and documented), who owns it, when, what could go wrong, and its status. A milestone is finished only when its exit criteria are met AND its close-out checklist is done (`docs/milestones/README.md`: the milestone file, this overview, the headline row of `docs/STATUS.md`, the claim rows of `docs/PAPER_OUTLINE.md`; `docs/RECORD_KEEPING_STANDARD.md`). Dates follow the 8-week plan (`docs/PLAN_v3.md` section 8): presentation Tue 1 Dec, final report Tue 15 Dec, code freeze Fri 20 Nov. Task-level detail: `docs/TASKS.md`; gates: `docs/PHASES.md`; hypotheses: `docs/RESEARCH_PLAN.md` section 3.

**Derived document (D60):** this file is only the overview and the critical path; it is updated when a milestone closes, from that milestone's file. Purpose, exit criteria, results and findings of each milestone are in `docs/milestones/`. The previous version with all milestone details is kept verbatim in `docs/archive/ROADMAP_2026-10-20.md`.

## Overview
| M | Milestone | Serves | Due | Status | File in `docs/milestones/` |
|---|---|---|---|---|---|
| M0 | Foundations: data layer, windows, point-in-time builders, lookahead audit | all | 11 Oct | **Done** | M00_foundations.md |
| M1 | H1 design pre-registered and frozen | H1 | 9 Oct | **Done** (tags) | M01_h1_design_frozen.md |
| M2 | H1 stage 1, confirmatory, validation window | H1 | 9 Oct | **Done** (tier none, deficit) | M02_M03_h1_confirmatory.md |
| M3 | H1 stage 1, locked test, once | H1 | 9 Oct | **Done** (tier none, deficit, underpowered) | M02_M03_h1_confirmatory.md |
| M4 | RQ-a baselines: naive, B0, activity-only, size-only, combined | H2 | 9 Oct | **Done** (dev, exploratory) | M04_baselines.md |
| M5 | Scientific-record infrastructure and reproducibility capture | all | 12 Oct | **In progress** (D43; tree simplified D60) | M05_record_infrastructure.md |
| M6 | Reviews and approvals: Ninad's second reading, ethics determination, terms of use | all | 16 Oct | Open | M06_reviews_and_approvals.md |
| M7 | RQ-a models: B1, B2, held-out-signal protocol, dev and validation reads, robustness | H2 | 1 Nov | **Done** 10 Oct (exploratory) | M07_rqa_models.md |
| M8 | RQ-a confirmatory evaluation: protocol, locked test once, secondary analyses (gate G-H1, RQ-a part) | H2 | 8 Nov | **Results obtained and verified 20 Oct (H2 supported for transfer only); NOT closed:** backup of unversioned artefacts, replay check and report wording are open (W2-45, W2-42, W2-41) | M08_rqa_confirmatory.md |
| M9 | RQ-c evasion simulation | H3 | 15 Nov | Done 2 Nov (E-042; replay not completed, X-42) | M09_rqc_simulation.md |
| M10 | Freeze: clean-checkout regeneration, provenance, artifact (gate G-FREEZE) | all | 20 Nov | Not started | M10_freeze.md |
| M11 | Paper draft, presentation, final report | all | 1 Dec / 15 Dec | Not started | M11_paper.md |
| MX | Optional and stretch (labelled exploratory): cause of the H1 deficit; WalletLM; collector checks | H4 / H1 | only if on time | Partly done: follow-ups E-037 to E-041 (dev, exploratory); WalletLM and collector checks on hold | MX_optional_and_stretch.md |

## Critical path and dependencies
M5 -> M6 (second reader reads the record) -> M7 (needs the pair-feature spec) -> M8 (needs the protocol) -> M10 -> M11. M9 is parallel to M7/M8. The hours log is needed for the tempo check (cut decisions); without it we cannot honestly judge whether M7 to M9 fit.

## What would change the plan
- B2 does not beat AS0 on dev: the RQ-a paper contribution becomes the strong baseline and the held-out analysis; M8 still runs.
- Ethics or ToS finding: pause data collection beyond MELT; use the existing archived snapshots only with a stated limitation.
- Schedule slips: cut RQ-c scope before M7/M8; never cut the record or the H1 reporting.
