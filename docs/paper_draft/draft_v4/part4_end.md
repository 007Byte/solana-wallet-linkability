## 8 Discussion

Public behavior recovers one kind of wallet link well, transfer-linked pairs, and the recovery is largely a measure of how alike two wallets act. It did not recover the early-buyer pattern that the KOL hypothesis predicts, and for transfer-linked pairs four simple evasion practices produced no supported drop in simulation beyond a tiny size-jitter effect.

**What behavior reveals.** For transfer-linked pairs, a model fixed beforehand separated linked pairs from look-alike co-traders better than the best label-free baseline in the one window whose scores had not been read (E-034). On development, activity and trade-size similarity alone already reach AUC 0.81 for transfer, which is why the label-free baseline is the right bar (E-026); on the locked test that baseline falls to AUC 0.69, so it does not account for most of the transfer separation there. The ablation spreads the signal over redundant groups of behavior (E-029), and the failure analysis says what a high score means: two wallets that behave like one script (E-032). We therefore read the score as same-script similarity and not as evidence of common control. For funder and bundle the gain is positive in every evaluation but not supported on the locked test and fragile in the secondary analyses; we report them as not supported, never as near misses.

**What behavior does not reveal.** The most widely repeated claim in this setting, that the same wallets buy before a known influencer, found no support. At equal size, KOL anchors have fewer recurring early wallets than matched placebos in all three windows, and the recurring wallets look like a general early-buyer pool. Entry timing, the functional form, counting groups instead of addresses and a transient early crowd each fail to explain the gap. One reading we cannot exclude is modest address rotation, because a count of addresses cannot see a recurring group that rotates (E-041); this is a limit on what the statistic can see, not evidence that rotation occurs. Because the seeds were chosen in hindsight, the result says nothing about how those wallets behaved at the time.

**What this means for privacy threat models.** Our results do not say that Solana wallets are easy or hard to link. They say that in a bot-heavy slice of one platform, wallets joined by a transfer behave alike enough for a simple model to find them, that the signal is carried by several redundant groups of behavior, and that insider-ring claims built on recurring early buyers around influencers need a calibrated placebo before they carry weight. Commercial tools that publish no accuracy for such clusters would need the same kind of evaluation. On evasion, a drop in recovery under a practice measures how much the frozen model leans on the behavior it changes. The much larger drops when negatives are perturbed too suggest that the model reacts to unusual profiles in general, which an adaptive evader could exploit in either direction.

**Methodological lessons.** The link-recovery evaluation was easy to inflate. Dropped negatives in the development folds, edge features that separate unlinked negatives by construction, swap labels that share one transaction, and a qualifying-token rule that a timing perturbation can undo all raised scores without any behavioral signal (X-25 to X-27, X-43). We found each through written specifications, independent verification scripts and a restricted evaluation. Future linking studies should treat them as default hazards and should report the label-free baseline beside every model.

**Future work.** Replication on other platforms and periods, leaderboard snapshots dated before each window to reduce hindsight selection, labels closer to common control, and an adaptive evader paired with a retrained model would address the main limits. A fine-tuned language model tied B2 on the validation transfer pairs (Section 6.9); with one training run per cell, the gap cannot be told apart from retraining noise, so repeated training runs are needed before any H4 claim either way.

## 9 Limitations

Every result is a measurement of one slice of one platform, with proxy labels and windows with a known exposure history.

- **Proxy labels.** Positives are pairs linked by a public signal, not proven same-owner pairs, and negatives are co-active by construction. We report recovery of signal-linked pairs, never accuracy about owners.
- **Bot-heavy subset, one platform and period.** The linkable population is about 12% of wallets and bot-heavy, template-bot filtering has unknown recall, and the data cover migrated Pump.fun tokens from December 2024 to March 2025, ending in a regime shift.
- **Hindsight-selected KOLs.** The seed lists post-date the development and validation windows, so H1 compares survivors with placebos matched on activity, events and entry rank only (X-18). On the development window the deficit appears for the seeds of every list, including the board dated inside the data period (Section 5.6).
- **Window exposure and power.** The H1 validation run is pre-registered but not blind (X-01), H2 validation numbers were tuned on (X-28), and development was explored extensively (X-20). The locked test has 49 seed anchors and an MDE of 1.325, so the H1 headline rests on agreement across three windows with this history, not on one clean window (X-03).
- **Optimistic or approximate intervals.** The development H2 read is optimistic by grid selection; exploratory reads use a component bootstrap instead of the specified token-cluster bootstrap (X-16, X-31); and the equivalence margin of log 1.25 is conventional (X-13).
- **Model fitting.** Verification scripts check features and scores, not the fitting itself, which rests on determinism and replay. B2's early stopping differs from the frozen specification and its effect was not measured (X-54). Its expected direction differs between results: it should understate B2, which would make the H2 gain conservative but favor the language model in H4.
- **Simulation, not observed evasion.** H3 perturbs data under assumed practices, with a frozen model and an already-exposed window, and its replay was not completed (X-42).
- **Planned and not done.** A stratum for snipers and creation-block buyers (X-46), leaderboard snapshots dated before each window (X-47), a commercial comparator (X-48), one-command regeneration (X-49) and a linked-candidate secondary set (X-53) were planned and not done, and the H2 headline metric changed from per-tier precision and recall to the AUPRC difference (X-50). The cost of linking (X-45) and results by leaderboard list (X-47) were added late and only on the development window (Sections 6.8 and 5.6).
- **Regeneration on a second machine is partial.** A clean checkout on the second author's machine ran 27 of 31 verifiers, and every number they check matches (E-048). One of them, the verifier of the by-list H1 analysis, had never completed off the first author's machine: on the second machine it stopped on a column name that differed between the two installations, and once fixed it confirmed every number of that analysis (X-58). The four that could not run are the three H3 verifiers and the cost verifier, whose saved intermediates exist only on the first author's machine; together with the incomplete replay of the H3 run (X-42), the H3 results and the cost measurement (E-042 to E-045) have not been checked independently on a second machine. [CHECK (Ninad): run the four blocked verifiers with the intermediates in the OneDrive folder 2026-12-01_for_Ninad_M10_intermediates, then update or drop this bullet and the E-048 register entry.] The clean install from the declared version ranges resolved newer library versions than those of the runs, and the 27 verifiers passed across that difference.
- **Second-author reading.** The second author re-ran the H2 confirmatory and test-preparation verifiers on a clean checkout with no mismatch in any result and read the model, feature, fold and matching code; after answers to three questions about the P09 scaling pool, the early-stopping split and the qualifying-token exclusion, he signed off (X-21). A line-ending defect in the checksum chain was fixed (X-55).

## 10 Ethics, Dual Use and Availability

**No identification of persons.** The study measures wallet-to-wallet relationships at stated evidence tiers. It never links a wallet to a real-world identity and never searches for who owns a wallet or for a person's associates. Results are statistical relationships, never a verdict about a person.

**KOL handling.** Influencers appear only as pseudonymous identifiers (KOL_nnn); no names or handles appear in the paper, the repository, the results or the prompts. The 175 seed wallets come from public leaderboards, and the registry holds only wallet and identifier. Offensive vanity addresses are never printed.

**Dual use.** Activity-and-size similarity already separates linked bot clusters from co-traders, so an attacker could use such baselines to cluster wallets, and a defender could use the H3 practices to test exposure. Our simulation is not evidence that evasion works or fails in practice. We release no lookup tool and no real-time output.

**Release plan and seed handling.** We plan to release code and aggregate results (counts, pseudonymous identifiers, intervals) with seeds and versions, and not to release wallet-level tables, seed addresses or the KOL registry. On 2 November 2026 the first author overrode the no-seeds-in-git rule so that the second author could start: the seed files and the locked-test artifacts are tracked in a hand-off folder of the private repository, which has two collaborators (X-41). The folder was removed from the current version on 17 November 2026, but its files remain in the git history, so the repository stays private, and any public release has to be a new repository made from a snapshot without history.

**Data license and terms of use.** MELT is public and is used under CC BY-NC [7]; derived-data licensing is still to be checked against that license. The seed lists come from one public leaderboard page and three Internet Archive snapshots of it [8], each saved by hand in a browser; wallet addresses were extracted offline with no automated access, and names were discarded. The Internet Archive grants access for research use. The leaderboard's terms ask users to track only wallets they own or have permission to track, a condition our analysis of the seed wallets does not meet; we keep only pseudonymous identifiers and publish no wallet-level data. We used no data from other leaderboard services.

**Ethics determination.** The study uses only public data, involves no interaction with people and collects no private information; the authors consider it not human-subjects research, and the course instructor approved the project, including its ethics review, at the proposal stage.

**AI-assistance disclosure.** Claude Code (Anthropic) was used throughout. It wrote and modified code, tests, verification scripts and documents, executed analyses and proposed designs, while the first author made and recorded the decisions. Safeguards were independent verification scripts shown to fail on corrupted inputs, confirmatory runs under pre-written protocols with go-string guards, audits of documents against results, and disclosed agent errors and lapses (X-02, X-04, X-05, X-14, X-15, X-29). The authors are responsible for every claim.

## 11 Conclusion

Separate wallets do not always mean separate identities, but what recovers them is narrower than commonly assumed. In a bot-heavy slice of Solana memecoin trading, a behavior-only model separates transfer-linked pairs from look-alike co-traders better than activity-and-size similarity alone, confirmed once on a window whose scores had not been read; the same test does not support funder or bundle links. The assumed early-buyer signal around influencers was not found: anchors have fewer recurring early wallets than size-matched placebos in two confirmatory windows. In simulation, simple evasion practices produced no supported drop in the recovery of transfer-linked pairs beyond a tiny size-jitter effect, with two practices inconclusive. These are measurements of one platform and period, with proxy labels, hindsight-selected seeds and windows with a known exposure history. The main contribution beyond the numbers is the evaluation itself: held-out signals, hard negatives, label-free baselines, single guarded runs, and a record of every artifact we found in our own design.

**Author contributions.** Walker Yturbides: conceptualization, methodology, investigation, data curation, formal analysis, writing (original draft, review and editing), project administration. Ninad Rao: software (the language-model training, scoring and verification scripts; the cross-platform checksum fix, X-55; the repair of the by-list H1 verifier, X-58), validation (independent reproduction of the data layer on a second machine; second reading of the H2 code and re-running of its locked-test verifiers; the clean-checkout regeneration), resources (the GPU environment), investigation (the language-model throughput measurement, rehearsal and logged run), writing (review and editing). [CHECK (Ninad): Walker to confirm his own roles, and whether the course instructor goes in an acknowledgment or as supervision. Data-layer and linking-signal software is not credited to you because git shows that code authored by the first author; your reproduction of it is under validation.]

## References

[1] F. Beres, I. A. Seres, A. A. Benczur, and M. Quintyne-Collins. 2020. Blockchain is Watching You: Profiling and Deanonymizing Ethereum Users. arXiv:2005.14051.
[2] M. Chegenizadeh, S. Rafati Niya, and C. J. Tessone. 2025. Heuristic-Based Address Clustering in Cardano Blockchain. arXiv:2503.09327.
[3] D. Deuber, J. Gruber, M. Humml, V. Ronge, and N. Scheler. 2023. Argumentation Schemes for Blockchain Deanonymization. arXiv:2305.16883.
[4] W. Ding, Y. Luo, and J. Xu. 2025. Decompose Market Manipulation Strategies: Evidence from On-chain Meme Coin Market. Working paper. https://sbfc.sydney.edu.au/2025/papers/SBFC2025_4G3_P154.pdf
[5] M. Harrigan and C. Fretter. 2016. The Unreasonable Effectiveness of Address Clustering. In IEEE International Conference on Advanced and Trusted Computing (ATC). arXiv:1605.06369.
[6] S. Hu, T. Huang, F. Ilhan, S. F. Tekin, G. Eisenhauer, M. L. Loper, and L. Liu. 2026. Matching Accounts on Blockchain via Pseudo Fine-tuning of Language Models. ACM Transactions on Intelligent Systems and Technology 17, 1. https://doi.org/10.1145/3773906
[7] S. Hu, S. F. Tekin, Y. Xu, and L. Liu. 2026. MELT: A Behavioral Trace Dataset for High-Risk Memecoin Launch Detection. arXiv:2602.13480.
[8] Internet Archive. Wayback Machine. https://web.archive.org/ (archived copies of a public KOL leaderboard page, 20 February, 8 March and 19 March 2025).
[9] A. U. Kamat. 2026. Coordinated Sniper Cohorts on Pump.fun: Detection of 1,012 Persistent Wallet Rings and a Contamination-Adjusted Estimate of Coordination-Specific First-Hour Buyer-Flow Lift. arXiv:2607.02795 (v4; numerical results withdrawn by the author).
[10] S. Kaufman, S. Rosset, C. Perlich, and O. Stitelman. 2012. Leakage in Data Mining: Formulation, Detection, and Avoidance. ACM Transactions on Knowledge Discovery from Data 6, 4. https://doi.org/10.1145/2382577.2382579
[11] J. Li, H. Shomer, H. Mao, S. Zeng, Y. Ma, N. Shah, J. Tang, and D. Yin. 2023. Evaluating Graph Neural Networks for Link Prediction: Current Pitfalls and New Benchmarking. arXiv:2306.10453.
[12] Z. Liu and H. Zhu. 2022. Fighting Sybils in Airdrops. arXiv:2209.04603.
[13] Y. Luo, Y. Feng, J. Xu, and Y. Liu. 2026. Resisting Manipulative Bots in Meme Coin Copy Trading: A Multi-Agent Approach with Chain-of-Thought Reasoning. In Proceedings of the ACM Web Conference (WWW '26). arXiv:2601.08641.
[14] S. Meiklejohn, M. Pomarole, G. Jordan, K. Levchenko, D. McCoy, G. M. Voelker, and S. Savage. 2013. A Fistful of Bitcoins: Characterizing Payments Among Men with No Names. In Proceedings of the Internet Measurement Conference (IMC '13). 127-140. https://doi.org/10.1145/2504730.2504747
[15] B. A. Nosek, C. R. Ebersole, A. C. DeHaven, and D. T. Mellor. 2018. The Preregistration Revolution. Proceedings of the National Academy of Sciences 115, 11, 2600-2606. https://doi.org/10.1073/pnas.1708274114
[16] F. Reid and M. Harrigan. 2011. An Analysis of Anonymity in the Bitcoin System. arXiv:1107.4524.
[17] N. Szwajcok, T. Tsuchiya, E. Liu, K. Soska, M. Payer, and N. Christin. 2026. Meme Coin Factories: Uncovering Large-Scale Manipulations on pump.fun. arXiv:2609.10246.
[18] F. Victor. 2020. Address Clustering Heuristics for Ethereum. In Financial Cryptography and Data Security (FC 2020). LNCS, 617-633. https://doi.org/10.1007/978-3-030-51280-4_33
[19] J. Xu and B. Livshits. 2019. The Anatomy of a Cryptocurrency Pump-and-Dump Scheme. In 28th USENIX Security Symposium.
[20] C. Zhou, H. Chen, H. Wu, J. Zhang, and W. Cai. 2024. ARTEMIS: Detecting Airdrop Hunters in NFT Markets with a Graph Learning System. In Proceedings of the ACM Web Conference (WWW '24). https://doi.org/10.1145/3589334.3645597

@appendix

## A Pre-registration and Verification Record

**Tags.** Table 9 lists what each tag froze and the run it governs.

Table: Tagged freezes and the confirmatory runs they govern.
| Tag (commit) | What it froze | Run |
| pre-minactivity (10aaa78), prereg-frozen (c2d3fdb), 9 Oct | repository state before the placebo-only parameter rule; then the H1 design with that rule, the declared grid and Amendment A, set after the development contrast had been seen (X-09, X-10) | none |
| validation-protocol (fe918bf) | the single validation run, classes and tiers | E-021, 9 Oct |
| locked-test-protocol (0e23556) | the single locked-test run; no equivalence claim if the MDE exceeds the margin | E-023, 9 Oct |
| rqa-locked-test-protocol (651e990) | the H2 statistic, nine-cell Holm family, larger-of-two p, frozen model choices | E-034, 20 Oct |
| rqc-simulation-protocol (b22dd88) | four practices, strengths, family and gates | E-042, 2 Nov |

**Rehearsals and replays.** The H2 and H3 runs were each preceded by a rehearsal on validation under a different go string, never logged; the H2 rehearsal reproduced all 1,105,122 saved cell-pair scores to 1e-6 (E-035). Replays of E-034 and E-036 reproduced the logged results exactly. The E-042 replay was stopped by the system for low memory, so its reproduction rests on the rehearsal and the real run agreeing exactly and on the verifier passing (X-42).

**Verification scripts.** Each confirmatory verifier was shown to fail on corrupted input: the H2 and H3 verifiers have built-in self-test or corruption modes that damage scores, features or logged results, and the H1 verifier was checked by a recorded manual corruption. The locked-test verifier recomputed 36 full and restricted rows with scikit-learn, re-implemented the bootstrap for 33 rows including all family cells, and checked Holm, classes and verdict (E-034). The simulation verifier rebuilt the rows of 720 sampled evader wallets from the raw profit-and-loss table (E-042). The pair-feature verifier recomputed P01 to P30 for 480 sampled pairs in plain Python with no mismatch (E-027).

**Second-author reading.** On 3 November 2026 the second author ran the H2 locked-test and test-preparation verifiers on a clean checkout (36 result rows and 33 bootstrap rows recomputed with no mismatch) and read the model, feature, fold and matching code against the specification; he found the leakage matrix and the wallet-disjoint folds as described (X-21). He signed off after three questions were answered from the code on 12 November: P09 uses one pair of standard deviations, computed once on development, for every configuration, signal and window; B2's early-stopping split is random over rows rather than wallet-disjoint (X-54); and the removed qualifying token is the earliest near-simultaneous shared token, not always the token that created a negative pair, so the restricted evaluation governs. He also found a line-ending defect in the verification chain (checksums taken from CRLF copies failed on an LF checkout); it was fixed by hashing text files on normalized line endings (X-55) and never affected a result.

**Software and provenance.** The runs used Python 3.14.0, numpy 2.5.3, pandas 3.0.6, scipy 1.18.1, scikit-learn 1.9.1 and duckdb 1.5.6, pinned in the repository's lock file; the declared requirements give version ranges, and a clean install from them resolved Python 3.13.12, numpy 2.5.5 and pandas 3.1.1, under which 27 of 31 verifiers passed (E-048). Every random draw is seeded from a CRC32 of the cell name. Derived tables carry SHA-256 hashes in the provenance file. Rebuilt Parquet files can hash differently from the originals even when their content is identical, so a reproduction check should compare content digests, not file hashes.

## B Additional Figures

Figure*: figures/figA1_rho.png | H1 equivalence sensitivity: the smallest ratio margin whose limits contain each cell's 95% interval, for all 27 cells (loose, events and crowd arms) in each window; lower is tighter. Dashed: the declared margin 1.25 (E-016, E-021, E-023).

Figure: figures/figA2_null.png | H1 calibration: bootstrap false-positive rate of the size-adjusted statistic under a placebo-versus-placebo null, per grid cell and window, from 100 draws per cell; dashed: 5% nominal (E-014, E-020, E-022).

Figure: figures/figA3_secondary.png | H2 locked-test secondaries (exploratory): B2 minus the best baseline, configuration C, full evaluation, across activity floors and the template filter, with 95% intervals (500 repetitions, X-33). Hollow: interval includes 0; blue: the primary variant (E-036).

## C Evidence Index

All 48 register entries, with where this paper reports them. The register itself is supplementary material; classes are the proposed paper classes of 12 November 2026 [CHECK (Ninad): apply the classes from your paper_evidence_table_ninad.csv, which never reached the first author; E-047 and E-048 are already in, as exploratory and audit.].

Table*: Evidence index: every registered experiment and where it is reported.
| ID | What it tested | Class | Reported in |
| E-001 | Data layer validation (282 of 311 sampled tokens reproduce the dataset's features on the first author's machine and 311 of 311 on the second author's [CHECK (Ninad): add this run to the E-001 register entry; the number is only in your message, not in the record]; the 29 mismatches are sort-order-dependent features not used) | audit | Sec. 3.2 |
| E-002 | Signal gate: signal-linked pairs and the linkable population | exploratory | Sec. 3.3, 9 |
| E-003 | Premise pilot on high-gain wallets | exploratory | Sec. 5.3 (one sentence) |
| E-004 | KOL seed overlap with the dataset, aggregate counts | descriptive | Sec. 3.4 |
| E-005 | KOL-anchored test of linked wallets (earlier design), superseded | superseded | Sec. 5.3 (one sentence) |
| E-006 | Same-wallet pseudo-pair linkability (proxy) | exploratory | Sec. 6.7 |
| E-007 | Pseudo-pair score applied to cross-wallet pairs | exploratory | Sec. 6.7 |
| E-008 | Deny-list of hubs and exchange accounts | preparation | Sec. 3.3 |
| E-009 | Template-bot filter, v1 (failed) and v2 | preparation | Sec. 3.3 |
| E-010 | Feature ablation, first version, superseded by E-029 | exploratory | register only |
| E-011 | Dataset summary, early-entry profile, power check | descriptive | Sec. 3.2, 5.3, 5.5; Table 2 |
| E-012 | Threshold sweep v1 (biased statistic), superseded | superseded | Sec. 5.2 |
| E-013 | Event-matched placebos, stage 2b v1, superseded by E-018 | superseded | register only |
| E-014 | Placebo-only diagnostics, parameter rule, null calibration | calibration | Sec. 4.1, 5.2; Fig. 6 |
| E-015 | Placebo-only scaling check (size adjustment) | calibration | Sec. 4.1, 5.1 |
| E-016 | H1 on the declared grid, development | exploratory | Sec. 5.1; Fig. 2, 3 |
| E-017 | H1 gap diagnostics (timing, residuals, functional form) | exploratory | Sec. 5.2, 5.3 |
| E-018 | Specificity of the recurring group (development) | exploratory | Sec. 5.3 |
| E-019 | Lookahead audit on real data | audit | Sec. 3.5 |
| E-020 | H1 validation preparation (calibration, MDE) | preparation | Sec. 4.1, 5.2 |
| E-021 | H1, validation, single run | confirmatory | Sec. 5.1 (headline) |
| E-022 | H1 locked-test preparation (counts and calibration only) | preparation | Sec. 4.1, 5.2 |
| E-023 | H1, locked test, single run | confirmatory | Sec. 5.1 (headline) |
| E-024 | Early-buyer co-occurrence baseline B0 | exploratory | Sec. 6.1 |
| E-025 | B0 coverage diagnostic | exploratory | Sec. 6.1 |
| E-026 | Label-free baselines A0, S0, AS0 | exploratory | Sec. 6.1 |
| E-027 | Pair-feature computation and independent verification | preparation | Sec. 4.2, 6.6 |
| E-028 | B1 and B2 development and validation reads | exploratory | Sec. 6.1, 6.2; Table 5 |
| E-029 | B2 group ablation (development) | exploratory | Sec. 6.5; Fig. 4 |
| E-030 | Sensitivity to activity floor and template filter | exploratory | Sec. 6.4 |
| E-031 | Negative-sampler offset check | exploratory | Sec. 6.4 |
| E-032 | Failure analysis (group-level statistics) | exploratory | Sec. 6.5 |
| E-033 | H2 locked-test preparation (labels and counts only) | preparation | Table 2; Sec. 6.3 |
| E-034 | H2, locked test, single run | confirmatory | Sec. 6.3 (headline); Tables 6, 7 |
| E-035 | Run-script rehearsal on validation | audit | App. A |
| E-036 | Locked-test secondary analyses | exploratory | Sec. 6.4, 6.5; Fig. 7 |
| E-037 | Follow-up: group-level recurrence | exploratory | Sec. 5.3 |
| E-038 | Follow-up: repeat followers after the anchor | exploratory | Sec. 5.3 |
| E-039 | Follow-up: crowd turnover among earlier buyers | exploratory | Sec. 5.3 |
| E-040 | Follow-up: size-matched negatives | exploratory | Sec. 6.4 |
| E-041 | Follow-up: planted-effect check of the H1 statistic | exploratory | Sec. 5.4 |
| E-042 | H3 evasion simulation, single run | pre-specified simulation | Sec. 7; Table 8 |
| E-043 | Diagnosis of the delayed-entry reversal | diagnosis | Sec. 7.2 |
| E-044 | Whether rotation and fresh wallet carry the same artifact | diagnosis | Sec. 7.2 |
| E-045 | Cost of linking: time and memory per scored pair | descriptive | Sec. 6.8 |
| E-046 | H1 primary cell by leaderboard list and snapshot date | exploratory | Sec. 5.6 |
| E-047 | H4 language-model comparison, single logged run | exploratory | Sec. 6.9 |
| E-048 | Clean-checkout regeneration on a second machine | audit | Sec. 9; App. A |

## D Deviation Log Summary

The deviation log has 58 entries (X-01 to X-58), each dated and marked with whether results had been seen. By type: 24 protocol changes (X-06 to X-08, X-10 to X-12, X-16, X-17, X-23 to X-25, X-31, X-32, X-40 to X-42, X-46, X-48 to X-52, X-54, X-56); 9 errors found and corrected (X-02, X-04, X-05, X-14, X-15, X-30, X-44, X-57, X-58); 13 limitations and independence disclosures (X-01, X-09, X-13, X-18, X-22, X-26 to X-28, X-43, X-45, X-47, X-53, X-55); 1 reporting rule (X-03); and 11 process lapses (X-19 to X-21, X-29, X-33 to X-39). The entries that shape interpretation are X-01 and X-02 (the validation window had been inspected, and earlier text calling it untouched was wrong), X-04 and X-10 (a biased first statistic and the switch to the size-adjusted one), X-25 to X-28 (the fold change, inflated edge features, swap contamination and tuning on validation), X-43 (the delayed-entry artifact) and X-54 (the early-stopping split). X-45 to X-53 record plan items that were dropped, replaced or never started.
