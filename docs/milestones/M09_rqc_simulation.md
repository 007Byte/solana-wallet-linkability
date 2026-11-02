# M9: RQ-c evasion simulation

- **Status (2 Nov 2026):** DONE (E-042). Protocol accepted 2 Nov (`docs/RQC_SIMULATION_PROTOCOL.md`, D63, D64), frozen by the tag `rqc-simulation-protocol` (`b22dd88`), single logged run on Walker's go, independently verified. The replay was not completed (X-42).
- **Serves:** H3. **Due:** 15 Nov (finished 13 days early).

## Purpose and exit criteria (from the roadmap)

- **Tests H3:** replays of evasion practices on held-out data; effect size per practice under configuration C; clearly labelled a simulation.
- Met: four practices at declared strengths with dose grids, effect size and interval per practice, labelled a simulation throughout.

## Findings and what they mean

- **H3 is not supported for three of the four practices.** Transfer pairs, configuration C, drop in AUPRC from 0.826: size jitter +0.006 (supported, Holm-adjusted p 0.004, but tiny), delayed entry -0.017 (reversed: recovery rises, an artefact, E-043), address rotation -0.017 (not supported), fresh wallet +0.004 (not supported). Intervals and dose grids: E-042.
- **The model reacts to unusual profiles in general, not to a linked pair being disguised:** perturbing one wallet of every negative pair as well costs +0.11 (delay, rotation) and +0.21 (fresh wallet), against about zero in the primary design.
- **Delayed entry raising recovery is a construction artefact (E-043).** It comes entirely from the 22.6% of pairs whose shared-token count grows when the delay stops the pair's qualifying token being excluded (spec 6.1); on the 73% not touched that way there is no detectable effect, and lead-lag works against the rise. Not a finding about evasion; X-43. The rotation and fresh-wallet rows do not carry the same artefact (E-044): the shared-token set can only shrink there; the small transfer rotation rise sits in pairs with five or more addresses and is unexplained; the funder and bundle drops run mainly through fewer shared tokens, which is the intended effect.
- **Funder and bundle are descriptive only;** a fresh wallet hurts bundle pairs most, partly because their pair counts shrink.
- **How to say it:** "in this simulation, four simple practices do not lower the recovery of this frozen model in this window"; not "evasion does not work". Scope limits travel with it: one platform and period, bot-heavy subset, proxy labels, an already-exposed window (X-28), no re-fit, assumed practices and strengths.

## Results register rows

E-042.

## Work done, in order, with decisions

Protocol with eight decisions (D62, D63), mean over addresses for rotation (D64), script and independent verifier, full-size rehearsal (identity gate failed once because pair order flipped a last-bit feature; orientation kept, recorded in protocol section 3a), tag, push, single run, verifier on the real output. Replay stopped by the system for low memory (X-42). First launch attempt failed at an import with the wrong Python interpreter before any computation (nothing logged; the go string was not used up).

## Open items

See `docs/STATUS.md` and `docs/TASKS.md`. M9-specific: the replay may be repeated on a quiet machine; optionally re-run delayed entry with the qualifying token pinned (exploratory, not started).
