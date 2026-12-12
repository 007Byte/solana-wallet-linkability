# Do Separate Wallets Mean Separate Identities? Evidence from Solana

Walker Yturbides and Ninad Rao, Northeastern University.
Course project for CS 6983 (Data-Driven Security and Privacy), Fall 2026.

On a public blockchain, people often assume that two wallets mean two separate actors. This project
**measures** how far that holds on Solana. It asks whether public trading behavior alone can tell which
wallets are under common control, and whether a widely repeated claim about "insider" wallets
trading ahead of influencers survives a fair test.

> **This is a measurement, not a lookup tool.** We link wallets only to other wallets, never to people
> or real-world identities. Results are statistical relationships between groups of wallets, never a
> verdict about anyone. The current files hold no influencer wallet addresses and no wallet-level
> linking output; one earlier commit in the history does (see *Repository history* below).

## Questions and findings

| Question | Finding | Class |
|---|---|---|
| **H1 (RQ-b, primary).** Do the same wallets keep buying tokens just before documented influencer (KOL) wallets, more often than for ordinary wallets of the same size? | **No; the opposite.** At equal size, influencer wallets have *fewer* recurring early buyers: about 18% fewer on validation (log-ratio -0.193, 95% interval -0.265 to -0.125) and 21% fewer on the locked test (-0.230, -0.421 to -0.056). An excess above 25% is ruled out on validation. The test detects a planted group of about twenty recurring wallets; it cannot see groups that rotate to fresh addresses. | confirmatory, pre-registered |
| **H2 (RQ-a).** Does behavior alone separate linked wallet pairs from look-alike strangers better than simple activity-and-size similarity? | **Yes for transfer-linked pairs only** (AUPRC gain +0.604, Holm-adjusted p = 0.021). Not supported for funder-linked (+0.278, adjusted p = 0.322) or bundle-linked pairs (+0.168, adjusted p = 0.275). | confirmatory, single locked-test run |
| **H3 (RQ-c).** Do simple evasion practices lower recovery of linked pairs? | **Mostly no.** Three of four practices have no supported effect; size jitter has a supported but tiny one, and delayed entry raises recovery through a construction artifact of the simulation. | exploratory simulation |
| **H4.** Does a fine-tuned language model beat the gradient-boosting model? | **No; a tie.** Fine-tuned Qwen2.5-7B: AUPRC 0.8040 against 0.8260 for the boosting model (difference -0.0113, interval -0.0480 to +0.0472). | exploratory, single logged run |

Every number above has an entry in [`docs/EXPERIMENT_REGISTER.md`](docs/EXPERIMENT_REGISTER.md)
(H1: E-021, E-023; H2: E-034; H3: E-042, E-043; H4: E-047) with its interval, meaning, limits and
the script that verifies it.

**Scope, which travels with every result.** One platform (Pump.fun memecoins that migrated), one
period (December 2024 to March 2025, ending in a market collapse), and a small, bot-heavy slice of
wallets: about 12% of wallets have a public bundle, swap or transfer link. Positive labels are public on-chain signals (a
shared non-exchange funder, a shared token transfer, a shared Jito bundle), which are a proxy for
common control, never proof. Influencer wallets come from a public leaderboard captured after the
fact, so they are survivors.

## How the evaluation was kept honest

- **Pre-registration and tags.** Hypotheses, statistics and decision rules were committed and tagged
  before each confirmatory run. Every later change is a dated entry in the deviation log
  ([`docs/DEVIATIONS.md`](docs/DEVIATIONS.md), 58 entries), marked with whether results had been seen.
- **One guarded run.** Confirmatory scripts refuse to start without an explicit go string, and refuse
  a second run once a result exists.
- **Hard negatives.** Unlinked pairs are wallets that bought the same token within the same 30 seconds,
  not random pairs, which would make any model look good.
- **Independent verifiers.** Every confirmatory result, and most exploratory ones, has a
  `scripts/verify_*.py` that recomputes its numbers without the producing code; the confirmatory
  verifiers were shown to fail on deliberately corrupted input. 27 of 31 verifiers were rerun on a
  second machine from a clean checkout, and every number they check matched (E-048).

## Data

We use the public **MELT** dataset of Pump.fun trades (S. Hu, S. F. Tekin, Y. Xu and L. Liu, 2026,
*MELT: A Behavioral Trace Dataset for High-Risk Memecoin Launch Detection*, arXiv:2602.13480;
<https://github.com/git-disl/MELT>), licensed **CC BY-NC**. It covers 218.5 million trades, 45,609
tokens and 7.0 million wallets. **No MELT data is included in this repository**; download it from the
MELT repository and convert it with the scripts here.

The influencer seed list (wallet addresses from archived copies of a public leaderboard) is **not part
of the current files**. Analyses that need it (H1) cannot be rerun from this
repository alone; their outputs refer to influencers only as `KOL_001`, `KOL_002`, and so on.

## Reproducing

Requires Python 3.11 or later.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.lock.txt   # exact versions of the runs; requirements.txt gives ranges
pip install -e .
cp .env.example .env               # then set MELT_RAW_DIR to your MELT download
pytest
```

Then follow [`docs/GETTING_STARTED.md`](docs/GETTING_STARTED.md): convert MELT to Parquet, build the
derived tables, and run any `scripts/verify_*.py` named in a register entry to recompute its result.
The data checks there list the counts you should get.

## Repository layout

| Path | Contents |
|---|---|
| `src/wallet_linking/` | The library: Parquet ingest, per-wallet profit-and-loss, linking signals, evaluation windows, pair features, baselines and models, the language-model pipeline |
| `scripts/` | One script per analysis, and a `verify_*.py` for each result |
| `results/`, `followup_results/` | Result files (counts, rates and intervals only); indexed in `results/README.md` |
| `tests/` | Unit tests, guards on the locked data, and documentation consistency checks |
| `docs/` | Experiment register, deviation log, decision log, protocols, specifications, milestone records and the working ledger; `docs/README.md` maps them |
| `docs/paper_draft/` | Working drafts of the paper (not final; the submitted version will be added after 15 December 2026) |

## Repository history

The repository was private during the project and was made public on 11 December 2026 with its full
history (decision D69, deviation X-59). Commit `258d24f` (2 November 2026) shared the influencer seed
list and the locked-test pair tables between the two authors while the repository was private (D65,
X-41); they were removed from the current files on 17 November (D68) but remain in that commit.

The working records (ledger, milestone files, `CLAUDE.md` and `AGENTS.md`, the instructions used with
AI coding assistants) are kept as they were written during the project; paths and references to
unreleased files reflect that.

## Use of AI tools

Claude Code (Anthropic) was used for code, analysis and drafting. The authors made every decision,
and every reported number comes from a script and its independent verifier.

## License

Code: [MIT](LICENSE). Documentation and result files: [CC BY 4.0](LICENSE-DOCS.md). The MELT data
is not included and remains under its own CC BY-NC license.

## Citation

> W. Yturbides and N. Rao. 2026. *Do Separate Wallets Mean Separate Identities? Evidence from Solana.*
> CS 6983 course project, Northeastern University.
