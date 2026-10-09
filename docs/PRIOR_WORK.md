# Lessons from prior work

Written 9 Oct 2026. Details below for Luo et al. were read from the arXiv HTML version (v3, 5 Feb 2026; published at WWW '26) and **the numbers marked
"verify" were not checked against the paper's tables**: open the paper before quoting them. The MELT and TIST entries come from detailed plan v2 (tagged [V] there).

## 1. Luo, Feng, Xu, Liu. *Resisting Manipulative Bots in Meme Coin Copy Trading: A Multi-Agent Approach with Chain-of-Thought Reasoning* (arXiv 2601.08641)

**What it does.** Predicts which wallets are profitable "smart money" to copy, in the presence of manipulative bots. Data: 6,000 Pump.fun meme coins with their complete
trading records (on-chain data from Flipside) plus comments; split chronologically 70/15/15 for training, validation and test. Three GPT-4o agents (wallet, coin, timing) each
give a TRUE/FALSE decision with token logits turned into confidence scores; the three scores are combined with weights optimized for AUC on the validation set.
Baselines: LASSO, XGBoost and a neural network on the same features; a zero-shot multi-agent version without chain-of-thought. Reported: the chain-of-thought multi-agent
system beats the statistical baselines on copier return (about 3% per coin net of frictions) while the zero-shot version is near chance on AUC (verify the exact AUCs and the ablation drops in the paper's tables).

**Bot definitions it uses (all rule-based, interpretable).** Bundle bot: a non-creator wallet that buys in the token's creation block. Sniper bot: a non-creator buy within the first K = 5 blocks
after creation (about 0.4 to 2 seconds on Solana). Bump bot: flip ratio at or above 50, where flips are consecutive opposite trades of identical quantity relative to the net position change.
Comment bot: a few-shot language-model classifier. Limitation they state: gradual bundles spread over several blocks with multi-layer funding networks are much harder to detect.

**What we take from it.**
1. **Chronological splits with no lookahead** are the norm; ours (development, validation, locked test by event time) matches and is stricter.
2. **Interpretable rules first, language model for judgment.** Their bot flags are deterministic; the model only weighs conditions. This supports our order: deny-list and filters, then baselines, then WalletLM.
3. **Give the language model structured conditions, not raw logs.** Zero-shot prompting was near chance; explicit conditions with few-shot examples worked. Our WalletLM input is a numeric pair summary, and our comparison must include a zero-shot and a structured-prompt variant of the model, not only the fine-tuned one.
4. **Gradient boosting is a strong baseline** (XGBoost was the best statistical model). Our B2 must be a real contender, or WalletLM's win means nothing.
5. **Combine specialised scorers, weight them on validation, and ablate.** Removing the wallet agent hurt most (verify numbers). We have already ablated feature groups; the same logic applies to scorer components (funding, behavior, timing).
6. **Snipers and bundlers are a distinct population.** Wallets that buy in the first blocks enter "before" everyone, KOLs included, for mechanical reasons. Our null model must stratify on or remove them (flag K = 5 blocks and creation-block buyers as strata); our raw profile shows only 3 to 4% of recurrent early wallets are first-ten buyers in half their own tokens, so recurrence is not mostly sniping, but the strata still belong in the null.
7. **Gradual bundles with multi-layer funding are the unsolved case** and are exactly the wallets our funder and bundle evidence is meant to expose (RQ-a). Our held-out-signal protocol addresses the circularity they do not.
8. **Check temporal leakage against the language model's own training data.** Before choosing the base model, confirm its training cutoff is before 1 Dec 2024 so it cannot have memorized our window.
9. **Imitation penalty.** On a bonding curve a copier always pays more than the wallet it copies (their Theorem 2). This is the economic reason early entry before a KOL matters, and context for the proposal, not something we test.

**What it does not give us.** Same-entity clustering, a held-out evaluation of linking, any ground truth for common control, or an early-entry measurement against a named public KOL.

## 2. MELT / MemeTrans (Hu, Tekin, Xu, Liu; arXiv 2602.13480)
Our data source. Token-level risk labels, bundle links by co-purchase, shared funder and Jito bundle ID, no published precision for the links. Our files hold 45,609 tokens; the paper reports 41,470 launches (3,906 of our tokens lack MELT's own feature rows, see `docs/DATA_NOTES.md`). Their discussion names account linking as a future use: the same group could publish it, so our ground is the evaluation protocol and the influencer-specific early-entry measurement.

## 3. Hu, Huang, Ilhan, Tekin, Eisenhauer, Loper, Liu. *Matching Accounts on Blockchain via Pseudo Fine-tuning of Language Models* (ACM TIST 17(1), 2026)
(Title and authors identified on 9 Oct through a secondary web index; confirm against the ACM Digital Library page. Earlier documents used a shortened title.)
Nearest prior art for WalletLM. Builds pseudo-labelled pairs from one account's transactions in different periods. We use the same trick for our same-wallet proxy test (28% top-1 among 3,000 candidates) and as WalletLM training data.

## 4. Commercial wallet clustering (Bubblemaps, Nansen, GMGN)
Funding-flow clusters and wallet tags exist as products [V]. Used only as comparators, never ground truth; terms to read first.
