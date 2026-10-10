"""Step 3 of the technical-document build: write Solana_Wallet_Linkability_Technical_Document.docx.

    python docs/technical_document/extract_numbers.py        # repository -> numbers.json (stops if an anchor differs)
    python docs/technical_document/figures/make_figures.py   # numbers.json -> figures/
    python docs/technical_document/build.py                  # numbers.json + figures -> .docx (and .pdf when LibreOffice is installed)

Every number in a table or figure is read from numbers.json. Prose quotes numbers through K()/est() where a
named entry exists; the remaining prose numbers are copied from the repository documents and are checked by
audit.py (every numeric token of the document must occur in a repository source file).
The document is built twice when LibreOffice is available: the first pass is rendered to PDF to read the page
numbers of headings and captions, the second pass writes them into the cached entries of the TOC fields.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from tdlib import Doc, clean  # noqa: E402

N = json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))
MAN = json.loads((HERE / "figures" / "manifest.json").read_text(encoding="utf-8"))
R = N["records"]
META = N["meta"]
OUT = HERE / "Solana_Wallet_Linkability_Technical_Document.docx"
TITLE = "Do Separate Wallets Mean Separate Identities? Evidence from Solana"
VERSION = "1.0"
STATUS_DATE = "10 October 2026"
P, L = 6.5, 9.0   # text widths: portrait, landscape

KEY = {k["id"]: k for k in N["key"]}


def K(i):
    return KEY[i]["text"]


def est(i, short=False):
    k = KEY[i]
    return f"{k['text']} ({k['lo_text']}, {k['hi_text']})" if short else f"{k['text']} (95% interval {k['lo_text']} to {k['hi_text']})"


def cell(w, e, arm, m, stat="adjusted"):
    return next(c for c in N["h1"][w]["cells"] if (c["e"], c["arm"], c["m"], c["statistic"]) == (e, arm, m, stat))


def civ(c):
    return f"{c['text']} ({c['lo_text']}, {c['hi_text']})" if c and "lo_text" in c else (c["text"] if c else "")


def ds(label, tab=None):
    for t in N["data"]["dataset_summary"]:
        for r in t["rows"]:
            if r["cells"][0] == label:
                return r["cells"][1]
    raise KeyError(label)


def mrow(w, cellname, sig, ev):
    return next(r for r in N["rqa"]["model_" + w]["rows"] if (r["cell"], r["signal"], r["evaluation"]) == (cellname, sig, ev))


WINLAB = {"dev": "Development", "val": "Validation", "test": "Locked test"}
FIGS = {}


def build(pages):
    repo_files = set(subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.split())
    D = Doc(TITLE + ": umbrella technical document", "Record of the CS 6983 research project as of " + STATUS_DATE,
            "Walker Yturbides; Ninad Rao (prepared with an AI assistant)", META["commit_short"], repo_files)

    def fig(name, width=None):
        m = MAN[name]
        n = D.figure(HERE / m["file"], m["caption"], m["sources"], m["alt"], width_in=width or min(m["width_in"], P))
        FIGS[name] = n
        return n

    # =========================================================================================== 0 title page
    D.p("")
    D.p("")
    D.p("Umbrella technical document", style="Front Sub")
    D.p(TITLE, style="Front Title")
    D.p("Research questions, phases, architecture, experiments, results, deviations and current state of the project", style="Front Sub")
    D.p("")
    D.table(["Document control", ""], [
        ["Course", "CS 6983 Data-Driven Security and Privacy, Fall 2026 (Prof. Mohit Singhal)"],
        ["Authors", "Walker Yturbides (project lead), Ninad Rao (project engineer); prepared with an AI assistant. An AI coding agent wrote much of the project's code under Walker's direction (`docs/CONTRIBUTIONS.md`)."],
        ["Status line", f"**Record of the project as of {STATUS_DATE}; not a peer-reviewed result.**"],
        ["Document version", f"{VERSION} (generated {META['generated_utc']} UTC)"],
        ["Source", f"`{'007Byte/solana-wallet-linkability'}`, branch `{META['branch']}`, commit `{META['commit_short']}` ({META['commit_date']}): \"{META['commit_subject']}\". {META['commit_count']} commits in the history."],
        ["Frozen designs (git tags)", "; ".join(f"`{t['tag']}` at `{t['commit']}` ({t['date']})" for t in META["tags"])],
        ["How it was built", "`docs/technical_document/extract_numbers.py` reads the repository into `numbers.json`; `figures/make_figures.py` draws the figures from it; `build.py` writes this file. Regenerate after each major task. No analysis was re-run and no number was recomputed or re-rounded."],
        ["What it is not", "Not a paper and not a claim of blindness or confirmation beyond what the record supports. It measures what behaviour reveals about wallets; it never identifies a person. Documented KOL wallets appear only as pseudonymous ids (`KOL_nnn`); no wallet address and no name appears."],
    ], [1.6, 4.9], "Document control.", ["git log (commit " + META["commit_short"] + ")", "docs/CONTRIBUTIONS.md"], bold_first_col=True)
    D.p("**Evidence status labels used throughout** (from `docs/STATUS.md` and `results/README.md`): **C** = confirmatory (pre-registered, run once); **E** = exploratory (informs, does not confirm; a finding here is a hypothesis); **A** = audit or calibration; **P** = preparation (placebo-only and size-only: no KOL-versus-placebo contrast); **D** = descriptive. Every result is given with its window: development, validation or locked test.", style="Note")

    D.h(1, "Contents", style="Unnumbered Heading"); D.headings[-1]["toc"] = False
    D.toc_placeholder("TOC")
    D.h(1, "List of figures", style="Unnumbered Heading"); D.headings[-1]["toc"] = False
    D.toc_placeholder("LOF")
    D.h(1, "List of tables", style="Unnumbered Heading"); D.headings[-1]["toc"] = False
    D.toc_placeholder("LOT")

    # =========================================================================================== 1 executive summary
    D.h(1, "Executive summary")
    D.p("**The question.** Do separate Solana wallets mean separate identities? The project measures, with pre-registered protocols, whether the same wallets enter tokens before documented KOL wallets more often than before matched ordinary wallets (RQ-b, hypothesis H1), how well public on-chain behaviour recovers wallet pairs linked by independent on-chain signals (RQ-a, H2), and which wallet practices break those links (RQ-c, H3). It measures what behaviour reveals; it is never a tool for identifying people.")
    D.p("**The design in five lines.**").paragraph_format.keep_with_next = True
    D.bullets([
        f"Data: public MELT dataset ({ds('Launch-phase trades')} launch-phase and {ds('First-hour-after-migration trades')} post-migration trades, {ds('Distinct wallets')} wallets); {ds('Distinct seed wallets')} pseudonymised KOL seed wallets, {ds('Present in MELT')} in MELT.",
        "Windows on event time: development (1 Dec to 15 Jan), validation (15 Jan to 14 Feb), locked test (14 Feb to 2 Mar 2025); everything point-in-time (gate G1).",
        "H1: seed anchors against matched placebo anchors; outcome = recurrers; sole primary statistic = placebo-fitted size-adjusted residual; one primary test per window; margin log 1.25.",
        "RQ-a: signal-linked pairs (a proxy for common control) against hard co-trader negatives; label-free baselines first, then B1 and B2 under held-out configurations A, B, C.",
        "Record: register entry, log row, independent verify script and deviation log for every test; confirmatory runs tagged, go-guarded, run once.",
    ])
    D.p("**Headline findings, with status.**")
    D.bullets([
        f"**H1, validation [C; pre-registered single run; the window had been inspected by exploratory tests, X-01]:** {R['quotes']['h1_4b']} Class {N['h1']['val']['classification']['primary_class']}, tier {N['h1']['val']['classification']['tier']}, {N['h1']['val']['classification']['grid_agreement']}; n = {KEY['h1.val.primary.adjusted']['n']} seed anchors. H1 is not supported.",
        f"**H1, locked test [C; single run; never inspected; underpowered]:** {est('h1.test.primary.adjusted')}, n = {KEY['h1.test.primary.adjusted']['n']} seed anchors, MDE {K('h1.test.mde')} (above the 1.25 margin, so no equivalence statement is allowed), grid-dependent (14 of 18 cells deficit). **Development [E]:** {est('h1.dev.primary.adjusted')}. The three windows agree in sign and class; no pooled estimate exists by design; the cause of the deficit is not established.",
        f"**RQ-a baselines, development [E]:** similarity of activity and trade size alone (AS0) separates signal-linked pairs from hard co-trader negatives with AUC {K('rqa.dev.base.funder.AS0.auc')} (funder), {K('rqa.dev.base.transfer.AS0.auc')} (transfer), {K('rqa.dev.base.bundle.AS0.auc')} (bundle); early-buyer co-occurrence (B0, AUC 0.56 to 0.62) is a coverage effect.",
        f"**RQ-a model, validation hold-out [E; validation tuned on, X-28; locked test not used]:** in configuration C (behaviour only) B2 minus the best label-free baseline (AS0) in AUPRC at 10:1 is {est('rqa.val.C.funder.full.d_auprc', True)} for funder, {est('rqa.val.C.transfer.full.d_auprc', True)} for transfer and {est('rqa.val.C.bundle.full.d_auprc', True)} for bundle; AUC {K('rqa.val.C.funder.full.b2_auc')}, {K('rqa.val.C.transfer.full.b2_auc')}, {K('rqa.val.C.bundle.full.b2_auc')} against {K('rqa.val.C.funder.full.best_auc')}, {K('rqa.val.C.transfer.full.best_auc')}, {K('rqa.val.C.bundle.full.best_auc')}. The gain holds in the co-trading-restricted and wallet-disjoint rows. Nothing here is confirmatory.",
    ])
    D.p("**Main limitations (as prominent as the findings).** Proxy labels in a small, bot-heavy linkable population (about 12% of wallets). Neither H1 window is clean: validation was inspected before the freeze, the locked test is underpowered with a flagged pool fit. Seeds were selected in hindsight (X-18). Swap rows are construction (X-27); configurations A and B are inflated (X-26); validation is tuned on for RQ-a (X-28); the development read is optimistic and its folds drop two thirds of the negatives (X-25). Model fitting is verified by determinism only; nothing has been reviewed by the second reader (X-21); no hours log (X-19); no clean-checkout test yet (M10).")
    D.p("**What is next.** RQ-a sensitivity analyses (W2-36); Walker's open decisions and the tagged RQ-a locked-test protocol (M8); reviews and approvals (M6); RQ-c simulation (M9); freeze 20 Nov (M10); presentation 1 Dec, report 15 Dec (M11).")
    D.table(["M", "Milestone", "Serves", "Due", "Status (10 Oct 2026)"],
            [[m["cells"][0], m["cells"][1], m["cells"][2], m["cells"][3], m["cells"][4]] for m in R["milestones"]],
            [0.45, 2.75, 0.6, 0.85, 1.85], "Milestone dashboard, M0 to M11 and MX.", ["docs/ROADMAP.md"], small=True, bold_first_col=True)

    # =========================================================================================== 2 research questions
    D.h(1, "Research questions and hypotheses")
    D.h(2, "The questions and what they are not")
    D.p("**One-sentence contribution** (`docs/RESEARCH_PLAN.md` section 1): " + R["quotes"]["contribution"])
    D.p("**Umbrella question** (`docs/EVAL_SPEC.md` section 1):")
    D.quote(R["quotes"]["umbrella"])
    D.p("It is **not** same-owner accuracy (there is no ground truth), **not** a statement about wallets outside the linkable population (about 12% of wallets, bot-heavy), and **not** about any named person.")
    D.bullets([
        "**RQ-b (primary; hypothesis H1):** do the same wallets, or groups of wallets, enter before a documented KOL beyond what matched ordinary wallets show, and how far ahead? Three stages, each run only if the previous one shows something beyond the null: recurrence, group consistency, lead time.",
        "**RQ-a (method validation; hypothesis H2):** how well does behaviour recover wallets linked by independent on-chain signals (shared funder, transfer, bundle; swap as a labelled small case)?",
        "**RQ-c (hypothesis H3):** which wallet practices break the links? A labelled simulation; not started.",
        "**H4 (stretch only, D22):** does a language model (WalletLM) add value on ambiguous pairs? Not started.",
    ])
    D.p("The H1 outcome is the protected result and is never cut; RQ-a validates the method; the language-model comparison and the collector checks S1, S2, S3, E1 are stretch work (decision D22).")
    D.h(2, "Adversary model")
    D.p("An ordinary person with a laptop, public chain data and public leaderboards; no insider data and no real-time access (`docs/RESEARCH_PLAN.md` section 2).")
    D.h(2, "Ethics position")
    D.bullets([
        "Wallet-to-wallet links only; never real-world identities. Results are statistical relationships between wallets at a stated evidence tier, never a verdict about a person.",
        "KOL seeds are pseudonymised (`KOL_nnn`); no names or handles anywhere; seed wallet addresses are not stored in git (decision D16); `tests/test_no_seed_leak.py` fails if a seed address appears in a tracked file.",
        "No lookup tool and no real-time output are released; the method is released, not an attribution service. Data is never committed; MELT is CC BY-NC (non-commercial research use).",
        "**Pending:** the human-subjects determination with Prof. Singhal (task W2-17) and the terms-of-use review of the leaderboard source (task W2-10). Both are open.",
    ])
    D.section(landscape=True)
    D.h(2, "Hypothesis register")
    D.p("The table below is the hypothesis register of the research plan (status column as of 10 Oct). Operational definitions and formulas are in section 5.")
    D.table(["ID", "Research question", "Hypothesis (H1) and null (H0)", "Test statistic and decision rule", "Evidence class and windows", "Status 10 Oct"],
            [r["cells"] for r in R["hypotheses"]], [0.6, 1.25, 1.75, 2.2, 1.3, 1.9],
            "Hypotheses, test statistics, decision rules, evidence class, windows and status.", ["docs/RESEARCH_PLAN.md"], small=True)
    D.section(landscape=False)

    # =========================================================================================== 3 data and population
    D.h(1, "Data and population")
    D.h(2, "The MELT dataset")
    D.p("MELT is a public dataset (CC BY-NC) of Pump.fun tokens that migrated to a DEX: launch-phase (bonding-curve) trades and the first hour after migration, December 2024 to February 2025. Only migrated tokens are present (99.7% of pre-migration tokens have post-migration data), and tokens launched late are right-censored. The data and the seed lists are not in git; all counts below come from generated result files.")
    t = N["data"]["dataset_summary"]
    D.table(["Measure", "Value", "Definition"], [r["cells"] for r in t[0]["rows"]] + [r["cells"] for r in t[2]["rows"]], [2.2, 1.7, 2.6],
            "Dataset counts: MELT volume, wallet activity and token size.", ["results/dataset_summary.md"], small=True)
    D.p(f"Data integrity (E-001, status A): `scripts/validate_data.py` reports {N['data']['validation_summary'].replace('SUMMARY ', '')}; the two warnings are the duplicated rows of one token, explained in `docs/DATA_NOTES.md`. MELT's own feature code reproduces its published features for 282 of 311 sampled tokens (the 29 mismatches are all in top-N PnL features; cause not proven). The per-wallet PnL table conserves SOL for all 45,589 tokens and matches an independent recomputation for 14 tokens with 0 mismatches.")
    D.h(2, "Evaluation windows")
    D.p("Windows are on event time and come only from `src/wallet_linking/eval/splits.py` (half-open intervals). A token launched in one window keeps trading in the next; later events belong to the later window. The locked test starts at the $LIBRA collapse (14 Feb 2025), so it is a regime-shift stress test, and it is 16 days long.")
    fig("fig_windows_exposure")
    t = N["data"]["dataset_summary"][1]
    wb = {w: next(x for x in N["h1"]["diag_" + w]["well_behaved"] if (x["e"], x["m"]) == (15, 5)) for w in WINLAB}
    D.table(["Window", "Dates (UTC, last day inclusive)", "Tokens first traded", "Wallets with 20+ tokens", "Wallets with 40+ tokens", "Seed anchors (20+ tokens)", "Seed anchors eligible at e = 15", "Placebo pool at e = 15"],
            [[WINLAB[w], r["cells"][1], r["cells"][2], r["cells"][3], r["cells"][4], ds(f"Anchors in the {w} window"), str(wb[w]["seed_eligible"]), wb[w]["pool_text"]]
             for w, r in zip(WINLAB, t["rows"])],
            [0.85, 1.25, 0.7, 0.75, 0.75, 0.7, 0.75, 0.75], "Tokens, wallets, seed anchors and placebo pool per evaluation window.",
            ["results/dataset_summary.md", "results/placebo_diagnostics.md", "results/validation_prep.md", "results/test_prep.md"], small=True, bold_first_col=True)
    D.note("The seed-anchor counts 71 / 84 / 50 use the anchor rule of 20+ tokens first bought in the window (with at least 5 events); 70 / 83 / 49 are the anchors eligible at the primary cell (at least 15 events and crowd above 0). Both sets of numbers are correct; they answer different definitions.")
    D.h(2, "The linkable population and the four signals")
    sg = N["data"]["signal_gate"]
    D.table(["Signal", "Distinct pairs", "Wallets in any pair", "Share of all wallets"], [r["cells"] for r in sg[0]["rows"]], [1.6, 1.7, 1.7, 1.5],
            "Size of each linking signal on the full data (signal gate, E-002; status E).", ["results/signal_gate.md"], align=["l", "r", "r", "r"], bold_first_col=True)
    D.p("Evidence tiers (`docs/EVAL_SPEC.md` section 3): tier 1 = swap (wallets in one multi-wallet swap row, 2 to 20 wallets), transfer (one token-transfer row, 2 to 20 wallets) and funder (same non-exchange first signer, cluster of 2 to 100 wallets); tier 2 = bundle (one MELT bundle, at most 20 wallets); tier 3 = co-entry (baseline B0). The signals agree far beyond chance against random pairs, but against a fair baseline of co-traders (wallets that bought the same token within 30 s) same-funder pairs are linked by other signals only about 4 times as often. Across the whole window, 196,524 of 1,651,708 wallets with a swap (11.9%) have any of the four links after the deny-list (`results/null_power_check.md`). **The linkable population is small and bot-heavy; results describe it and not wallets in general.**")
    D.h(2, "KOL seed wallets")
    ko = N["data"]["kol_overlap"][0]
    D.table(ko["header"], [r["cells"] for r in ko["rows"]], [1.5, 0.8, 1.1, 1.2, 1.9],
            "Public leaderboard lists used for the seed wallets (pseudonymised; counts only).", ["results/kol_overlap.md"], small=True)
    D.p(f"The four lists give {ds('Distinct seed wallets')} distinct seed wallets, {ds('Present in MELT')} in MELT, {ds('Meeting the activity rule')} meeting the activity rule of 100+ swaps and 50+ tokens (gate G-KOL needs 30; GO recorded by Walker on 9 Oct, D38). A seed label is an unverified third-party claim.")
    D.p("**Dating caveat (X-18, D23).** All snapshots and the current page post-date the development and validation windows; the 20 Feb snapshot falls inside the locked-test window and the 8 and 19 Mar snapshots fall after the data ends. Leaderboards rank by recent success, so anchors chosen from them are selected in hindsight (survivorship) and may have behaved differently at the time. Earlier snapshots (task W2-13) have not been collected.")
    D.h(2, "Deny-list and template filter")
    dl = N["data"]["denylist_summary"] + N["data"]["denylist_summary_test"]
    acct = {w: {r["cells"][0]: r["cells"][1] for r in dl[i]["rows"]} for w, i in (("dev", 0), ("val", 2), ("test", 4))}
    pairs = {w: {r["cells"][0]: r["cells"] for r in dl[i]["rows"]} for w, i in (("dev", 1), ("val", 3), ("test", 5))}
    D.table(["Window", "Exchange accounts", "Bundle hubs", "Swap hubs", "Transfer hubs", "Distinct accounts", "Swap pairs with a deny-listed end", "Transfer pairs", "Bundle pairs", "Funder pairs"],
            [[WINLAB[w], acct[w]["exchange"], acct[w]["hub_bundle"], acct[w]["hub_swap"], acct[w]["hub_transfer"], acct[w]["distinct accounts in total"],
              f"{pairs[w]['swap'][2]} of {pairs[w]['swap'][1]} ({pairs[w]['swap'][3]})", pairs[w]["transfer"][3], pairs[w]["bundle"][3], pairs[w]["funder"][3]] for w in WINLAB],
            [0.8, 0.6, 0.55, 0.5, 0.6, 0.6, 1.35, 0.5, 0.5, 0.5], "Deny-list v1 per window: exchange accounts and hubs (accounts paired with more than 100 distinct wallets in the window's swap, transfer or bundle edges) and the share of pairs they touch.",
            ["results/denylist_summary.md", "results/denylist_summary_test.md"], small=True, bold_first_col=True)
    tv1, tv2 = N["data"]["template_filter_summary"], N["data"]["template_filter_v2_summary"]
    D.p("The hub limit (100 partners) is the existing tight-cluster limit and was not tuned. A hub is a structural label, not a claim about what the account is. Among validation wallets with 40+ tokens the swap tier almost vanishes after the deny-list (748 linked pairs fall to 10), so swap is kept as a **labelled small case**, never pooled and never a headline (D24). The test-window deny-list was built once, under a guard (D35).")
    D.p("**Template-bot filter.** Version 1 (a fixed radius with at least 10 unlinked near-duplicates) flagged 95.1% of development wallets with 40+ tokens and was abandoned. Version 2 flags the densest 10% by distance to the 10th nearest unlinked neighbour, averaged over two half-window profiles (K = 10 and 10% fixed in advance): 1,502 of 15,011 development wallets and 1,481 of 14,806 validation wallets. It is a declared sensitivity for the RQ-a reads; it changes AS0 by less than 0.005.")
    D.h(2, "Properties of the source data that parsers must respect")
    D.bullets([
        "Row key is (signature, mint, block_index); a signature alone is not unique. Order by (block_slot, block_index); never rely on file order. \"Before\" means a strictly earlier position; ties (wallets in one multi-wallet swap) are broken explicitly.",
        "One token is fully duplicated in the source and is de-duplicated on exact row equality; dust trades carry meaningless prices (a volume-weighted mark over the last 20 swaps is used); transfers move tokens with no SOL and distort per-wallet PnL (ranking uses swap-only PnL).",
        "MELT's creator field is one constant value and cannot anchor a creator analysis; the wallet in a token's mint-and-swap row is used instead.",
        "Our trade total is 261 rows above the figure published by MELT (immaterial; not explained). MELT publishes no checksums, so the downloads cannot be compared with the authors' originals.",
    ])
    D.note("Source: docs/DATA_NOTES.md. The address of the duplicated token is deliberately not reproduced here.")

    # =========================================================================================== 4 architecture
    D.h(1, "Architecture and pipeline")
    D.h(2, "Repository structure")
    cl = R["code_lines"]
    def lines(prefix):
        return sum(v for k, v in cl.items() if k.startswith(prefix))
    D.table(["Package or folder", "What it holds (as built)", "Lines"], [
        ["`src/wallet_linking/ingest/`", "`to_parquet.py`: MELT JSONL to Parquet", str(lines("src/wallet_linking/ingest/"))],
        ["`src/wallet_linking/parse/`", "`pnl.py` (per-wallet, per-token PnL and entry order), `denylist.py` (exchange accounts and hubs), `templates.py` (template-bot filter; v2 density rule is the default)", str(lines("src/wallet_linking/parse/"))],
        ["`src/wallet_linking/signals/`", "`edges.py`: funder, bundle, swap and transfer edges, built point-in-time", str(lines("src/wallet_linking/signals/"))],
        ["`src/wallet_linking/eval/`", "`splits.py` (windows), `lookahead_audit.py`, `matching.py` (canonical bins and seeded bootstrap), `explog.py` (exploration log), `pairsets.py` (pair sets, hard negatives, metrics), `pairfeatures.py` (P01 to P30, G01 to G06), `heldout.py` (configurations A, B, C and wallet-disjoint folds)", str(lines("src/wallet_linking/eval/"))],
        ["`src/wallet_linking/baselines/`", "`b0.py` (early-buyer co-occurrence), `b1.py` (graph heuristic), `b2.py` (gradient boosting, 16-configuration grid), `kol_stats.py` (old H3 statistics), `pseudopair.py` (same-wallet proxy)", str(lines("src/wallet_linking/baselines/"))],
        ["`src/wallet_linking/seeds/`", "`kol_import.py` (addresses from a saved page), `registry.py` (stable `KOL_nnn` ids kept in the git-ignored private folder)", str(lines("src/wallet_linking/seeds/"))],
        ["`src/wallet_linking/` (top level)", "`config.py` (paths from `.env`), `ledger.py` (ledger helper)", str(cl["src/wallet_linking/config.py"] + cl["src/wallet_linking/ledger.py"] + cl["src/wallet_linking/__init__.py"])],
        ["`src/wallet_linking/llm/`", "Placeholder only (stretch work; nothing built)", str(lines("src/wallet_linking/llm/"))],
        ["`scripts/` (producing)", f"{sum(1 for k in cl if k.startswith('scripts/') and 'verify_' not in k)} scripts that generate the result files (sweep, diagnostics, reads, summaries)", str(sum(v for k, v in cl.items() if k.startswith("scripts/") and "verify_" not in k))],
        ["`scripts/verify_*.py`", f"{sum(1 for k in cl if 'scripts/verify_' in k)} independent verification scripts", str(sum(v for k, v in cl.items() if "scripts/verify_" in k))],
        ["`tests/`", f"{len(R['tests'])} test files, {sum(R['tests'].values())} test functions (static count; see Appendix H)", "n/a"],
        ["`results/`", "Generated result files (`*.md`), six CSV logs, `provenance.md`, an index (`README.md`)", "n/a"],
        ["`docs/`", "Status, plan, register, deviations, phases and decisions, pre-registration, protocols, wording rules, ledger entries", "n/a"],
    ], [1.75, 4.15, 0.6], "Repository structure and size of the code (lines per file summed).", ["src/wallet_linking/", "scripts/", "tests/", "CLAUDE.md"], small=True, align=["l", "l", "r"])
    D.p("**Planned and not built** (so not drawn in any figure): the per-candidate null model (`baselines/null_model.py`, task W2-03), `eval/metrics.py` (metrics live in `eval/pairsets.py`), the trade parser, the language-model code (`llm/`), the RQ-c simulation and a one-command pipeline.")
    D.h(2, "Data flow")
    fig("fig_pipeline", 6.3)
    D.p("Data layers: raw MELT (not in git) to Parquet, to derived tables (wallet-token PnL, the four edge tables, wallet ids, deny-lists, template flags), to results generated only by scripts. DuckDB over Parquet is the database; there is no server. Derived tables are identified by SHA-256 in `results/provenance.md` (section 10).")
    D.h(2, "Point-in-time discipline and the lookahead audit")
    D.p("Every edge and feature for a window uses only events with after_ts < timestamp <= until_ts. Gate G1 requires that injected future data is caught. On real data (E-019, status A) the edge builders were run on the trades with every row after the cutoff removed (clean) and on the full data plus injected future rows (dirty); a builder that ignores the cutoff serves as positive control.")
    la = N["data"]["lookahead_audit_real"]
    rows = []
    for w, tb in zip(("Development", "Validation"), la):
        for r in tb["rows"]:
            rows.append([w] + r["cells"])
    D.table(["Window", "Signal", "Edges (clean)", "Edges (dirty)", "Only in clean", "Only in dirty", "Peeking control: only in clean", "Peeking control: only in dirty"], rows,
            [0.95, 0.75, 0.85, 0.85, 0.7, 0.7, 0.85, 0.85], "Lookahead audit on real data: identical output with and without the future data; the peeking control differs for every signal (PASS on development and validation).",
            ["results/lookahead_audit_real.md"], small=True, align=["l", "l", "r", "r", "r", "r", "r", "r"])
    D.p("**What the audit does not cover:** the PnL and entry-order table is built from all data and used with window filters downstream (checked by `scripts/verify_pnl.py` and the per-window filters of the RQ-b scripts); the deny-list, the template filter and the RQ-b scripts are not audited by it; a wrong timestamp in MELT itself would pass. The locked-test window was not audited (the result file covers development and validation).")
    D.h(2, "The record-keeping system")
    fig("fig_governance", 5.4)
    st = R["standards"][1]
    D.table(["Record", "File", "Written", "Rule"], [r["cells"] for r in st["rows"]], [1.9, 1.75, 1.2, 1.65],
            "What is recorded, where, and when it is written.", ["docs/RECORD_KEEPING_STANDARD.md"], small=True)
    D.bullets([
        "**Tags** freeze a design: `pre-minactivity` (before any threshold), `prereg-frozen` (the H1 design), `validation-protocol`, `locked-test-protocol`. A change after a tag is a dated deviation, never a silent edit.",
        "**Guards:** `scripts/threshold_sweep.py --window val|test`, `scripts/placebo_diagnostics.py --window test` and `scripts/build_denylist.py --window test` refuse to run without a go string, refuse a second logged run and refuse to overwrite. The strings are safeguards against accidents, not secrets; they are not reproduced in this document. Replays for verification use `--no-log`.",
        "**Logs:** one row per test, never deleted. The development log is the correction family for any exploratory finding.",
        "**Consistency tests:** `tests/test_docs_in_sync.py` (status date, decision, deviation and experiment numbers), `tests/test_record_keeping.py`, `tests/test_results_index.py`, `tests/test_validation_guard.py`, `tests/test_no_seed_leak.py`.",
    ])

    # =========================================================================================== 5 methods
    D.h(1, "Methods")
    D.p("Formulas are those of `docs/METHODS_AND_STATISTICS.md`; where that file and a frozen document differ, the frozen text (`docs/PREREGISTRATION.md` and the run protocols) governs.")
    D.h(2, "H1 stage 1 (RQ-b): recurrence of wallets before KOL anchors")
    fig("fig_h1_design", 6.0)
    D.h(3, "Objects")
    D.bullets([
        "**Anchor:** a seed wallet that first bought at least T = 20 tokens in the window, with at least e events and crowd > 0. **Placebo anchor:** an ordinary (non-seed, non-deny-listed) wallet with the same eligibility.",
        "**Event** of anchor a on token t: a first bought t in the window, was not its first buyer, and spent at least 1 SOL.",
        "**Candidate:** any other wallet that is not a token creator, not deny-listed and not a seed wallet. **Recurrer of a at level m:** a candidate whose first buy of t is strictly before a's on at least m events (same-transaction ties dropped). R_a(m) = number of recurrers.",
        "**Crowd** c_a = mean over a's events of the number of earlier buyers (candidates).",
    ])
    D.h(3, "Matching")
    D.p("Bins follow one canonical rank rule: sort the pool by (value, wallet address), rank r in 0..n-1, bin = floor(r q / n); a seed anchor takes the lowest bin whose maximum is at least its value. Primary arm \"events\": tokens decile x events decile x median-entry-rank quintile. Robustness arm \"crowd\": the same plus a crowd quintile. Sensitivity arm \"loose\": tokens decile. Each seed anchor gets up to 4 placebos from its cell (seeded draw per (e, arm, wallet); each placebo used once per arm).")
    D.h(3, "Primary statistic (Amendment A, D29) and secondaries")
    D.p("For a window and m, fit by ordinary least squares on the placebo pool only:")
    D.formula("y_i = log(R_i(m) + 0.5) = a_m + b1_m log(events_i) + b2_m log(crowd_i) + eps_i")
    D.formula("residual  r_i = y_i - (a_m + b1_m log events_i + b2_m log crowd_i)")
    D.formula("for seed anchor k with matched placebos M(k):   d_k = r_k - mean over j in M(k) of r_j")
    D.formula("statistic   D = mean over seed anchors k of d_k")
    D.p("D = 0 means no difference at equal size; D < 0 means fewer recurrers than size-expected placebos; exp(D) is a ratio. The fit uses no seed anchor (a real excess is not absorbed), is refit in every window with the same procedure, and its coefficients are recorded. **Secondaries**, reported regardless and never used to override the primary:")
    D.formula("per-slot rate   S*_i = (R_i(m) + 0.5) / (events_i x crowd_i);   raw count   log(R_i + 1)")
    D.p("each as f(anchor) minus the mean over placebos of f (the mean of logs: dividing by the arithmetic mean biases the log-ratio negative under the null, which was the first-sweep error X-04). **Why the adjustment:** on the placebo pool the recurrer count grows as events^1.38 and crowd^0.76 (m = 5; `results/placebo_scaling.md`), so neither the raw count nor the per-slot rate is size-proof.")
    D.h(3, "Uncertainty, calibration, minimum detectable effect, equivalence")
    D.bullets([
        "**Interval:** percentile bootstrap over seed anchors, 2,000 resamples, seed = CRC32 of the cell's name (recorded), coefficients held fixed. The interval is optimistic because anchors share tokens.",
        "**Null contrast:** draw pseudo-seed anchors from the pool in the real seed anchors' bins, match 4 placebos each, compute D; repeat 300 times. The mean over draws should be 0; SE = sd over draws; **MDE = 2.8 x SE** (80% power, two-sided 5%), reported as exp(MDE). The false-positive rate is the share of draws whose bootstrap interval excludes 0 (5% expected).",
        "**Equivalence:** Delta = log 1.25 (conventional; no adversary-gain model exists, X-13). An equivalence statement is allowed only if the window's MDE is at most Delta; a cell is \"equivalent within 25%\" if its 95% interval lies inside (-Delta, +Delta). The smallest margin rho the interval supports, rho_min = exp(max(|lo|, |hi|)), and a pass/fail table at fixed margins form the equivalence sensitivity curve.",
    ])
    D.h(3, "Classification, tiers and the declared grid")
    D.table(["Element", "Rule (frozen in the run protocols)"], [
        ["Cell class", "Excess: lo > 0 (beyond 25% if lo > log 1.25). Deficit: hi < 0 (beyond 25% if hi < -log 1.25). Equivalent within 25%: interval includes 0 and lies inside (-log 1.25, +log 1.25). Inconclusive: otherwise. On the locked test \"equivalent\" and \"inconclusive\" are replaced by one class, \"no difference detected, not powered for equivalence\" (MDE above the margin)."],
        ["Primary cell", "e = 15, m = 5, events arm, size-adjusted residual: the single confirmatory test of a window."],
        ["Declared grid", "e in {10, 15, 20} x m in {4, 5, 6}, events and crowd arms: 18 cells. The conclusion must hold across the grid; if it holds only at one setting, that is the finding."],
        ["Tier (D21)", "Strong: the primary cell and all 18 cells are excess. Partial: the primary cell is excess but not all 18. None: otherwise, with its sub-class from the primary cell and \"robust\" (all 18 cells in one class) or \"grid-dependent\"."],
        ["Multiplicity", "One primary test per window; the other cells are robustness, not separate tests, and carry no correction; the number of cells shown is stated. Benjamini-Hochberg is reserved for wallet-level tests inside passing anchors (not reached)."],
        ["Parameter selection", "Placebo-only: m = 5 unless more than 5% of pool anchors have zero recurrers; e = the smallest value in {5, 10, 15, 20, 30} with at most 5% zero-recurrer anchors, a relative change of the sd of the log per-slot rate to the next e of at most 10%, and at least 50 seed anchors eligible (counts only). Result e = 15, m = 5; not re-selected on validation or the locked test."],
        ["Conditional stages", "Stages 2 (group consistency), 3 (lead time) and 2b (specificity) run only if the tier is strong or partial. They were not run on the confirmatory windows (X-22); stage 2b was run on development only (exploratory)."],
    ], [1.3, 5.2], "H1 classification rules.", ["docs/VALIDATION_RUN_PROTOCOL.md", "docs/LOCKED_TEST_RUN_PROTOCOL.md", "docs/METHODS_AND_STATISTICS.md"], small=True, bold_first_col=True)
    D.p("**Assumptions and limits:** the log-linear form (checked: a quadratic extension changes the contrast by 0.003); anchors treated as exchangeable within bins; placebos are ordinary wallets matched on activity only, not on motive; the outcome counts wallets before the anchor, not their identity.")
    D.h(2, "RQ-a: pair linking")
    fig("fig_rqa_pipeline", 6.0)
    D.h(3, "Pairs, labels and negatives")
    D.bullets([
        "**Eligible wallet:** at least `MIN_WALLET_ACTIVITY` swap trades in the window (primary 5; declared sensitivity 1 / 3 / 5 / 10), not deny-listed, optionally not template-flagged.",
        "**Positives:** pairs with an edge of signal s built point-in-time for the window. They are a **proxy** for common control, not proven same-owner pairs; capped at 10,000 per signal (seeded).",
        "**Hard negatives:** co-trader pairs: both wallets first bought the same token in the same 30-second bucket (two bucket offsets, 0 and 15), in no edge of any signal; sampled 10:1 and 100:1 against positives, stratified by the activity decile of the less active wallet. The stratification leaves similarity of activity free to separate classes; this is reported, not removed.",
    ])
    D.h(3, "Metrics and intervals")
    D.formula("AUC = (sum of positive ranks - n+ (n+ + 1) / 2) / (n+ n-), mid-ranks for ties")
    D.formula("AUPRC = average precision = sum over n of (R_n - R_{n-1}) P_n   (depends on the negative ratio)")
    D.p("Recall at 1% false-positive rate = share of positives above the 99th percentile of negative scores; coverage = share of pairs with a defined score. Intervals for the exploratory reads: bootstrap over connected components of the positive pairs, negatives resampled iid; **paired** bootstrap for differences between scores on the same pairs (200 resamples for the model comparisons). The confirmatory RQ-a evaluation is specified with a token-cluster bootstrap instead (X-16); it has not been run.")
    D.h(3, "Baselines")
    D.bullets(["**Naive:** number of shared tokens.",
               "**B0 (early-buyer co-occurrence, D39):** a wallet is early on a token if its entry rank is at most K = 10. For a pair with at least s_min = 3 shared tokens, c = number of shared tokens where both are early; under the permutation null both are early on token t with probability q_t; c is Poisson-binomial."])
    D.formula("q_t = K (K - 1) / (n_t (n_t - 1))  (1 if n_t <= K);   E = sum q_t;   V = sum q_t (1 - q_t);   score z = (c - E) / sqrt(V)")
    D.bullets(["**A0, S0, AS0 (D41):** a_w = swap trades in the window; m_w = median over bought tokens of ln(SOL spent). No fitted parameters (the standard deviations only standardise)."])
    D.formula("A0 = -|ln a_a - ln a_b|;   S0 = -|m_a - m_b|;   AS0 = -sqrt( ((ln a_a - ln a_b) / sd_ln a)^2 + ((m_a - m_b) / sd_m)^2 )")
    D.h(3, "Pair features and the leakage matrix")
    D.p("The specification (`docs/PAIR_FEATURES_SPEC.md`, D44) was written before any feature or model existed. Every feature is a symmetric function of the two wallets; no wallet identifier is a feature. **One symmetric rule:** for every pair the qualifying token (the earliest shared token with entry times within 30 s) is excluded before any shared-token feature is computed. P09 uses the development window's standard deviations in every window.")
    pf = R["pair_features"][0]
    D.table(["ID", "Group", "Definition", "Undefined when"], [[r["cells"][0], r["cells"][1], r["cells"][2], r["cells"][3]] for r in pf["rows"]], [0.45, 0.8, 3.95, 1.3],
            "Behaviour pair features P01 to P30.", ["docs/PAIR_FEATURES_SPEC.md"], small=True, bold_first_col=True)
    ef = R["pair_features"][1]
    D.table(["ID", "Definition (edge-derived; configurations A and B only, never from the label signal)", "Why"], [r["cells"] for r in ef["rows"]], [0.5, 4.7, 1.3],
            "Edge features G01 to G06.", ["docs/PAIR_FEATURES_SPEC.md"], small=True, bold_first_col=True)
    fig("fig_leakage_matrix")
    pfd = N["rqa"]["pair_features_dev"][2]
    D.table(["Configuration", "Label", "Behaviour features", "Edge features", "Total"], [r["cells"] for r in pfd["rows"]], [1.6, 1.4, 1.3, 1.2, 1.0],
            "Features available per held-out configuration: A leave-one-signal-out, B leave-tier-out, C behaviour only (ten modelling cells).", ["results/pair_features_dev.md"], align=["l", "l", "r", "r", "r"])
    D.h(3, "Models, folds and evaluation")
    D.bullets([
        "**B1 (graph heuristic):** score = sum over allowed signals of w_i x indicator(allowed edge signal i) + w_n x ln(1 + common neighbours in the allowed-signal graph); the weights are the coefficients of an unpenalised logistic regression fitted on the training pairs; 0 where there is no allowed evidence; not defined in configuration C or for bundle in B.",
        "**B2:** `HistGradientBoostingClassifier`, missing values handled natively, no scaling, no class weights; max_iter 300 with early stopping on a random 10% of the training pairs; declared grid of 16: learning rate {0.05, 0.1} x max depth {3, 5} x min samples per leaf {20, 100} x L2 {0, 1}.",
        "**Development read (E-028 step 1):** 3 wallet-disjoint folds (each wallet in one fold; wallets joined by a positive pair share a fold; pairs that straddle folds are dropped, X-25), out-of-fold scores, the 3 best configurations by mean per-fold AUPRC; the reported B2 is the best one, which is optimistic.",
        "**Validation hold-out (step 2b):** trained on all development pairs; one of the 3 chosen by AUPRC at 10:1 on the validation pairs (X-28).",
        "**Comparison with the bar:** B2 minus the best of A0, S0, AS0 (chosen by AUPRC on the same pairs) in AUPRC and AUC, paired component bootstrap. **Restricted evaluation:** positives whose pair has a shared token with entry times within 30 s against all negatives (the symmetric comparison). **Wallet-disjoint row:** validation pairs with neither wallet among the cell's development training wallets.",
        "**Group ablation (E-029):** leave one group out and one group alone, with the hyperparameters of the best E-028 configuration fixed and the same folds.",
    ])
    D.p("**Planned confirmatory shape (not run):** nine primary comparisons (funder, transfer, bundle by A, B, C; swap never pooled), difference in AUPRC at 10:1 against the best label-free baseline, token-cluster bootstrap, Holm-Bonferroni at 0.05 one-sided, on the locked test once, under a protocol written and tagged first (milestone M8).")
    D.h(2, "Stage 2b (specificity; exploratory, development only)")
    D.p("For a seed anchor with at least 20 tokens and e events, split its events by time into halves. The group G_a(m) is the set of candidates before a on at least m first-half events. On second-half events only, the group's pooled before-share = before / (before + after), over events where the member also bought (ties dropped), is measured on a's own events, on the other seed anchors' events and on a's matched placebos' events; specificity = own minus other. The Jaccard overlap of G sets is compared for seed-seed pairs against seed-placebo pairs.")

    # =========================================================================================== 6 phases
    D.h(1, "Phases, milestones, decisions and timeline")
    D.h(2, "Phases of the work in order")
    D.p("The phases below are reconstructed from the ledger entries, the decision log and the commit history; dates and times are those of the record (local time, UTC-4).")
    D.table(["#", "Phase", "When", "What was done", "Record"], [
        ["1", "Foundations", "2 to 5 Oct", "Plan v2; repository; MELT to Parquet and validation; PnL layer; edge tables and signal gate; whale pilot; evaluation windows; lookahead audit (synthetic); planning and team documents.", "D1 to D15; E-001 to E-003; milestone M0"],
        ["2", "Exploration", "7 to 9 Oct (morning)", "KOL seed lists and overlap with MELT; exploratory KOL-anchored test (old H3) on development and validation; pseudo-pair linkability and transfer tests; deny-list v1; template filter v1 (failed) and v2; feature ablation; dataset summary and power check; proposal aligned (H1 primary).", "D16 to D23; E-004 to E-011; X-01, X-18, X-20"],
        ["3", "H1 design and freezing", "9 Oct, 14:38 to 16:08", "Threshold sweep v1 (biased, superseded) and exploration log; event-matched placebos and stage 2b v1; pre-run rules; placebo-only parameter choice; sweep v2 on development; Amendment A (size-adjusted primary); gap diagnostics; lookahead audit on real data.", "D24 to D31; E-012 to E-019; X-04 to X-13; tags `pre-minactivity`, `prereg-frozen`; M1"],
        ["4", "Validation and locked-test runs", "9 Oct, 16:11 to 17:25", "Validation preparation (placebo-only); validation run protocol, tagged; the single validation run; locked-test preparation; locked-test protocol, tagged; the single locked-test run. End-of-day audit corrected the exposure wording.", "D32 to D37; E-020 to E-023; X-01 to X-03, X-22; tags `validation-protocol`, `locked-test-protocol`; M2, M3"],
        ["5", "RQ-a baselines", "9 Oct, 18:24 to 20:26", "G-KOL go recorded; B0 defined, read and diagnosed (coverage effect); A0, S0, AS0 defined and read.", "D38 to D42; E-024 to E-026; X-14 to X-17; M4"],
        ["6", "Record-keeping standard", "9 Oct, 20:35", "Standard adopted; register backfilled for E-001 to E-026; deviations log backfilled; research plan, methods, roadmap, paper outline, provenance and lockfile written.", "D43; X-19 to X-21; M5"],
        ["7", "Pair features and models", "9 Oct, 20:47 to 21:49; 10 Oct, 07:44", "Pair-feature and model specification written first; features implemented and verified; B1 and B2 development read out of fold; group ablation; validation hold-out.", "D44 to D48; E-027 to E-029; X-23 to X-28; M7 (in progress)"],
        ["8", "Documentation audit", "10 Oct, 08:01", "Every narrative document re-read against the register and results and corrected; RQ-a wording rules; docs-in-sync test; after-every-task rule; prompt for this document (08:12).", "D49; X-29; tasks W2-39, W2-40"],
    ], [0.3, 1.1, 1.05, 2.6, 1.45], "Phases of the project in order, with their decisions, experiments, deviations and milestones.",
            ["docs/ledger/entries/", "docs/PHASES.md", "docs/EXPERIMENT_REGISTER.md", "docs/DEVIATIONS.md", "git log"], small=True)
    fig("fig_timeline_project")
    D.p("The record shows that the H1 design was frozen, both protocols were written and tagged, and both confirmatory runs were made on the afternoon of 9 October (first freeze tag at 14:53, validation result committed at 16:41, locked-test result committed at 17:25), and that the RQ-a baselines, features, models and ablation followed the same evening. The deviations log records what this pace cost: exposure wording that had to be corrected the same day (X-02), narrative documents that were stale by the next morning (X-29), and no independent review yet (X-21).")
    D.h(2, "Gates")
    fig("fig_gates", 6.3)
    D.table(["Gate", "When", "Pass criterion and status"], [g["cells"] for g in R["gates"] if g["cells"][0] != "Gate"], [1.1, 1.0, 4.4],
            "Gates and their recorded status.", ["docs/PHASES.md"], small=True, bold_first_col=True)
    D.h(2, "Milestones")
    fig("fig_milestones")
    fig("fig_forward_plan")
    D.p("Critical path (`docs/ROADMAP.md`): M5 to M6 (the second reader reads the record) to M7 (needs the pair-feature specification) to M8 (needs the protocol) to M10 to M11; M9 runs in parallel to M7 and M8. The hours log is needed for the tempo check; without it the project cannot honestly judge whether M7 to M9 fit.")

    ov = {m["cells"][0]: m["cells"] for m in R["milestones"]}
    mrows = []
    for mid, txt in R["roadmap_detail"].items():
        ids = mid.split(" and ")
        body = " ".join(ln.strip().lstrip("- ").strip() for ln in txt.splitlines() if ln.strip())
        mrows.append([mid, re.sub(r"\s*\((?:done|done on dev|in progress.*?|due .*?|labelled; cut first)\)\s*$", "", R["roadmap_titles"][mid]), "; ".join(dict.fromkeys(ov[i][2] for i in ids)),
                      "; ".join(dict.fromkeys(ov[i][3] for i in ids)), "; ".join(dict.fromkeys(ov[i][4] for i in ids)), body])
    D.section(landscape=True)
    D.table(["M", "Title", "Serves", "Due", "Status", "What it proves or tests; entry and exit criteria; evidence; owner; risk or limitation (text of the roadmap; a field the roadmap does not state for a milestone is absent)"], mrows,
            [0.5, 1.2, 0.5, 0.65, 1.15, 5.0], "Milestones in detail.", ["docs/ROADMAP.md"], small=True, bold_first_col=True)
    D.section(landscape=False)
    D.h(2, "Decisions")
    fig("fig_decisions_timeline")
    D.p(f"The decision log runs from D1 to {K('count.latest_decision')}: D1 to D11 are in the Word plan v2 of 2 Oct, D12 to D49 in `docs/PHASES.md`. All decisions were made by Walker; Ninad's approval of the H1 decisions is recorded on Walker's word (D31, X-21). The full log is Appendix C.")

    # =========================================================================================== 7 results H1
    D.h(1, "Results: H1 (RQ-b)")
    D.p("**How the H1 result must be worded** (`docs/H1_WORDING.md` 4b, applied mechanically):")
    D.quote(R["quotes"]["h1_4b"])
    D.p("Scope sentence to attach: " + R["quotes"]["h1_scope"])
    D.p("Never \"KOLs recur significantly less\" without the qualifier above; never a statement about coordination; never \"wallets cannot be linked\" (RQ-a measures other, stronger signals). A null on H1 is a statement about one signal under this bin definition, these anchor rules, this statistic and this window.")
    D.h(2, "Primary cell by window")
    fig("fig_h1_primary")
    sb = R["h1_side_by_side"]
    D.table(sb["header"], [r["cells"] for r in sb["rows"]], [1.35, 1.45, 0.55, 0.5, 1.25, 0.55, 0.85],
            "The three windows side by side, as fixed in the wording document. No pooled estimate or combined test is computed (design).", ["docs/H1_WORDING.md", "results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md"], small=True, bold_first_col=True)
    D.bullets([
        f"**Validation [C]:** {est('h1.val.primary.adjusted')}; {KEY['h1.val.primary.adjusted']['n']} seed anchors; class deficit (not beyond 25%: the upper end is above -log 1.25); tier none; robust (all 18 cells deficit, range -0.088 to -0.254 over the events and crowd arms). Excess recurrence above 25% is ruled out for this window (MDE {K('h1.val.mde')}); two-sided equivalence at 25% is not met (smallest supported margin {K('h1.val.rho_min')}). **Exposure:** the run is pre-registered and single-run but not blind; the window had been inspected by exploratory tests on 7 Oct (X-01).",
        f"**Locked test [C]:** {est('h1.test.primary.adjusted')}; {KEY['h1.test.primary.adjusted']['n']} seed anchors; class deficit; tier none; grid-dependent (14 of 18 cells deficit; the four m = 4 cells, namely e = 10 crowd arm, e = 15 events and crowd arms, e = 20 crowd arm, include 0). Equivalence was not allowed (MDE {K('h1.test.mde')}); the smallest margin the interval supports is {K('h1.test.rho_min')}. The pool fit differs from development in every grid cell (flagged; a finding). It corroborates the sign and class of validation in the only never-inspected window and does not replace the validation outcome (protocol section 5; reporting rule X-03).",
        f"**Development [E]:** {est('h1.dev.primary.adjusted')}; {KEY['h1.dev.primary.adjusted']['n']} seed anchors; all 18 cells deficit. The development window cannot support a confirmatory claim: its contrast had been seen before the rules were fixed (X-09).",
    ])
    D.h(2, "The declared grid")
    fig("fig_h1_grid")
    for w in WINLAB:
        H = N["h1"][w]
        eq = {(q["e"], q["arm"], q["m"]): q for q in H["equivalence"]}
        rows = []
        for e in (10, 15, 20):
            for arm in ("loose", "events", "crowd"):
                for m in (4, 5, 6):
                    a = cell(w, e, arm, m)
                    rows.append([str(e), arm, str(m), str(a["n"]), ("**" + civ(a) + "**") if (e, arm, m) == (15, "events", 5) else civ(a), a["share_gt0_text"],
                                 eq[(e, arm, m)]["rho_min_text"], civ(cell(w, e, arm, m, "per_slot")), civ(cell(w, e, arm, m, "raw"))])
        D.table(["e", "Arm", "m", "n", "Size-adjusted residual (95% CI)", "Share > 0", "rho_min", "Per-slot rate S* (95% CI)", "Raw count log(R + 1) (95% CI)"], rows,
                [0.3, 0.5, 0.25, 0.3, 1.45, 0.5, 0.5, 1.35, 1.35],
                f"H1 stage 1, {WINLAB[w].lower()} window [{H['status']}]: every cell of the grid (27 cells: 3 e x 3 arms x 3 m; the 18 events-arm and crowd-arm cells decide the tier; the loose arm is a sensitivity). n = seed anchors with placebos. Primary cell in bold.",
                [H["file"]], small=True, align=["c", "l", "c", "r", "l", "r", "r", "l", "l"])
    D.h(2, "Equivalence and the minimum detectable effect")
    fig("fig_h1_equivalence")
    prim = {w: next(q for q in N["h1"][w]["equivalence"] if (q["e"], q["arm"], q["m"]) == (15, "events", 5)) for w in WINLAB}
    marg = ["1.10", "1.15", "1.20", "1.25", "1.30", "1.40", "1.50"]
    D.table(["Window", "Mean (95% CI)", "rho_min"] + marg, [[WINLAB[w], civ(prim[w]), prim[w]["rho_min_text"]] + [prim[w]["margins"][m] for m in marg] for w in WINLAB],
            [1.0, 1.5, 0.6] + [0.4857] * 7, "Equivalence sensitivity at the primary cell: does the 95% interval lie inside (-log rho, +log rho)? On the locked test no equivalence statement is allowed whatever the row shows (MDE above the margin).",
            ["results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md"], small=True, bold_first_col=True)
    D.h(2, "Calibration: the null contrast")
    fig("fig_h1_null")
    rows = []
    for w in WINLAB:
        for x in N["h1"]["diag_" + w]["null"]:
            if x["e"] in (10, 15, 20) and x["m"] in (4, 5, 6):
                b = "**" if (x["e"], x["m"]) == (15, 5) else ""
                rows.append([WINLAB[w], str(x["e"]), str(x["m"]), str(x["n_per_draw"]), x["adj_mean"], x["adj_se"], x["adj_mde_log"], f"{b}{x['adj_mde_ratio']}{b}", x["adj_fpr"], x["slot_mde_ratio"], x["slot_fpr"]])
    D.table(["Window", "e", "m", "Anchors per draw", "Adjusted: mean", "SE", "MDE (log)", "MDE ratio", "FPR", "Per-slot: MDE ratio", "Per-slot: FPR"], rows,
            [0.95, 0.3, 0.3, 0.6, 0.7, 0.6, 0.65, 0.6, 0.45, 0.75, 0.6],
            "Null contrast and minimum detectable effect in the declared grid, per window (300 draws; false-positive rate on the first 100 draws; 5% expected). Status A for development, P for validation and the locked test. Primary cell in bold.",
            ["results/placebo_diagnostics.md", "results/validation_prep.md", "results/test_prep.md"], small=True, align=["l", "c", "c", "r", "r", "r", "r", "r", "r", "r", "r"])
    D.p(f"The null contrast is unbiased (means within +-0.006 of 0 on development and validation and within +-0.011 on the locked test in the grid cells); the bootstrap false-positive rate is 2% to 10% against 5% expected. The MDE at the primary cell is {K('h1.dev.mde')} (development), {K('h1.val.mde')} (validation) and **{K('h1.test.mde')} (locked test: above the margin 1.25)**. The bootstrap false-positive rates of the null draws are not recomputed by the verify script.")
    D.h(2, "Pool-fit stability")
    fig("fig_h1_fit")
    D.table(["e", "m", "b_events: test", "dev", "validation", "change vs dev", "b_crowd: test", "dev", "validation", "change vs dev", "Flag (> 0.15 vs dev)"],
            [[str(r["e"]), str(r["m"]), r["b_events_test"], r["b_events_dev"], r["b_events_val"], r["b_events_change"], r["b_crowd_test"], r["b_crowd_dev"], r["b_crowd_val"], r["b_crowd_change"], r["flag"]]
             for r in N["h1"]["test"]["stability_vs_dev"]],
            [0.35, 0.35, 0.7, 0.55, 0.65, 0.65, 0.7, 0.55, 0.65, 0.65, 0.7],
            "Pool-fit coefficients per window (status P). Validation is stable against development (largest change 0.080); the locked test is flagged in every cell. The claim of each window uses that window's own fit.",
            ["results/locked_test_run.md", "results/validation_prep.md", "results/test_prep.md"], small=True, align=["c", "c"] + ["r"] * 8 + ["c"])
    fig("fig_h1_power")
    D.h(2, "Secondaries and size balance")
    fig("fig_h1_secondaries")
    rows = []
    for w in WINLAB:
        for arm in ("events", "crowd"):
            b = {x["quantity"]: x for x in N["h1"][w]["balance"] if (x["e"], x["arm"]) == (15, arm)}
            s = next(x for x in N["h1"][w]["sections"] if (x["e"], x["arm"]) == (15, arm))
            rows.append([WINLAB[w], arm, f"{s['seed_anchors']} / {s['with_placebos']} / {s['with_full_4']}", civ(b["tokens"]), civ(b["events"]), civ(b["crowd"])])
    D.table(["Window", "Arm", "Seed anchors / with placebos / with the full 4", "Tokens", "Events", "Crowd"], rows, [1.0, 0.65, 1.45, 1.15, 1.1, 1.15],
            "Size balance of seed anchors against their matched placebos at e = 15 (mean log-ratio, 95% CI). A residual crowd imbalance remains in the events arm, which is why the crowd arm is informative and why the statistic adjusts for size.",
            ["results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md"], small=True)
    D.p(f"On validation the crowd arm gives {est('h1.val.crowd.adjusted', True)} and the secondaries are per-slot {est('h1.val.primary.per_slot', True)} and raw count {est('h1.val.primary.raw', True)}; the raw count alone would classify as equivalent within 25%, a divergence that is reported and not used to change the classification. The deficit grows with m in every window.")
    D.h(2, "Parameter selection (placebo-only)")
    rows = []
    for w in WINLAB:
        for x in N["h1"]["diag_" + w]["well_behaved"]:
            if x["m"] == 5:
                rows.append([WINLAB[w], str(x["e"]), x["pool_text"], x["zero_share_text"], x["sd_log_slot"], x["rel_change_text"] or "n/a", str(x["seed_eligible"])])
    D.table(["Window", "e", "Pool anchors", "Zero recurrers", "sd log S* (R > 0)", "Relative change of sd to next e", "Seed anchors eligible"], rows, [1.0, 0.4, 0.95, 0.95, 1.05, 1.2, 0.95],
            "Well-behavedness at m = 5 by minimum anchor events e (the input of the pre-registered selection rule: zero share at most 5%, sd change at most 10%, at least 50 seed anchors). Development selected e = 15; on validation and the locked test the rule would pick e = 10, which is reported and not acted on (no re-selection).",
            ["results/placebo_diagnostics.md", "results/validation_prep.md", "results/test_prep.md"], small=True, align=["l", "c", "r", "r", "r", "r", "r"])
    ps = N["h1"]["placebo_scaling"][0]
    D.table(ps["header"], [r["cells"] for r in ps["rows"]], [0.8, 2.0, 2.0, 1.7], "Placebo-only scaling check on development (pool anchors with at least 15 events; status P): proportional scaling would mean b1 = b2 = 1. Basis of Amendment A. No separate verify script.",
            ["results/placebo_scaling.md"], align=["c", "c", "c", "c"])
    D.h(2, "Diagnostics of the deficit (development, exploratory)")
    gd = N["h1"]["gap_diagnostics"]
    D.table(gd[0]["header"], [r["cells"] for r in gd[0]["rows"]], [1.5, 0.9, 1.0, 2.0, 1.1], "Entry timing of seed anchors against their matched placebos (development, E).", ["results/gap_diagnostics.md"], small=True)
    D.p("Among ordinary anchors the placebo-only residual slopes predict a timing-driven gap of -0.001 against the observed -0.181 (-0.253, -0.115); adding the timing terms to the placebo fit leaves the contrast negative, -0.133 (-0.204, -0.067); a quadratic extension of the fit moves R-squared from 0.8642 to 0.8684 and gives -0.184 (-0.255, -0.122). **Neither entry timing nor the log-linear form explains the deficit; its cause is open** (the anchor's own trade size and token type are untested). This diagnosis changed nothing in the frozen design.")
    fig("fig_h1_stage2b")
    s2 = N["h1"]["specificity_2b"][0]
    D.table(["m", "Anchors with a group", "Median group size", "Own", "Other KOLs", "Placebos", "Own - other KOLs (95% CI)", "Own - placebos (95% CI)", "Jaccard KOL-KOL", "Jaccard KOL-placebo"], [r["cells"] for r in s2["rows"]],
            [0.3, 0.6, 0.6, 0.5, 0.55, 0.6, 1.2, 1.2, 0.45, 0.5], "Stage 2b specificity (development, E; 70 seed anchors, 280 event-matched placebo anchors): a general early-buyer pool, no KOL-specific group.", ["results/specificity_2b.md"], small=True)
    D.h(2, "Earlier exploratory H1 probes (superseded or descriptive)")
    D.bullets([
        "**Whale pilot (E-003, E):** for the nine highest-gain wallets no wallet precedes any of them in 3 or more of 5 events; two nominal p < 0.05 do not survive correction; low power.",
        "**KOL-anchored test, old H3 (E-005, E; development and validation):** no support; KOL anchors look no different from placebo anchors. **This test inspected the validation window (X-01).**",
        "**Early-entry profile and power check (E-011, D):** 71 development anchors, 8,405 events, 217,657 candidate wallets before an anchor at least once; 823,953 (anchor, candidate) pairs, so Benjamini-Hochberg at q < 0.05 can flag a candidate only if it was before the anchor on at least 24 shared events at r0 = 0.5. The 21,323 (anchor, wallet) pairs on 5+ events involve only 4,716 distinct wallets: the same wallets recur before many anchors. This led to the hierarchical design (D21).",
        "**Threshold sweep v1 (E-012) and event-matched placebos with stage 2b v1 (E-013):** superseded; the first statistic was biased negative under the null (X-04) and the bin and bootstrap rules changed (X-07).",
    ])

    # =========================================================================================== 8 results RQ-a
    D.h(1, "Results: RQ-a")
    D.p("**How the RQ-a result must be worded** (`docs/STATUS.md`, `docs/RQA_WORDING.md`):")
    D.quote(R["quotes"]["rqa_status"])
    D.p("Never \"wallets can be linked\" or \"owners identified\"; never a swap number as a behavioural result (construction, X-27); never a configuration A or B gain as behavioural (edge features inflated, X-26); never \"confirmed\" or \"significant\" for RQ-a; never compare AUPRC levels between development (ratio about 3:1) and validation (10:1). **Mandatory qualifiers:** proxy labels in a bot-heavy population; hard co-trader negatives stratified on the less active wallet's activity only; one data source and period; the gain is an association with strongly self-similar (script-like) wallet pairs, not evidence about owners; development numbers are optimistic by the grid selection; the model fitting is verified by determinism only.")
    D.h(2, "Exploratory proxy tests (7 to 9 Oct)")
    ppl = N["rqa"]["pseudopair_linkability"]
    D.table(["Split", "Method", "Candidates", "Top-1 (95% CI)", "Top-10 (95% CI)", "MRR"],
            [[sp, r["cells"][0], r["cells"][1], f"{r['cells'][2]} ({r['cells'][3]})", f"{r['cells'][4]} ({r['cells'][5]})", r["cells"][6]] for sp, tb in (("time (realistic)", ppl[0]), ("interleaved (easy upper bound)", ppl[2])) for r in tb["rows"]],
            [1.3, 1.75, 0.75, 1.15, 1.15, 0.4], "Same-wallet matching (E-006, E): a wallet's later half matched among candidates from behaviour only (trained on development, evaluated on validation; wallets with 40+ tokens). A proxy for the behavioural fingerprint, not cross-wallet linking; chance for top-1 is 0.0003 among 3,000 candidates.",
            ["results/pseudopair_linkability.md"], small=True)
    fig("fig_rqa_transfer")
    fa = N["rqa"]["feature_ablation"]
    D.table(["Variant", "Funder AUC (drop, 95% CI)", "Transfer AUC (drop, 95% CI)", "Bundle AUC (drop, 95% CI)", "Same-wallet top-1"],
            [["full model"] + fa[0]["rows"][0]["cells"][:3] + [fa[0]["rows"][0]["cells"][3]]] + [["without " + r["cells"][0]] + r["cells"][1:5] for r in fa[1]["rows"][:1]] + [["only " + r["cells"][0]] + r["cells"][1:5] for r in fa[2]["rows"][:1]],
            [1.2, 1.5, 1.5, 1.5, 0.8], "Feature ablation of the proxy model (E-010, E; deny-list and template filter applied): trade size (SOL spent per token) carries most of the behaviour-only signal. Whether similar spend is just similar funding amounts is untested. This finding led to the size-only baseline.",
            ["results/feature_ablation.md"], small=True, bold_first_col=True)
    D.h(2, "Baselines: naive, B0, A0, S0, AS0 (development, exploratory)")
    fig("fig_rqa_baselines")
    rows = []
    b0 = {(b["signal"], b["score"]): b for b in N["rqa"]["b0"] if b["variant"] == "Primary results" and b["ratio"] == "10:1"}
    for b in N["rqa"]["baselines"]:
        if b["variant"].startswith("Primary results") and b["ratio"] == "10:1":
            if b["score"].startswith("diff"):
                rows.append(["swap (labelled case)" if b["signal"] == "swap" else b["signal"], b["score"].replace("diff ", "difference: "), civ(b["auc"]), "", "", ""])
            else:
                cov = b0.get((b["signal"], b["score"]), {}).get("coverage", "") if b["score"] == "B0 z" else ""
                rows.append(["swap (labelled case)" if b["signal"] == "swap" else b["signal"], b["score"], civ(b["auc"]), b["auprc"], b["recall_1pct"], cov])
    D.table(["Signal", "Score", "AUC (95% CI) or AUC difference", "AUPRC", "Recall at 1% FPR", "B0 coverage (pos / neg)"], rows, [1.05, 2.3, 1.45, 0.5, 0.6, 0.6],
            "Baselines, primary variant (floor 5, deny-list, template filter off, 10:1; 10,000 positives and 100,000 negatives per signal), development, E. Differences are paired (best of A0, S0, AS0 minus the other score). 260,599 eligible wallets; positives available before the cap: funder 151,224, transfer 23,881, bundle 47,003, swap 11,800.",
            ["results/baselines_dev_read.md", "results/b0_dev_read.md"], small=True)
    sens = {}
    for b in N["rqa"]["baselines"]:
        if b["score"] == "AS0 activity and size" and b["ratio"] == "10:1":
            v = "floor 5 (primary)" if b["variant"].startswith("Primary") else b["variant"].replace(" (10:1)", "")
            sens.setdefault(v, {})[b["signal"]] = b["auc"]["text"]
    D.table(["Variant", "Funder", "Transfer", "Bundle", "Swap (labelled case)"], [[v, d["funder"], d["transfer"], d["bundle"], d["swap"]] for v, d in sens.items()], [2.3, 1.05, 1.05, 1.05, 1.05],
            "AS0 AUC across the declared sensitivities (activity floors 1, 3, 5, 10 and the template filter), development, E.", ["results/baselines_dev_read.md"], align=["l", "r", "r", "r", "r"])
    D.p("Reading (as fixed in the record): wallets linked by a public signal have much more similar activity and order size than co-traders have, even with the negatives stratified by the activity of the less active wallet. This is what one operator running several bots with one script would produce; it is a proxy for common control, not proof of it. AS0 is the bar B1 and B2 must beat.")
    D.h(3, "B0 is a coverage effect")
    fig("fig_rqa_b0_coverage")
    bc = N["rqa"]["b0_covered_only"][0]
    D.table(["Signal", "Defined: positives / negatives", "(a) AUC of 'defined' alone", "(b) B0 z among defined pairs (95% CI)", "(b) Naive count among defined pairs", "Median shared tokens: pos / neg", "Early-early shared token: pos / neg"], [r["cells"] for r in bc["rows"]],
            [0.9, 1.6, 0.7, 1.05, 0.75, 0.75, 0.75], "B0 coverage diagnostic (E-025, E). The first summary of B0 (\"a small signal about linkage\") was too generous and was corrected (X-15).", ["results/b0_covered_only.md"], small=True)
    D.h(2, "Pair-feature descriptives and construction artefacts (preparation)")
    D.p(f"Features were computed for {N['rqa']['pair_features_dev_header_line'].rstrip('.')} on development, and for {N['rqa']['pair_features_val_header_line'].split('. Standard')[0]} on validation (validation swap has only 3,721 positives). Counts only: no score, no model.")
    fig("fig_rqa_artefacts")
    fig("fig_rqa_undefined")
    D.p("Because every negative co-trades by construction while only part of the positives do, a model could learn \"no near-simultaneous co-entry means positive\". The symmetric exclusion of the qualifying token and the mandatory co-trading-restricted evaluation control this; coverage differences are reported, not repaired.")
    D.h(2, "B1 and B2 against the best label-free baseline")
    fig("fig_rqa_b2_levels")
    fig("fig_rqa_b2_diff")
    D.bullets([
        f"**Development, out of fold [E; optimistic by grid selection; ratio about 3:1, X-25]:** configuration C, full: AUPRC difference funder {est('rqa.dev.C.funder.full.d_auprc', True)}, transfer {est('rqa.dev.C.transfer.full.d_auprc', True)}, bundle {est('rqa.dev.C.bundle.full.d_auprc', True)}; restricted: {K('rqa.dev.C.funder.restricted.d_auprc')}, {est('rqa.dev.C.transfer.restricted.d_auprc', True)}, {K('rqa.dev.C.bundle.restricted.d_auprc')}.",
        f"**Validation hold-out [E; 3-way choice on validation, X-28; 10:1]:** configuration C, full: funder {est('rqa.val.C.funder.full.d_auprc', True)}, transfer {est('rqa.val.C.transfer.full.d_auprc', True)}, bundle {est('rqa.val.C.bundle.full.d_auprc', True)}; restricted: {K('rqa.val.C.funder.restricted.d_auprc')}, {K('rqa.val.C.transfer.restricted.d_auprc')}, {K('rqa.val.C.bundle.restricted.d_auprc')}; wallet-disjoint: {K('rqa.val.C.funder.wallet_disjoint.d_auprc')}, {K('rqa.val.C.transfer.wallet_disjoint.d_auprc')}, {K('rqa.val.C.bundle.wallet_disjoint.d_auprc')}.",
        "**B1** is far below the label-free baseline for funder, transfer and bundle (AUPRC 0.22 to 0.74 on development, 0.09 to 0.82 on validation, the high end being swap); since edge features are inflated in B1's favour (X-26), its weakness is not an artefact of the sampler.",
        "**Configurations A and B** add 0.00 to 0.02 AUPRC over C on validation; their edge features are inflated by the negative sampler and must not be read as behavioural gains.",
        "**Swap rows** (shown for completeness) are not a behavioural test. **Bundle** rests on SIZE (section 8.6).",
    ])
    hdr = ["Cell", "Evaluated on", "Positives", "Negatives", "Best baseline (AUPRC)", "B2 AUPRC", "B2 minus best, AUPRC [95% CI]", "B2 AUC", "Best AUC", "B2 minus best, AUC [95% CI]", "B1 AUPRC", "Naive P13 AUPRC"]
    wid = [0.75, 0.7, 0.6, 0.65, 0.85, 0.55, 1.45, 0.5, 0.5, 1.4, 0.5, 0.55]

    def mtab(w, ev, cap):
        rows = []
        for r in N["rqa"]["model_" + w]["rows"]:
            if r["evaluation"] == ev:
                da, dc = r["d_auprc"], r["d_auc"]
                rows.append([r["cell"], r["signal"] + (" (labelled case)" if r["signal"] == "swap" else ""), r["positives_text"], r["negatives_text"], f"{r['best_baseline']} ({r['best_auprc']})", r["b2_auprc"],
                             f"{da['text']} [{da['lo_text']}, {da['hi_text']}]", r["b2_auc"], r["best_auc"], f"{dc['text']} [{dc['lo_text']}, {dc['hi_text']}]", r["b1_auprc"], r["naive_auprc"]])
        D.table(hdr, rows, wid, cap, [N["rqa"]["model_" + w]["file"]], small=True, align=["l", "l", "r", "r", "l", "r", "l", "r", "r", "l", "r", "r"], bold_first_col=True)
    D.section(landscape=True)
    mtab("dev", "full", "B1 and B2, development window, out of fold, full evaluation [E]. Optimistic (grid chosen on the reported folds); evaluated ratio about 3:1 (X-25); configurations A and B inflated (X-26); swap is construction (X-27).")
    mtab("dev", "restricted", "B1 and B2, development window, out of fold, co-trading-restricted evaluation [E] (positives that co-trade within 30 s on some token against all negatives).")
    mtab("val", "full", "B1 and B2, validation hold-out, full evaluation at 10:1 [E]. One of the 3 best configurations chosen on these pairs (X-28): not a clean confirmation.")
    mtab("val", "restricted", "B1 and B2, validation hold-out, co-trading-restricted evaluation [E].")
    mtab("val", "wallet_disjoint", "B1 and B2, validation hold-out, wallet-disjoint rows [E] (validation pairs with no wallet among the cell's development training wallets).")
    D.section(landscape=False)
    D.h(2, "The grid choice")
    gdv, gvl = N["rqa"]["model_dev"]["grid"], N["rqa"]["model_val"]["grid"]
    vmap = {g["cells"][0]: g["cells"] for g in gvl}
    D.table(["Cell", "Dev: best", "Second", "Third", "Mean of top 3", "Worst of 16", "Grid ids (dev rank 1, 2, 3)", "Validation AUPRC of the three", "Chosen"],
            [g["cells"] + vmap[g["cells"][0]][1:] for g in gdv], [0.85, 0.6, 0.55, 0.55, 0.7, 0.7, 0.95, 1.1, 0.5],
            "B2 hyperparameter grid: mean per-fold AUPRC of the best configurations on development, and the choice among the 3 best on validation. The three candidates differ by at most 0.01 AUPRC on validation.",
            ["results/model_dev_read.md", "results/model_val_read.md"], small=True, align=["l", "r", "r", "r", "r", "r", "c", "c", "c"], bold_first_col=True)
    D.h(2, "Group ablation and the near-identical-behaviour mechanism check")
    fig("fig_rqa_ablation")
    D.bullets([
        "**OVERLAP is not the carrier** of the swap and bundle scores: without OVERLAP the swap AUC is 0.998 (all groups 0.999) and the bundle AUC 0.855 (all groups 0.871). The worry raised after the first development read did not hold.",
        "**Bundle:** SIZE carries the gain (only SIZE 0.855; without SIZE 0.783, level with AS0 0.778). Funder positives show the same near-identical-script profile, so this is not shown to be construction; the SIZE finding for bundle was not tested on validation.",
        "**Swap:** every group alone gives AUC at least 0.985: swap positives share one transaction, so ACT, SIZE, STYLE and TOD are contaminated by construction (X-27).",
        "**Funder and transfer** (labels with no shared-trade construction): the gain is spread over redundant groups; leave-one-group-out costs at most 0.03 AUC; TIMING, LEADLAG, SLOT and EARLY alone are weak (0.38 to 0.71).",
        "Not covered by the verify script: which feature columns each ablation variant used (only the saved scores are checked).",
    ])
    fig("fig_rqa_mechanism")
    am = N["rqa"]["ablation_mechanism"][0]
    D.table(["Signal", "Class", "Pairs", "Same median ln spend (abs P05 < 1e-9)", "Within 0.01 (abs P05 < 0.01)", "Same IQR of ln spend (abs P08 < 1e-9)", "Same activity (abs P01 < 1e-9)", "Hour-of-day cosine above 0.999 (P29)"], [r["cells"] for r in am["rows"]],
            [1.1, 0.8, 0.65, 0.85, 0.75, 0.8, 0.75, 0.8], "Near-identical behaviour by signal and class (development; counts only; no verify script).", ["results/ablation_mechanism.md"], small=True, align=["l", "l", "r", "r", "r", "r", "r", "r"])
    D.p("Full ablation tables for all ten cells, full and restricted, are in Appendix K.")

    # =========================================================================================== 9 artefacts, deviations
    D.h(1, "Artefacts, deviations, limitations and exposure")
    D.h(2, "Exposure of each window")
    D.p("No window may be described as untouched or blind unless the record says so. The table reproduces the research plan; documents that earlier said the validation window was untouched were wrong and were corrected (X-02).")
    D.table(["Window", "Looked at before the design was frozen", "Confirmatory H1", "RQ-a"], [r["cells"] for r in R["exposure"]], [0.95, 2.0, 1.45, 2.1],
            "Exposure of the windows: what has been looked at, so which results can be called confirmatory.", ["docs/RESEARCH_PLAN.md", "docs/DEVIATIONS.md"], small=True, bold_first_col=True)
    D.bullets([
        "**X-01 (7 to 9 Oct):** the validation window was inspected by exploratory tests before the H1 design was frozen: the old-H3 KOL-anchored test on development and validation (7 Oct, no support), the pseudo-pair and transfer tests (trained on development, scored on validation), the deny-list effect on validation and the validation seed-anchor counts. The validation H1 run is pre-registered and single-run but **not blind**.",
        "**X-28 (10 Oct):** the validation window picks one of the 3 best B2 configurations per cell; RQ-a validation results are hold-out reads with a 3-way selection, **not clean confirmation**.",
        "**Locked test:** never inspected for H1 before its single run (only counts, preparation and the deny-list); underpowered; never used for RQ-a. It is the only window left for a confirmatory RQ-a claim.",
        "**Development:** everything was looked at; 1,921 logged tests on 10 Oct; exploratory tests of 4 to 8 Oct predate the log (X-20).",
    ])
    D.h(2, "Deviations, errors and process lapses")
    D.p(f"The deviations log holds {K('count.deviations')} entries (X-01 to X-29). Types: P protocol change, E error found and corrected, L limitation or independence disclosure, R reporting rule, S process lapse. The compact table below lists every row; the full text (why, where recorded) is Appendix B.")
    tcount = {}
    for d in R["deviations"]:
        tcount[d["cells"][2]] = tcount.get(d["cells"][2], 0) + 1
    D.table(["#", "Date", "Type", "What", "Affects", "Seen results?"], [[d["cells"][0], d["cells"][1], d["cells"][2], d["cells"][3], d["cells"][5], d["cells"][6]] for d in R["deviations"]],
            [0.45, 0.7, 0.4, 2.55, 1.6, 0.8], "All deviations, corrections and disclosures (" + ", ".join(f"{v} of type {k}" for k, v in sorted(tcount.items())) + ").", ["docs/DEVIATIONS.md"], small=True, bold_first_col=True)
    D.p("**The process lapses (type S), stated plainly:** no hours log was kept, so the tempo check has no data and contributions cannot be reconstructed (X-19); early exploratory tests predate the exploration log, so their count is unknown (X-20); no test has been independently reviewed by Ninad, and his approval of decisions is recorded on Walker's word (X-21); narrative documents were not updated after each RQ-a task and described a stale state until Walker found it (X-29). **The errors (type E):** documents said the validation window was untouched (X-02); the first sweep statistic was biased (X-04); the size-balance diagnostic had the same bias (X-05); the first logged B0 run was not reproducible (X-14); the B0 summary was too generous (X-15).")
    D.h(2, "Threats to validity")
    D.table(["Threat", "What it is", "What is done, and what remains"], [
        ["Construct", "Positives are public-signal links, not same-owner pairs (proxy); negatives are co-traders (hard, but co-active by construction).", "Results are called recovery of signal-linked pairs, never owner accuracy; B0's finding that hard negatives make co-entry uninformative is reported. No ground truth exists."],
        ["Selection and survivorship", "KOL seeds come from boards dated Feb to Mar 2025 (hindsight selection, X-18); placebos are matched on activity, events and entry rank only.", "Stated; snapshot policy D23; earlier snapshots (W2-13) not yet collected."],
        ["Construction artefacts of the RQ-a evaluation", "Co-trade qualification (all negatives have a qualifying token); edge features inflated in A and B (X-26); swap positives share one transaction (X-27); development folds drop two thirds of the negatives (X-25); development read optimistic by grid selection.", "Symmetric exclusion and restricted evaluation; configuration C reported first; swap never a headline; differences compared, not levels. The negative-sampler question is an open decision."],
        ["Internal", "Residual size imbalance between seed anchors and placebos; the deficit is unexplained.", "Regression adjustment and crowd arm; diagnostics rule out timing and functional form; trade size and token type untested."],
        ["Statistical conclusion", "Exposure of the windows; multiplicity; power.", "One primary test per window; the development log count is the correction family; every null reports its MDE (development 1.125, validation 1.154, locked test 1.325); the locked test is underpowered. Bootstrap intervals are optimistic (anchors share tokens; positive pairs are dependent)."],
        ["External", "One data source, Dec 2024 to Mar 2025, Pump.fun tokens only, a bot-heavy linkable population, a regime shift at the end.", "No claim beyond that."],
        ["Reproducibility", "Thread-order effects were found and fixed (X-14); versions pinned and captured.", "The clean-checkout regeneration test is milestone M10 and has not been done."],
        ["Multiple analysts, one agent", "An AI agent writes much of the code and documents; known agent errors and lapses: X-02, X-04, X-05, X-14, X-15, X-29.", "Independent verify scripts and human decision records; the second-reader rule is tracked but not yet met (X-21)."],
        ["Ethics and licence", "Human-subjects determination (W2-17) and terms-of-use review of the leaderboard source (W2-10) are open.", "A negative finding would change data use; both are preconditions for a publishable paper (M6)."],
    ], [1.2, 2.5, 2.8], "Threats to validity and what is done about each.", ["docs/RESEARCH_PLAN.md", "docs/DEVIATIONS.md", "docs/ROADMAP.md"], small=True, bold_first_col=True)
    D.h(2, "What each result does not show")
    D.table(["Result", "What it does NOT show"], [
        ["H1 deficit on validation (C)", "Not a blind confirmation (X-01). Not a statement about coordination or about why KOL anchors have fewer recurrers (cause open). Not equivalence within 25%. Not \"wallets cannot be linked\". Stages 2, 3 and 2b were not run on confirmatory windows."],
        ["H1 on the locked test (C)", "Cannot support equivalence (MDE 1.325); grid-dependent; pool fit unstable; does not replace or upgrade the validation outcome."],
        ["H1 on development (E)", "Not evidence: the contrast was seen before the rules were fixed (X-09). The sweep and stage 2b share the same development placebo data, so they are two views of one window, not independent replications."],
        ["Stage 2b (E)", "Development only; not run on confirmatory windows; \"general early-buyer pool\" is a hypothesis."],
        ["Baselines A0, S0, AS0 (E)", "Not proof of common control; a proxy in a bot-heavy population; does not transfer to other wallets."],
        ["B0 (E)", "Its AUC is coverage, not co-entry; not a sample-size problem."],
        ["Pair features (P)", "No result about linkage; only sampled pairs are recomputed by the verify script; the PnL and edge tables rely on their own verify scripts."],
        ["B2 against AS0 (E)", "Nothing confirmatory; not owner identification; not a recovery rate of owners (the metric ranks pairs against hard negatives); swap is construction; A and B are inflated; validation is tuned on; the fitting is verified by determinism only; the model code has not been read by the second reader."],
        ["Group ablation (E)", "Development only; correlated groups (leave-one-out understates, one-only overstates); fixed hyperparameters; bundle SIZE finding not tested on validation; which columns each variant used is not verified."],
        ["Pseudo-pair tests (E)", "A proxy for same-wallet stability, not cross-wallet linking; older definitions and a stricter population (40+ tokens)."],
        ["Lookahead audit (A)", "Covers the edge builders on development and validation only; not the PnL table, the filters or the RQ-b scripts; not the data's own timestamps."],
    ], [1.9, 4.6], "What each result does not show.", ["docs/EXPERIMENT_REGISTER.md", "docs/H1_WORDING.md", "docs/RQA_WORDING.md", "docs/DEVIATIONS.md"], small=True, bold_first_col=True)

    # =========================================================================================== 10 verification
    D.h(1, "Verification and reproducibility")
    D.p("Rule: every new table or result has an independent verify script that recomputes it without the producing code; a verify script that cannot fail is not a verify script (each was shown to fail when its inputs were corrupted). The table states what each script checks and, as in its docstring, what it does not cover. **None of these scripts was run for this document** (the data is not in git); the statements below are those of the record.")
    D.h(2, "Verify scripts and their coverage")
    D.table(["Script", "Checks (independently of the producing code)", "Not covered (boundary)"], [
        ["`verify_pnl.py`", "Per-wallet PnL for sampled tokens recomputed in plain Python from raw JSONL; SOL conservation for every token; mark prices against each token's price history.", "Unsampled tokens cell by cell."],
        ["`verify_edges.py`", "Forward: pairs rebuilt from raw rows are in the edge table. Reverse: sampled edges are justified by a raw row or bundle; funder pairs recomputed exactly.", "The full bundle-reverse check exceeds 9 minutes and was skipped in the 9 Oct re-run."],
        ["`verify_denylist.py`", "Swap and transfer hub sets of the validation window recomputed from raw trade rows.", "Bundle hubs (need the bundle pickle); development and test windows."],
        ["`verify_pseudopair_inputs.py`", "Per-wallet token sets and first-buy times recomputed from the raw trade Parquet for a sample of validation wallets.", "The model and its scores."],
        ["`verify_pseudopair_transfer.py`", "Swap and transfer linked-pair counts among eligible validation wallets recomputed from raw rows.", "Funder and bundle labels; AUCs."],
        ["`verify_sweep.py` (dev, val, test)", "Eligibility recount; recurrence histogram and crowd event by event for sampled anchors; saved columns for all anchors; placebo cells with no tolerance; OLS fit of the adjusted statistic; every logged cell with an independent bootstrap and the recorded seed; the classification.", "Anchors that are not sampled trust the SQL histogram (covered by recounts and cell-level recomputation); the PnL table (own script); the design choices themselves."],
        ["`verify_placebo_diagnostics.py` (dev, val, test)", "Pool and seed eligibility; R(m) and crowd for sampled pool anchors; table 1, pool fits and balance rows; SE and MDE of every cell; draws of the primary cell regenerated; stability rows.", "Unsampled anchors trust the SQL histogram; the bootstrap false-positive rates of the null draws are not recomputed."],
        ["`verify_gap_diagnostics.py`", "Entry timing for sampled anchors; timing differences, pool fit, residual regression, predicted gap, timing-adjusted contrast, decile means, quadratic extension; every logged row.", "Unsampled anchors' timing; whether these are the right diagnostics."],
        ["`verify_specificity_2b.py`", "Eligibility, placebo cells, first-half recurrer counts and second-half before/after counts for samples; every logged cell with independent bootstrap intervals.", "Unsampled anchors."],
        ["`verify_b0_dev_read.py`", "B0 statistics of sampled pairs; eligibility; labels from raw sources; negatives' properties; primary-variant metrics; the coverage diagnostic.", "Only sampled pairs pair by pair; the 100:1 and sensitivity rows are not recomputed."],
        ["`verify_baselines_dev_read.py`", "Wallet profiles of sampled wallets; the standard deviations used by AS0; A0, S0, AS0 scores of sampled pairs; identity of the pair sets with the B0 read; primary 10:1 rows.", "The 100:1, sensitivity and paired-difference rows."],
        ["`verify_pair_features.py` (dev, val)", "P01 to P30 for 480 sampled pairs from PnL rows and raw trades (tolerance 1e-9); the leakage matrix; edge indicators, G05, G06; the qualifying-token rule. 0 mismatches; fails (2 checks) on a corrupted feature table.", "Pairs outside the sample; the PnL and edge tables themselves."],
        ["`verify_model_dev_read.py`", "Folds wallet-disjoint; leakage matrix; 24 logged cells recomputed with sklearn metrics (tolerance 1e-4), full and restricted; the grid log. Fails on corrupted scores and folds.", "**The fitting itself** (determinism by `--no-log` replay only); the feature values."],
        ["`verify_ablation_dev_read.py`", "All variants score the same pairs; `all` reproduces E-028 exactly; 356 logged fits recomputed with sklearn. Fails on corrupted scores.", "Which feature columns each variant used; the fitting."],
        ["`verify_model_val_read.py`", "The three configurations are the dev rank 1 to 3 and the chosen one is the best; 36 logged cells recomputed, the wallet-disjoint subset rebuilt from addresses; the locked-test window never appears in the log. Fails on a corrupted score column.", "The fitting; the validation feature values (own script)."],
        ["none", "`placebo_scaling.md`, `ablation_mechanism.md`, `feature_ablation.md` (reuses verified inputs), `early_entry_profile.md`, `null_power_check.md`, `kol_anchored_test.md`, `kol_overlap.md`, `signal_gate.md` (edge tables verified), `whale_case_studies.md`, `dataset_summary.md`.", "These result files have no dedicated verify script."],
    ], [1.6, 3.1, 1.8], "Verify scripts: what each does and does not cover.", ["scripts/ (docstrings of the verify_* scripts)", "results/README.md", "docs/EXPERIMENT_REGISTER.md"], small=True)
    D.h(2, "Negative controls, replays, seeds and guards")
    D.bullets([
        "**Negative controls:** every verify script was shown to fail on corrupted input; the lookahead audit has a peeking builder as positive control (it differs for every signal); the null contrast is a placebo-versus-placebo control of the H1 statistic; B0's null calibration is unit-tested (mean about 0, sd about 1 under random order); the docs-in-sync tests were shown to fail on a wrong next-decision number and an old status date; five unit tests with a planted copier pair check the pair features.",
        "**Replays:** `--no-log` replays must reproduce results bit for bit (sorted arrays, fixed tie-breaks, rounded scores where thread order matters). The first logged B0 run failed this and was fixed (X-14).",
        "**Seeds:** every random draw is seeded from the cell's name (CRC32); seeds are printed in the result files.",
        "**Guards:** confirmatory runs refuse without a go string, refuse a second logged run and refuse to overwrite; only Walker's explicit go in the session releases them. Neither confirmatory H1 run is to be rerun.",
    ])
    D.h(2, "Logs")
    fig("fig_logs")
    D.table(["Log file", "Window", "Rows", "First row (UTC)", "Last row (UTC)", "Producing scripts (rows)"],
            [[f"`results/{n}`", ", ".join(v["windows"]), f"{v['rows']:,}", v["first_utc"], v["last_utc"], "; ".join(f"{s} ({c})" for s, c in v["by_script"].items())] for n, v in N["logs"].items()],
            [1.55, 0.5, 0.45, 0.95, 0.95, 2.1], "The six test logs and their row counts (one row per test; never delete rows).", ["results/*_log.csv"], small=True, align=["l", "c", "r", "l", "l", "l"])
    D.h(2, "Provenance")
    pv = N["data"]["provenance_text"]
    g = lambda pat: re.search(pat, pv).group(1)
    D.table(["Item", "Value (from results/provenance.md)"], [
        ["Captured", g(r"Captured ([^\n]+?)\.") + " UTC"],
        ["Git state at capture", clean(g(r"- Git commit: ([^\n]+)")).replace("`", "")],
        ["Tags", clean(g(r"- Tags: ([^\n]+)")).replace("`", "")],
        ["Platform", g(r"- (Python [^\n]+)")],
        ["Packages", g(r"- Packages: ([^\n]+)")],
        ["Raw inputs (sizes only)", "; ".join(m.replace("`", "") for m in re.findall(r"^- (`(?:bundle|post_migration|pre_migration)[^\n]+)", pv, flags=re.M))],
        ["Randomness", g(r"## Randomness\n\n- ([^\n]+)").replace("`", "")],
    ], [1.5, 5.0], "Provenance snapshot: code state, software versions and raw inputs.", ["results/provenance.md", "requirements.lock.txt"], small=True, bold_first_col=True)
    D.table(["Derived table or file", "Bytes", "SHA-256 (first 12 hex digits; full value in the source file)"],
            [[m[0], m[1], m[2][:12] + "..."] for m in re.findall(r"- `([\w./]+)`: ([\d,]+) bytes, sha256 `([0-9a-f]+)`", pv)] +
            [["the private seed registry (hash only; the file stays out of git)", "n/a", re.search(r"kol_registry\.csv`: sha256 `([0-9a-f]+)`", pv).group(1)[:12] + "..."]],
            [3.3, 1.2, 2.0], "Checksums of the derived tables (git-ignored) and of the seed registry.", ["results/provenance.md"], small=True, align=["l", "r", "l"])
    D.note("The provenance file was captured at commit 81c6927 with uncommitted changes in the working tree, two commits before the commit this document reflects, and its list of logs omits the RQ-a validation log (Appendix G).")
    D.h(2, "Clean-checkout status")
    D.p("**Not yet tested.** Regenerating every reported number from a clean checkout on a second machine is milestone M10 (gate G-FREEZE, 20 Nov). The verify scripts read git-ignored intermediates that the producing scripts write; on a fresh machine the data must be rebuilt first. Ninad's onboarding on a second machine (task W1-02) is still open.")

    # =========================================================================================== 11 current state
    D.h(1, "Current state and next steps")
    D.h(2, "Done, in progress, to do")
    D.table(["State", "Items"], [
        ["Done and verified", "Data layer and audits (M0). H1 design frozen (M1). H1 stage 1 on validation and on the locked test, each run once (M2, M3). RQ-a baselines on development (M4). Pair-feature specification, features, B1 and B2 development read, group ablation, validation hold-out (part of M7). Documentation audit (D49)."],
        ["In progress", "M5 scientific-record infrastructure (due 12 Oct). M7 RQ-a models (due 1 Nov): left are floor sensitivity 1 / 3 / 5 / 10 and template filter on and off, the calibration check on a different bucket offset, failure analysis at group level, and a clean-checkout rerun of the feature and model scripts (task W2-36)."],
        ["Open", "M6 reviews and approvals (due 16 Oct): Ninad's reading of E-001 to E-029, the RQ-a code and the design documents (W2-30); human-subjects determination (W2-17); terms-of-use review (W2-10); G0 initials."],
        ["Not started", "M8 RQ-a confirmatory evaluation (due 8 Nov); M9 RQ-c simulation (due 15 Nov); M10 freeze (20 Nov); M11 paper, presentation, report (1 Dec / 15 Dec). The per-candidate null model (W2-03) is to be reconciled with the H1 design (Walker to decide)."],
        ["On hold / stretch", "Cause of the H1 deficit (optional, exploratory, labelled); WalletLM (H4); collector checks S1, S2, S3, E1; the fenced exploration agent (W2-21)."],
    ], [1.3, 5.2], "Current state on 10 Oct 2026.", ["docs/STATUS.md", "docs/ROADMAP.md", "docs/TASKS.md"], small=True, bold_first_col=True)
    D.h(2, "Open decisions for Walker, one by one")
    D.numbered([
        "**Open decision 4:** must B2 beat the best of A0, S0, AS0 (and not only the naive baseline) to count as using more than activity and size? Treated as yes since D41 (X-17); to be confirmed.",
        "**The Holm family:** nine primary cells (funder, transfer, bundle by A, B, C); swap never pooled.",
        "**The negative-sampler artefact (X-26):** should negatives be allowed to be linked by other signals, so that configurations A and B are not inflated?",
        "**Whether swap is reported (X-27):** contaminated in every behaviour group; labelled case only.",
        "**How the paper frames positives:** a proxy for common control in a bot-heavy population.",
        "**How to describe the H1 deficit in the report** (unexplained; `docs/H1_WORDING.md`), and whether to examine its cause (the anchor's own trade size, token type) as a labelled exploratory follow-up.",
        "**The null-model task W2-03:** reconcile with what H1 stage 1 now does (the matched-placebo design replaced a per-candidate permutation null for stage 1).",
        "**How AI prompts are archived** for the course AI-use disclosure (W2-32), before the session transcripts rotate.",
        "**With Ninad:** G0 initials, the weekly sync slot, how Ninad gets the KOL seed files (W1-09).",
    ])
    D.h(2, "Review status (Ninad)")
    D.p("Per Walker, Ninad approved the H1 decisions (D31); this is not independently documented by him. The review requested in `docs/NINAD_REVIEW_REQUEST.md` (bins and matching, halves design, pooled before-share) is recorded as done on Walker's word. **Still pending from Ninad:** reviews of the deny-list, the template filter and the ablation script; the experiment register E-001 to E-029 and the RQ-a code (`eval/pairfeatures.py`, `eval/heldout.py`, `baselines/b1.py`, `b2.py`); G0 initials; onboarding on a second machine. The `reviewed by` field is pending for every register entry (X-21).")
    D.h(2, "Open tasks")
    D.table(["ID", "Task", "Owner", "Due", "Status"], [[t["cells"][0], t["cells"][1], t["cells"][2], t["cells"][4], t["cells"][6]] for t in R["tasks"]
                                                 if not t["cells"][6].lower().startswith(("done", "approved"))],
            [0.55, 2.75, 0.6, 0.75, 1.85], "Tasks on the board that are not done (text of the task board).", ["docs/TASKS.md"], small=True, bold_first_col=True)
    D.h(2, "Schedule to the presentation and the report")
    D.table(["Date", "What"], [
        ["12 Oct", "M5 record infrastructure due"], ["16 Oct", "M6 reviews and approvals due (second reader, ethics determination, terms of use)"],
        ["1 Nov", "M7 RQ-a models due (sensitivity, calibration, failure analysis)"], ["8 Nov", "M8 RQ-a confirmatory evaluation due (protocol tagged first; locked test once)"],
        ["15 Nov", "M9 RQ-c simulation due"], ["20 Nov", "Code freeze; M10: every reported number regenerates from a clean checkout (gate G-FREEZE)"],
        ["1 Dec", "Presentation"], ["15 Dec", "Final report"],
    ], [1.2, 5.3], "Schedule from the roadmap.", ["docs/ROADMAP.md", "docs/STATUS.md"], bold_first_col=True)
    D.h(2, "Risks and what would change the plan")
    D.bullets([
        "**B2 does not beat AS0 at the confirmatory step:** the RQ-a contribution becomes the strong baseline and the held-out analysis; M8 still runs. (On development and validation it does beat AS0 so far, exploratorily.)",
        "**Ethics or terms-of-use finding:** pause data collection beyond MELT; use the existing archived snapshots only with a stated limitation.",
        "**Schedule slips:** cut stretch work first, then RQ-c scope; never the record or the H1 reporting.",
        "**Locked-test power for small tiers** (swap is a labelled case); **optimism from tuning** (the locked test is the only untouched RQ-a window).",
        "**Second reader's availability** (M6); **no hours log**, so the tempo check that decides cuts cannot be made.",
    ])

    # =========================================================================================== 12 claim map
    D.section(landscape=True)
    D.h(1, "Claim-to-evidence map")
    D.p("The paper is written from the record. A claim without an entry here, or whose entries are not finished, does not go in the paper (`docs/PAPER_OUTLINE.md`, status 10 Oct).")
    D.table(["#", "Claim", "Evidence (register)", "Class", "Caveat that must be stated"], [c["cells"] for c in R["claims"]], [0.6, 3.5, 1.3, 1.1, 2.5],
            "Claim-to-evidence map.", ["docs/PAPER_OUTLINE.md"], small=True, bold_first_col=True)

    # =========================================================================================== appendices
    D.h(1, "Appendix A. Experiment register", style="Appendix Heading")
    D.p(f"All {K('count.experiments')} experiments, E-001 to E-029, as a compact table. The key result is the Result field of the register (shortened after about 650 characters where marked); numbers are those the register copied from the named result files. Review status: pending for every entry (X-21).")
    def short(t, n=650):
        t = re.sub(r"\s+", " ", t)
        return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " [... continued in the register]"
    D.table(["ID", "Date", "Question", "Class", "Window", "Status", "Key result", "Files"],
            [[e["id"], e["date"], short(e["question"] or e["title"], 330), e["class"], e["window"], e["status"], short(e["result"]), short(e["files"], 200)] for e in R["experiments"]],
            [0.5, 0.5, 1.9, 0.4, 0.6, 0.6, 3.3, 1.2], "Experiment register (compact).", ["docs/EXPERIMENT_REGISTER.md"], small=True, bold_first_col=True)

    D.h(1, "Appendix B. Deviations (full)", style="Appendix Heading")
    D.table(["#", "Date", "Type", "What", "Why", "Affects", "Seen results?", "Where recorded"], [d["cells"] for d in R["deviations"]],
            [0.45, 0.6, 0.35, 2.6, 1.5, 1.75, 0.75, 1.0], "Deviations, corrections and disclosures log, full text.", ["docs/DEVIATIONS.md"], small=True, bold_first_col=True)

    D.h(1, "Appendix C. Decisions (full)", style="Appendix Heading")
    pv2 = R["decisions_plan_v2"]
    if pv2["rows"]:
        D.table(["#", "Decision", "Status in plan v2", "Hard to reverse?"], [[r["id"], r["decision"], r["status"], r["hard_to_reverse"]] for r in pv2["rows"]], [0.5, 5.2, 1.8, 1.5],
                "Decisions D1 to D11 (plan v2, 2 Oct 2026). Several were later superseded: D5 by D14 (compute), the floor-first idea of D9 by D22.", ["docs/plan-documents/Transparency_Shadow_Detailed_Plan_v2.docx"], small=True, bold_first_col=True)
    D.table(["#", "Decision", "Date"], [d["cells"] for d in R["decisions"] if d["cells"][2]], [0.5, 7.8, 0.7],
            "Decisions D12 to D49 (decisions added since plan v2). Go strings are masked.", ["docs/PHASES.md"], small=True, bold_first_col=True)
    D.section(landscape=False)

    D.h(1, "Appendix D. Results-file index", style="Appendix Heading")
    D.p("Every file of `results/` as indexed in `results/README.md` (the index text is reproduced; where it is stale, see Appendix G).")
    rows = []
    for tb in R["results_index"]:
        for r in tb["rows"]:
            c = r["cells"]
            if len(c) == 6:
                rows.append([c[0], c[1], c[2], c[3], c[4], c[5]])
            else:
                rows.append([c[0], c[1], "full data" if "validation" in c[0] or "dataset" in c[0] else "dev, val", c[2], c[3], "n/a"])
    D.table(["File", "Produced by", "Window", "Status", "What it holds", "Verified by"], rows, [1.2, 1.0, 0.6, 0.45, 2.35, 0.9], "Index of result files.", ["results/README.md"], small=True, link_files=False)

    D.h(1, "Appendix E. Glossary", style="Appendix Heading")
    D.table(["Term", "Meaning in this project"], [
        ["Anchor", "A seed (KOL) wallet with at least 20 tokens first bought in the window, at least e events and crowd above 0. A placebo anchor is an ordinary wallet with the same eligibility, matched on tokens, events and entry rank (crowd as a robustness arm)."],
        ["Event", "(anchor, token) where the anchor first bought, was not the first buyer and spent at least 1 SOL."],
        ["Recurrer", "A candidate wallet that entered the token strictly before the anchor on at least m of its events."],
        ["Crowd", "Mean number of earlier buyers per event."],
        ["Size-adjusted residual", "The primary H1 statistic: log(recurrers + 0.5) minus its value predicted from the anchor's events and crowd by a regression fitted on non-seed anchors of the same window; a seed anchor's residual is compared with its placebos'. 0 = no difference at equal size; negative = fewer recurrers."],
        ["Class", "Excess, deficit, equivalent within 25%, or inconclusive (on the locked test: no difference detected, not powered for equivalence)."],
        ["Tier", "Strong, partial or none; robust = all 18 grid cells in one class; otherwise grid-dependent."],
        ["MDE", "Minimum detectable effect from the placebo-versus-placebo null contrast (80% power, 5% two-sided), as a ratio; equivalence claims need it to be at most 1.25."],
        ["Delta", "The declared equivalence margin, log 1.25 (conventional)."],
        ["rho_min", "The smallest ratio margin such that the 95% interval lies inside (-log rho, +log rho)."],
        ["Events arm, crowd arm, loose arm", "Matching on tokens x events x entry rank (primary); the same plus a crowd quintile (robustness); tokens decile only (sensitivity)."],
        ["KOL, seed wallet", "A wallet that a public leaderboard labels as an influencer's; an unverified third-party claim; appears only as a pseudonymous id."],
        ["Signal", "Funder (same non-exchange first signer), transfer (same token-transfer row), bundle (same MELT bundle), swap (same multi-wallet swap row)."],
        ["Positive (signal-linked pair)", "A wallet pair with an edge of a signal: a proxy for common control, not a proven same-owner pair."],
        ["Hard negative", "A co-trader pair: both wallets first bought the same token within the same 30-second bucket and are linked by no signal."],
        ["Qualifying token", "For a pair, the earliest shared token with entry times within 30 s; excluded for every pair before shared-token features are computed."],
        ["Restricted evaluation", "Positives that also co-trade within 30 s against all negatives: the symmetric comparison."],
        ["Wallet-disjoint", "Validation pairs with neither wallet among the cell's development training wallets."],
        ["Configuration A / B / C", "A: leave-one-signal-out. B: leave-tier-out. C: behaviour only (no edge feature); the clean behavioural read."],
        ["Naive, B0, A0, S0, AS0", "Shared-token count; early-buyer co-occurrence z against a permutation null; activity similarity; size similarity; both (standardised distance). All label-free."],
        ["B1, B2", "Graph heuristic on allowed edge signals; histogram gradient boosting on pair features."],
        ["Feature groups", "ACT, SIZE, STYLE, OVERLAP, TIMING, LEADLAG, SLOT, EARLY, TOD (behaviour) and EDGE (G01 to G06)."],
        ["Deny-list", "Exchange accounts and hubs (accounts paired with more than 100 distinct wallets in a window's swap, transfer or bundle edges)."],
        ["Template filter", "Flags the wallets whose style is shared by many unrelated wallets (v2: densest 10%)."],
        ["Exploration log", "One row per test on the development window; its count is the correction family."],
        ["Go string", "A fixed string a guarded script requires before a confirmatory run; a safeguard against accidents, not a secret."],
        ["E-nnn, X-nn, D-nn, M-n, W-nn", "Experiment, deviation, decision, milestone and task identifiers."],
    ], [1.7, 4.8], "Glossary.", ["docs/STATUS.md section 7", "docs/METHODS_AND_STATISTICS.md", "docs/PAIR_FEATURES_SPEC.md"], small=True, bold_first_col=True)

    D.h(1, "Appendix F. Figure and table source list", style="Appendix Heading")
    D.p("Every figure and table with the repository file(s) it was built from. All of them are generated from `docs/technical_document/numbers.json`, which `extract_numbers.py` reads from these files.")
    src_rows = [[f"{k} {n}", c if len(c) < 110 else c[:107].rsplit(" ", 1)[0] + " ...", "; ".join(s)] for k, n, c, s in D.sources]
    D.table(["Item", "Caption (shortened)", "Built from"], src_rows + [["Table (this one)", "Figure and table source list", "generated by build.py"]], [0.75, 3.0, 2.75],
            "Figure and table source list.", ["docs/technical_document/numbers.json"], small=True)

    D.h(1, "Appendix G. Discrepancies found", style="Appendix Heading")
    D.p("Disagreements between documents, or between a document and a generated result file, found while building this document. Rule applied: the generated results file (`results/`) wins over a prose document; nothing was chosen silently. None of them changes a headline number.")
    D.table(["#", "Where", "Discrepancy", "What this document uses"], DISCREPANCIES, [0.3, 1.55, 3.05, 1.6], "Discrepancies between documents and results.", ["see the Where column"], small=True)

    D.h(1, "Appendix H. Gaps", style="Appendix Heading")
    D.p("What could not be read, run or verified for this document.")
    D.bullets(GAPS)

    D.h(1, "Appendix I. Reading guide", style="Appendix Heading")
    D.table(["If you have", "Read"], [
        ["10 minutes", "Section 1 (executive summary and milestone dashboard), the figure of the H1 primary cell in section 7.1, the figure of B2 against the baseline in section 8.4, and the exposure table in section 9.1."],
        ["30 minutes", "Add section 6 (phases, gates, timeline), section 9 (deviations, threats, what each result does not show) and section 11 (state, open decisions, schedule)."],
        ["To continue the work", "`CLAUDE.md`, then `docs/STATUS.md`, `docs/TASKS.md`, the latest ledger entries; section 11 here; Appendix G before trusting a narrative document."],
        ["To check a number", "Appendix F gives the source file of every figure and table; `numbers.json` gives the file and line of each value; section 10 says which verify script covers it and what that script does not cover."],
        ["To write the paper", "Section 12 (claim-to-evidence map), the wording rules quoted in sections 7 and 8, section 5 (methods), Appendix B (deviations)."],
        ["To review the design", "Section 5, `docs/PREREGISTRATION.md`, the two run protocols, `docs/PAIR_FEATURES_SPEC.md`."],
    ], [1.5, 5.0], "Reading guide.", [], bold_first_col=True)

    D.h(1, "Appendix J. Ledger entries", style="Appendix Heading")
    D.p(f"The {len(R['ledger'])} append-only handoff entries, oldest first (local time).")
    D.table(["When", "Title", "Task", "Who"], [[l["when"], l["title"], l["task"], l["who"]] for l in R["ledger"]], [1.05, 3.4, 1.05, 1.0],
            "Ledger entries.", ["docs/ledger/entries/"], small=True)

    D.section(landscape=True)
    D.h(1, "Appendix K. Group ablation, all cells", style="Appendix Heading")
    D.p("AUC and AUPRC of every ablation variant for the twelve cell-by-signal rows (E-029; development; exploratory; out of fold). Blank = the group is not present in the cell (removed by the leakage matrix, or no edge features in configuration C and in B for bundle). Cells A and B include edge features inflated by the sampler (X-26); swap is construction (X-27).")
    ab = N["rqa"]["ablation"]
    cols = []
    for a in ab:
        key_ = (a["cell"], a["signal"])
        if a["evaluation"] == "full" and key_ not in cols:
            cols.append(key_)
    variants = []
    for a in ab:
        if a["variant"] not in variants:
            variants.append(a["variant"])
    order = [v for v in variants if v.startswith("baseline")] + ["all"] + [v for v in variants if v.startswith("without")] + [v for v in variants if v.startswith("only")]
    for ev in ("full", "restricted"):
        idx = {(a["cell"], a["signal"], a["variant"]): a for a in ab if a["evaluation"] == ev}
        rows = [[v] + [(f"{idx[(c, s, v)]['auc']} ({idx[(c, s, v)]['auprc']})" if (c, s, v) in idx else "") for c, s in cols] for v in order]
        D.table(["Variant"] + [f"{c} on {s}" if c.startswith("B:tier1") else c for c, s in cols], rows, [1.08] + [0.66] * 12,
                f"Group ablation, {ev} evaluation: AUC (AUPRC) per variant and cell.", ["results/ablation_dev_read.md"], small=True, bold_first_col=True)

    D.header_footer(f"Solana wallet linkability: umbrella technical document  |  commit {META['commit_short']}  |  record as of {STATUS_DATE}; not a peer-reviewed result")
    D.fill_lists(pages)
    # ask Word to refresh the TOC fields and page numbers when the file is opened
    st = D.d.settings.element
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true")
    from tdlib import insert_before
    insert_before(st, uf, ["hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr", "attachedSchema", "themeFontLang", "clrSchemeMapping",
                           "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType", "schemaLibrary",
                           "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator"])
    zm = st.find(qn("w:zoom"))
    if zm is not None and zm.get(qn("w:percent")) is None:
        zm.set(qn("w:percent"), "100")
    D.save(OUT)
    return D


DISCREPANCIES = [
    ["1", "`docs/STATUS.md` section 0 vs `docs/DEVIATIONS.md`", "STATUS section 0 says the deviations run X-01 to X-28; the log has 29 rows (X-29, which STATUS section 2 item 15 does mention).", "29 deviations (the log)."],
    ["2", "`docs/STATUS.md` section 9 vs `docs/PHASES.md`", "STATUS section 9 says decisions D1 to D48; PHASES has D49. PHASES itself holds D12 to D49 only; D1 to D11 are in the Word plan v2.", "D1 to D49; latest D49."],
    ["3", "`docs/PHASES.md`", "After D49 there is a stray row \"D45 (next decision goes here)\", a duplicate of an existing number; `CLAUDE.md` says the next decision is D50.", "The stray row is ignored."],
    ["4", "`docs/PHASES.md` phase table", "Its status column is dated 9 Oct and is stale (for example \"B0 not started\", \"locked-test run protocol drafted, not run\", \"held-out protocol and baselines not started\").", "STATUS, ROADMAP and the register."],
    ["5", "`README.md` (repository root)", "\"Where we are (9 Oct 2026)\" still says RQ-a has exploratory proxy results only and that its baselines and held-out protocol are still to do; the layout lists built modules as planned; a later section is headed \"Status (as of 7 Oct 2026)\".", "STATUS and the register."],
    ["6", "Test counts", "README says 26 tests, the team brief 66, STATUS 87 (\"81 plus the six documentation-consistency tests\"). A static count of test functions in `tests/` gives 85; parametrised tests may account for the difference. pytest was not run for this document.", "\"85 test functions (static count)\"; 87 is quoted only as the record's statement."],
    ["7", "`docs/TEAM_BRIEF.pdf`", "States the position of 9 Oct, end of day (B1, B2 not started; 66 tests). Known and tracked as task W2-38.", "Not used as a source."],
    ["8", "`results/README.md`", "Says the exploration log holds 1,335 rows \"after the baselines read\"; the file has 1,921 rows. It gives the development false-positive rate as 4% to 9%; the adjusted statistic in the declared grid of `results/placebo_diagnostics.md` shows 3% to 9% (the per-slot statistic 4% to 8%).", "1,921; 3% to 9% as in the result file (2% to 10% across the three windows)."],
    ["9", "`docs/ROADMAP.md` M7, `docs/TASKS.md` W2-35", "Name `eval/metrics.py` among the files of the RQ-a work; the file does not exist (`CLAUDE.md`: metrics live in `eval/pairsets.py`).", "The code as it is in the repository."],
    ["10", "`docs/EXPERIMENT_REGISTER.md` E-028", "The index says \"step 1 and 2b done\"; the record body still says \"Status: running 9 Oct\" and \"Step 2b ... opened 10 Oct, running\", and its Method field says `scripts/pair_features_dev_read.py` is \"to be written\" although it exists.", "Step 1 and step 2b done."],
    ["11", "`docs/PLAN_v3.md` section 4", "Gives the locked test as 14 Feb to 1 Mar; `eval/splits.py` ends it on 2 Mar (exclusive); `results/dataset_summary.md` prints the last day inclusive (1 Mar). A difference of convention, not of data.", "14 Feb to 2 Mar 2025 (end exclusive), as in the code."],
    ["12", "Seed-anchor counts", "71 / 84 / 50 (20+ tokens and 5+ events; `results/dataset_summary.md`, pre-registration) and 70 / 83 / 49 (eligible at e = 15 with crowd above 0; the run files) both appear in documents without always saying which definition is meant.", "Both, each with its definition."],
    ["13", "Development MDE", "1.125 in the result file (adjusted statistic); \"1.13\" in the STATUS table (rounded); \"1.14 (grid max 1.16)\" in the LEDGER snapshot, which is the per-slot statistic before Amendment A (1.141 and 1.163).", "1.125."],
    ["14", "`results/b0_dev_read.md` vs `results/baselines_dev_read.md`", "The same B0 and naive-count cells carry different bootstrap intervals in the two generated files (for example funder B0 0.610 (0.564, 0.645) against 0.610 (0.566, 0.653)); the point estimates are identical. Two separate bootstrap runs.", "The baselines table uses `baselines_dev_read.md`; the register quotes `b0_dev_read.md`. Neither is altered."],
    ["15", "`results/provenance.md`", "Captured at commit 81c6927 with uncommitted changes, two commits before 117acf5; its Logs section lists five logs and omits `rqa_validation_log.csv` (84 rows).", "Row counts are read from the CSV files themselves."],
    ["16", "Decision numbers D1 to D3", "The ledger entry of 9 Oct 12:00, `docs/EVAL_SPEC.md` 8.3a and task W2-13 use \"D1\", \"D2\", \"D3\" for open decisions of the proposal review; plan v2 uses the same numbers for different, earlier decisions.", "Plan v2's numbering in Appendix C; the proposal-review items are described in words."],
    ["17", "`docs/WORKING_AGREEMENT.md`", "Says the next decision is D24 and that hours are logged in `docs/PHASES.md`; both are stale (latest decision D49; the hours log is `docs/HOURS_LOG.md` and is empty).", "PHASES and HOURS_LOG."],
    ["18", "`docs/EVAL_SPEC.md` section 9", "Says of the exploratory proxy tests that the locked test has not been touched; true for those tests, but the sentence predates the H1 locked-test run of 9 Oct.", "The exposure table of the research plan."],
    ["19", "Bootstrap repetitions", "`docs/PREREGISTRATION.md` \"Fixed parameters\" and `docs/EVAL_SPEC.md` section 7 say 1,000 repetitions; the H1 runs use 2,000 (pre-run rule 5), the RQ-a model comparisons 200 and the proxy ablation 60.", "The value stated in each result file or method section."],
    ["20", "Proposal submission status", "`docs/STATUS.md` says the 3-page proposal is complete and not to be touched and task W2-18 is Done; `docs/LEDGER.md` and `docs/proposal/README.md` say it was sent to Ninad, is not yet submitted, and measures 4 pages at 12 pt.", "Not resolved here; for Walker to state."],
    ["21", "\"About 17%\" and \"about 18% fewer\"", "These percentages are the documents' own conversion of the log-ratios -0.181 and -0.193; they are not printed in a result file.", "Quoted only inside the fixed wording; the log-ratios are the reported numbers."],
    ["22", "`docs/EXPERIMENT_REGISTER.md` E-004", "Names `scripts/kol_import`; the module is `src/wallet_linking/seeds/kol_import.py`.", "The module path."],
    ["23", "`docs/PREREGISTRATION.md` (validation outcome paragraph)", "Says the 18 events-arm and crowd-arm cells of the validation grid range from -0.116 to -0.254; in `results/validation_run.md` they run from -0.088 (crowd arm, e = 20, m = 4) to -0.254.", "The cells of the result file."],
]

GAPS = [
    "**Data and seed lists are not in git** (by design), so no producing script, replay or verify script was run. Every statement that a verify script passes is the record's statement, not something re-checked here.",
    "**pytest was not run**, so the count of 87 passing tests is not confirmed (static count: 85 test functions in 19 files).",
    "**The local clone on Walker's machine was not reachable** from the session that built this document (the linked computer did not hold the folder); the document was generated from GitHub at the commit on the title page and saved in a working copy of that commit. It has to be copied into Walker's working copy.",
    "**Microsoft Word was not available**; layout was checked by rendering with LibreOffice. Pagination in Word can differ slightly; Word refreshes the table of contents and page numbers when the file is opened.",
    "**Read in full:** `CLAUDE.md`, STATUS, RESEARCH_PLAN, ROADMAP, EXPERIMENT_REGISTER, DEVIATIONS, PHASES, PREREGISTRATION, EVAL_SPEC, METHODS_AND_STATISTICS, PAIR_FEATURES_SPEC, H1_WORDING, RQA_WORDING, both run protocols, PAPER_OUTLINE, TASKS, LEDGER, DATA_NOTES, DATA_SOURCES, PRIOR_WORK, RECORD_KEEPING_STANDARD, PLAN_v3, KOL_SEEDS, CONTRIBUTIONS, HOURS_LOG, NINAD_REVIEW_REQUEST, the proposal README, `results/README.md` and every result file it lists except as noted below.",
    "**Read in part only:** the 49 ledger entries (all headers; the bodies of the two audit entries and the proposal-review entry); `docs/LIVE_ARCHITECTURE.md` (outline), `docs/WORKING_AGREEMENT.md` and the root README (most); `docs/TEAM_BRIEF.pdf` (text); the 3-page proposal (first page); plan v2 (decisions log only, through pandoc); `results/whale_case_studies.md` and the per-wallet table of `results/kol_overlap.md` (skimmed; deliberately not reproduced). **Not read:** `docs/GETTING_STARTED.md`, `docs/ONLINE_RESOURCES.md`, the detailed proposal v7, project overview v1 and the archived plan v1.",
    "**Code:** module and script docstrings were read; the code bodies were not reviewed, so the architecture description rests on the docstrings, the repository map and the file list.",
    "**The 1,921 development log rows** were counted and grouped by script; individual rows were not audited against result files.",
    "**Hours and effort** cannot be reported: the hours log is empty (X-19).",
    "**D1 to D11** are read from the Word plan v2 with pandoc at build time; if pandoc is missing the table is omitted.",
    "**Dates of the forward plan** are due dates only; the roadmap gives no start dates, so no true Gantt bars could be drawn.",
]


def find_pages(pdf, D):
    """Page of every heading and caption in the rendered PDF (searching forward, skipping the generated lists)."""
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    pgs = [re.sub(r"[ \t]+", " ", p) for p in txt.split("\f")]
    norm = lambda s: re.sub(r"\s+", " ", s).strip()
    pages, ptr = {}, 0
    first = next((i for i, p in enumerate(pgs) if re.search(r"^\s*1 Executive summary\s*$", p, flags=re.M)), 0)
    ptr = first
    for h in D.headings:
        if not h.get("toc", True):
            continue
        want = norm((h["num"] + " " if h["num"] else "") + h["text"])[:60]
        for i in range(ptr, len(pgs)):
            if any(norm(ln).startswith(want) and "...." not in ln for ln in pgs[i].splitlines()):
                pages[h["bm"]] = i + 1; ptr = i
                break
    for kind in ("Figure", "Table"):
        ptr = first
        for c in D.captions:
            if c["kind"] != kind:
                continue
            want = f"{kind} {c['n']}. "
            for i in range(ptr, len(pgs)):
                if any(norm(ln).startswith(want) and "...." not in ln for ln in pgs[i].splitlines()):
                    pages[c["bm"]] = i + 1; ptr = i
                    break
    return pages, len(pgs)


def to_pdf():
    if not shutil.which("soffice"):
        return None
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(HERE), str(OUT)], capture_output=True, text=True, timeout=600)
    pdf = OUT.with_suffix(".pdf")
    return pdf if pdf.exists() else None


if __name__ == "__main__":
    D = build({})
    pdf = to_pdf()
    if pdf:
        pages, n = find_pages(pdf, D)
        D = build(pages)
        pdf = to_pdf()
        pages2, n2 = find_pages(pdf, D)
        pi = re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout)
        n2 = int(pi.group(1)) if pi else n2 - 1
        missing = [h["text"] for h in D.headings if h.get("toc", True) and h["bm"] not in pages2]
        print(f"written {OUT.name}: {n2} pages, {D.n_fig} figures, {D.n_tab} tables; headings without a page: {len(missing)}; page map stable: {pages == pages2}")
    else:
        print(f"written {OUT.name}: {D.n_fig} figures, {D.n_tab} tables (LibreOffice not found: no PDF, TOC page numbers are filled by Word)")
    (HERE / "build_info.json").write_text(json.dumps({"figures": D.n_fig, "tables": D.n_tab, "pages": n2 if pdf else None, "commit": META["commit_short"],
                                                      "sources": D.sources, "headings": [h["text"] for h in D.headings], "heading_numbers": [h["num"] for h in D.headings if h["num"]]}, indent=1), encoding="utf-8")
