# MX: Optional and stretch work (labelled exploratory; cut first)

- **Status (20 Oct 2026):** Partly done: the exploratory follow-up tests E-037 to E-041 are finished and integrated (D61); WalletLM and the collector checks remain on hold. **Serves:** H4 / H1. **Due:** only if on time.

> Same rules as the other milestone files (`docs/milestones/README.md`). Created 20 Oct 2026 (D60) from the roadmap text, which is kept verbatim in `docs/archive/ROADMAP_2026-10-20.md`.

## Purpose and exit criteria (from the roadmap)

- Exploratory look at why the H1 deficit exists (the anchor's own trade size, token type): a labelled follow-up, never changes the confirmatory result. WalletLM (H4) and the collector checks S1, S2, S3, E1 only if weeks 1 to 6 are on time. The cut order is stretch first, then RQ-c; the H1 outcome and the record are never cut.

## Findings and what they mean

**Exploratory follow-ups of the H1 and RQ-a results (E-037 to E-041; class E, development window only; none changes a confirmatory result):**
- **E-037 (F-01):** counting recurrers as signal-linked groups leaves the H1 deficit unchanged (group -0.180, address -0.181, difference +0.000).
- **E-038 (F-02):** repeat followers after the anchor are at the placebo level (+0.032, interval contains 0): the shortfall is specific to wallets entering before the KOL wallet.
- **E-039 (F-03):** the crowd before seed anchors is slightly less transient than before placebos (first-time share 9.3% against 10.8%): dilution does not explain the deficit.
- **E-041 (F-05):** the H1 statistic sees about 20 planted recurring wallets (13% of the median recurrer count) and is blind to rotating ones; moving 10% of the already-early slots to fresh addresses lowers it by -0.151, near the measured -0.181. A deficit of that size is compatible with modest address rotation; this is what the statistic can do, not evidence that rotation happens.
- **E-040 (F-04):** matching the unlinked negatives to the positives on trade-size gap removes the size baseline and B2's gain over the label-free baselines survives (funder +0.331, transfer +0.332, bundle +0.274 against +0.165, +0.204, +0.207); transfer loses the most AUC (0.959 to 0.917).
**What they mean together:** the H1 deficit is not explained by address-level counting, general scarcity of repeat wallets or a transient crowd, and its cause remains open; the H1 null excludes large recurring groups and is silent about small or rotating ones. For RQ-a, the gain is not produced by similar trade size. Full records: `docs/followups/FOLLOWUP_REGISTER.md`.

**LLM stretch (H4), status 2 Nov 2026:** Ninad has access to Northeastern Explorer through the CS6983 classroom allocation (`courses-gpu` partition: P100 and V100-SXM2 cards) and rebuilt a working GPU environment on 25 Oct, documented in `docs/ENVIRONMENT_GPU.md` with the exact pins in `envs/walletlm_requirements.txt`. The cards (compute capability 6.0 and 7.0) rule out 4-bit quantisation and bfloat16, so the stretch uses LoRA in fp16 on a 7B model (Qwen2.5-7B fits at about 15 GB of 32 GB): deviation X-40. No H4 result exists. The comparison against the gradient-boosting model is unchanged (ambiguous pairs, configuration C, paired bootstrap). The separate Explorer email drafted on 20 Oct to the Research Computing help desk may be unnecessary now; whether it was sent is not recorded.

## Open items

See `docs/STATUS.md` (open decisions) and `docs/TASKS.md`. **H4 is a go (D66); its protocol is drafted, not accepted (`docs/H4_LLM_PROTOCOL.md`, D67, W2-48):** the pre-registered text (`docs/PREREGISTRATION.md`, H4: ambiguous pairs with no tier-1 evidence, agreement on the locked test) does not fit the label design that RQ-a ended up with, and the locked test has already been opened once. The protocol, tag and register entry come before the first scored run; `src/wallet_linking/llm/` is still empty.
