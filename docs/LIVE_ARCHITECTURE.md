# Live architecture and the building blocks it implies

DRAFT v0.1, 9 Oct 2026. Designed top-down with Walker; to be agreed with Ninad (task W2-15, low priority). **Status after the submitted proposal (D22): this is the next-phase design; the collector checks S1, S2, S3, E1 in section 6 are stretch work.** The building blocks in `docs/PLAN_v3.md` section 0 are **derived from this
document**, not the other way round. An earlier version of that section listed what we had already built and called it "the building blocks"; that was backwards.

## 1. Constraints that shape the design
- **No powerful GPUs long-term.** The system must be collection, storage and CPU analysis first. A language model is a small, optional judgment step, never the engine.
- **Lagged, aggregate, no lookup.** Data is collected continuously, but analysed and reported with a lag of 30 days or more, in aggregate, with pseudonymous ids. No per-address lookup, no real-time output (ethics rules).
- **Public data only; terms of use first.** Anything that scrapes a page or calls an API follows that source's terms (task W2-10).
- **Two people, one semester.** This project proves the phenomenon and the blocks; the live collector is built after, using the feasibility checks in section 6.

## 2. What the product is
A **lagged measurement instrument**. All day it watches public KOL leaderboards, which already filter who is making the biggest moves. It collects the trades of the wallets and tokens
those leaderboards surface, stores everything in one structure, and, with a lag, finds wallets or clusters of wallets that **consistently enter the same tokens before the KOLs, and how far ahead**.
It reports aggregate results, with evidence tiers and error rates, and how they drift against the research baseline.

## 3. Coverage strategy: follow the leaderboard, not the whole market
1. **Snapshot the leaderboard through the day** (interval is a design parameter; every snapshot is kept, dated). Each snapshot is a documented list of KOLs at that time.
2. **Collect the KOLs' trades** (wallet history backfill), then **every token a KOL bought**: the full trade list of that token up to a short time after the KOL's entry, which includes the wallets that entered before.
3. **Backfill the histories of candidate wallets on demand** (how many tokens they traded, how early they usually enter), only for wallets that pass a first filter.
4. **Keep a control sample:** a random sample of tokens no KOL traded, collected the same way. The null model needs base rates, and the whole market is not collected, so the control sample supplies them.
5. **Analyse afterwards** in daily or weekly batches, after the lag.

Known bias: leaderboards list winners and are third-party claims. Results are reported by source and by day.
**Open question this project answers on MELT (experiment E1):** does results computed from only what this collector would see (KOL-traded tokens, backfilled candidates, a control sample)
match results computed from the full market? MELT has the full market, so we can test it.

## 4. Architecture

```
 SOURCES                COLLECT                 STORE (immutable raw, then derived)            ANALYSE (lagged, CPU)                  OUTPUT
 leaderboards  ──► C1 leaderboard snapshotter ─► raw/leaderboard (private, dated, hashed)
                       └► C2 pseudonymiser ────► kol_registry (KOL_nnn); names never leave private/
 chain / RPC   ──► C3 trade collector ─────────► raw/transactions (immutable JSON, hashed)
                       (KOL wallets, KOL tokens, control sample, candidate backfill)
                       └► C4 parser ───────────► parsed/trades (wallet, token, slot, index, type, SOL, tokens)
                                                  └► C5 hygiene: deny-list, hubs, template bots, snipers/bundlers (flags)
                                                  └► C6 signals: funder, bundle, swap, transfer edges (as-of)
                                                  └► C7 base-rate store: per-wallet activity and entry rates (from control sample + backfill)
                                                                  └► C8 recurrence vs null ► C9 group consistency ► C10 lead time
                                                                  └► C11 judgment: gradient boosting; optional WalletLM on ambiguous pairs
                                                                  └► C12 release gate: lag, aggregation, pseudonyms, no lookup ──► aggregate report
 across everything:  C13 evaluation and drift harness (held-out signals, locked windows)   C14 provenance and reproducibility   C15 completeness and cost monitor
```

**Storage layout (one structure, DuckDB over Parquet, no server):** `raw/` (landing zone, never edited; leaderboard snapshots live only in the git-ignored private store because pages contain names),
`parsed/` (trades), `derived/` (features, edges, flags, base rates, groups), `results/` (aggregates only). Every table records its inputs, code version and parameters. This is the layout the research already uses for MELT.

## 5. Building blocks, derived from the architecture
Criticality: **A** = the product cannot exist without it and it is unproven; **B** = needed, risk is moderate; **C** = needed, low risk. "Proof" says how this project shows it works.

| ID | Block | Why it matters (what fails without it) | Crit. | How this project proves it | Status (9 Oct) |
|---|---|---|---|---|---|
| B1 | C1 Leaderboard snapshotter | No documented KOL list in time | A | Spike S2: capture one source for a day, compare with the saved snapshots | Saved-page importer only; terms of use unreviewed |
| B2 | C2 Pseudonymiser | Names would leak | C | Built and tested (registry, leak guard) | Built |
| B3 | C3 Trade collector, with completeness checks | Missing trades silently bias every result | A | Spike S3: collect 3 known tokens and compare with an explorer | Not started |
| B4 | C4 Parser | Everything downstream depends on parsed trades | A | Spike S1: rebuild MELT's rows for 2 or 3 tokens from raw transactions | Not started (MELT is pre-parsed) |
| B5 | C5 Hygiene (deny-list, hubs, template bots, snipers) | Infrastructure and bots create false links and false early entry | B | Built on MELT; stability under new data checked in the live phase | Built, awaiting Ninad's review |
| B6 | C6 Signals (funder, bundle, swap, transfer) | No group evidence | B | Built on MELT; funder and bundle outside MELT are unproven | Built for MELT only |
| B7 | C7 Base-rate store (control sample + backfill) | No null model, so no RQ-b claim | A | Null model on full MELT (W2-03) and experiment E1 (collector view versus full market) | Not built |
| B8 | C8 Recurrence vs null | The core claim | A | Stage 1 of RQ-b on MELT | Raw profile only |
| B9 | C9 Group consistency and persistence | "Group" is undefined without it | A | Stage 2 of RQ-b on MELT | Not built |
| B10 | C10 Lead-time measurement | The final result | B | Stage 3 of RQ-b on MELT | Raw profile only |
| B11 | C11 Judgment layer | Ambiguous pairs stay unresolved | B | Gradient boosting baseline; WalletLM as a gated comparison | Not built |
| B12 | C12 Release gate | Ethics rules would be text only | B | Written as code and tested (lag, aggregation, no lookup) | Rules only |
| B13 | C13 Evaluation and drift harness | We cannot tell whether it still works | B | Windows and held-out protocol on MELT; drift needs live data | Windows built; held-out not built |
| B14 | C14 Provenance and reproducibility | Results cannot be trusted or rerun | C | Built (scripts, verify scripts, ledger) | Built |
| B15 | C15 Completeness and cost monitor | Silent gaps and runaway cost | B | Part of spike S3 | Not started |

Three blocks decide whether the product can exist and are unproven today: **B4 parser, B3 collector completeness, B7 base-rate store.** B1 is next, and depends on a terms-of-use answer.

## 6. What this project proves, in order
- **P1. The phenomenon.** Do consistent groups enter before documented KOLs beyond a base-rate null (RQ-b stages 1 to 3 on MELT)? This is the motivation for building the collector. If it fails, that is the finding and the live phase is not justified.
- **P2. The analysis blocks** (B5 to B13) work on historical data under the held-out protocol.
- **P3 (stretch work, only if weeks 1 to 6 are on time). The collector can feed the pipeline,** by four small checks, each with a pass criterion written before it is run:
  - **S1 Parser fidelity (Ninad).** From raw transactions, rebuild MELT's trade rows for 2 or 3 tokens. Pass: same wallets, same order, amounts within 1%.
  - **S2 Leaderboard capture (Walker).** After the terms-of-use review, capture one leaderboard source repeatedly for a day. Pass: snapshots parse, rankings match the saved-page importer's output on a known day.
  - **S3 Intake completeness (Ninad).** Collect 3 known tokens through the live route. Pass: no missing trades against an explorer; cost per token measured.
  - **E1 Collector-view sufficiency (Walker).** On MELT, recompute the RQ-b results from only what the collector would see. Pass: conclusions unchanged within the intervals; otherwise state what coverage is needed.
- **P4. A written design,** this document, agreed by both of us.

Not in this project: running the collector continuously, WalletLM in production, investigator and auditor agents, social data.

## 7. Cut rules and cost
Estimated effort: S1 and S3 two days each, S2 one day plus the terms review, E1 two days. Per decision D22 all of this is stretch work: it is cut first (WalletLM, then S3, S1, S2, with E1 last among them because E1 is research and
tests the live design cheaply), then RQ-c. The H1 outcome (P1) is never cut.

## 8. Risks
- **Scraping terms.** A leaderboard that forbids scraping blocks B1; fall back to an official API (Solana Tracker KOL API, key required, no redistribution) or manual snapshots.
- **Provider limits and cost.** Helius plan availability is unconfirmed; free RPC is rate-limited. S3 measures it.
- **Leaderboard instability.** Sources change or vanish; every snapshot is kept so history survives.
- **Selection bias.** Winners only; report by source.
- **Ethics.** Names appear in raw pages; they stay in the private store and are pseudonymised at ingestion (C2). The release gate (C12) enforces the lag and the aggregate-only output.

## 9. Open decisions
1. **Decided 9 Oct (Walker): hourly snapshots as the starting point.** Which leaderboard windows to follow still depends on what the source offers and its terms.
2. Size of the control sample.
3. Whether S1 to S3 run on the free tier or need a paid month (budget has $147 reserved, likely unspent).
4. **Decided 9 Oct (Walker): a small always-on machine** (not scheduled runs on a laptop). Which machine is still to be chosen.
