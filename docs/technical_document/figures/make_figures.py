"""Step 2 of the technical-document build: draw every figure from numbers.json.

No number is typed here: chart data come from numbers.json (written by extract_numbers.py from the repository
files) and each figure records the source files it was built from in figures/manifest.json. Diagram sources
(Graphviz .dot) are written to figures/src/ and rendered with `dot`. No randomness is used.

Usage (from the repository root):  python docs/technical_document/figures/make_figures.py
"""
import datetime as dt
import json
import re
import subprocess
from collections import Counter, OrderedDict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D

FIG = Path(__file__).resolve().parent
SRC = FIG / "src"
SRC.mkdir(exist_ok=True)
N = json.loads((FIG.parent / "numbers.json").read_text(encoding="utf-8"))
MANIFEST = OrderedDict()

# palette: readable in grayscale (distinct lightness) and always paired with a marker, hatch or label
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8a86", "#d9d8d2"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
DARKBLUE, LIGHTBLUE, PALE = "#123f7a", "#a9c9ef", "#f1f0ec"
WIN = OrderedDict([("dev", ("Development", MUTED, "o")), ("val", ("Validation", BLUE, "s")), ("test", ("Locked test", ORANGE, "D"))])
SEQ = LinearSegmentedColormap.from_list("seq", ["#ffffff", "#cfe0f5", "#7fb0e8", BLUE, DARKBLUE])
plt.rcParams.update({
    "font.family": ["Carlito", "DejaVu Sans"], "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.labelsize": 9, "axes.edgecolor": MUTED, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "axes.labelcolor": INK2,
    "legend.frameon": False, "legend.fontsize": 8.5, "figure.dpi": 100, "savefig.dpi": 200, "hatch.linewidth": 0.6,
    "axes.grid": False, "text.color": INK,
})
W = 6.5   # portrait text width in inches
WL = 9.0  # landscape text width


def fnum(x):
    return float(str(x).replace(",", "").replace("+", "").replace("%", ""))


def save(fig, name, caption, sources, alt, landscape=False, width=None):
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", facecolor="white")
    fig.savefig(FIG / f"{name}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    MANIFEST[name] = {"file": f"figures/{name}.png", "caption": caption, "sources": sources, "alt": alt, "landscape": landscape,
                      "width_in": width or (WL if landscape else W), "kind": "chart", "generator": "figures/make_figures.py"}


def dot(name, source, caption, sources, alt, landscape=False, width=None):
    (SRC / f"{name}.dot").write_text(source, encoding="utf-8")
    for fmt, extra in (("png", ["-Gdpi=200"]), ("svg", [])):
        subprocess.run(["dot", f"-T{fmt}", *extra, str(SRC / f"{name}.dot"), "-o", str(FIG / f"{name}.{fmt}")], check=True)
    MANIFEST[name] = {"file": f"figures/{name}.png", "caption": caption, "sources": sources, "alt": alt, "landscape": landscape,
                      "width_in": width or (WL if landscape else W), "kind": "diagram", "generator": f"figures/src/{name}.dot (written by make_figures.py)"}


def hgrid(ax, axis="x"):
    ax.grid(True, axis=axis, color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)


def h1cell(w, e, arm, m, stat="adjusted"):
    return next(c for c in N["h1"][w]["cells"] if (c["e"], c["arm"], c["m"], c["statistic"]) == (e, arm, m, stat))


def key(kid):
    return next(k for k in N["key"] if k["id"] == kid)


DOTHEAD = ('graph [fontname="Helvetica", fontsize=11, nodesep=0.22, ranksep=0.32, bgcolor="white", pad=0.1];\n'
           'node [fontname="Helvetica", fontsize=10, shape=box, style="rounded,filled", fillcolor="#f1f0ec", color="#52514e", penwidth=0.8, margin="0.10,0.06"];\n'
           'edge [fontname="Helvetica", fontsize=9, color="#52514e", arrowsize=0.7, penwidth=0.8];\n')


# ============================================================================================ diagrams
def d_pipeline():
    ds = {r["cells"][0]: r["cells"][1] for r in N["data"]["dataset_summary"][0]["rows"]}
    lg = N["logs"]
    s = "digraph G {\nrankdir=TB; newrank=true;\n" + DOTHEAD + f'''
subgraph cluster_data {{ label="Data layer (the data and the private seed folder are not in git)"; style="rounded"; color="#8a8a86"; fontname="Helvetica"; fontsize=10;
  raw [label="MELT raw JSONL\\nlaunch phase + first hour after migration"];
  pq [label="Parquet (ingest/to_parquet.py)\\n{ds['Launch-phase trades']} + {ds['First-hour-after-migration trades']} rows"];
  pnl [label="PnL and entry-order table\\n(parse/pnl.py; verify_pnl.py)"];
  edges [label="Edge tables, point in time\\nfunder, bundle, swap, transfer\\n(signals/edges.py; verify_edges.py)"];
  filt [label="Deny-list and template filter\\n(parse/denylist.py, parse/templates.py)"];
  seeds [label="KOL seed registry (git-ignored private folder)\\npseudonymised KOL_nnn (seeds/)", fillcolor="#ffffff", style="rounded,filled,dashed"];
  raw -> pq; pq -> pnl; pq -> edges; edges -> filt;
}}
win [label="Evaluation windows (eval/splits.py)\\ndevelopment | validation | locked test\\nlookahead audit, gate G1 (eval/lookahead_audit.py)", fillcolor="#cfe0f5"];
pnl -> win; filt -> win; seeds -> win;
subgraph cluster_h1 {{ label="H1 branch (RQ-b)"; style="rounded"; color="#8a8a86"; fontname="Helvetica"; fontsize=10;
  pd [label="placebo_diagnostics.py\\nparameters, null contrast, MDE\\n(placebo-only)"];
  ts [label="threshold_sweep.py\\nstage 1 on the declared grid\\n--window val / test: guarded, run once"];
  dg [label="gap_diagnostics.py, specificity_2b.py\\n(development only, exploratory)"];
  pd -> ts; ts -> dg;
}}
subgraph cluster_rqa {{ label="RQ-a branch"; style="rounded"; color="#8a8a86"; fontname="Helvetica"; fontsize=10;
  ps [label="eval/pairsets.py\\npositives (signal-linked), hard co-trader negatives"];
  bl [label="Baselines: naive, B0, A0, S0, AS0\\n(b0_dev_read.py, baselines_dev_read.py)"];
  pf [label="eval/pairfeatures.py: P01-P30, G01-G06\\neval/heldout.py: configurations A, B, C"];
  mo [label="B1, B2 (baselines/b1.py, b2.py)\\nmodel_dev_read.py -> ablation_dev_read.py\\n-> model_val_read.py"];
  ps -> bl; ps -> pf; pf -> mo; bl -> mo [style=dashed, label="bar"];
}}
win -> pd; win -> ps;
res [label="results/*.md (generated by scripts) and logs\\nexploration_log.csv: {lg['exploration_log.csv']['rows']} rows; validation and test logs: {lg['validation_prep_log.csv']['rows']} / {lg['validation_run_log.csv']['rows']} / {lg['test_prep_log.csv']['rows']} / {lg['test_run_log.csv']['rows']}; RQ-a validation log: {lg['rqa_validation_log.csv']['rows']}", fillcolor="#cfe0f5"];
ts -> res; dg -> res; mo -> res; bl -> res;
ver [label="Independent verify_* scripts\\n(recompute without the producing code; shown to fail on corrupted input)"];
rec [label="Record: EXPERIMENT_REGISTER, DEVIATIONS, PHASES (decisions),\\nledger entries, results/README, STATUS, provenance", fillcolor="#cfe0f5"];
res -> ver; ver -> rec;
}}
'''
    dot("fig_pipeline", s, "End-to-end data and analysis pipeline, as built in the repository (planned modules such as the per-candidate null model, eval/metrics.py, llm/ and a one-command pipeline are not drawn because they do not exist).",
        ["CLAUDE.md (repo map)", "src/wallet_linking/", "scripts/", "results/dataset_summary.md", "results/*_log.csv"],
        "Flow chart: MELT raw data to Parquet, PnL and edge tables, deny-list and template filter and the private seed registry feed the evaluation windows; an H1 branch and an RQ-a branch produce result files and logs, which the verify scripts check before the record documents are updated.", width=6.3)


def d_h1():
    v = key("h1.val.primary.adjusted")
    s = "digraph G {\nrankdir=TB;\n" + DOTHEAD + f'''
a [label="Seed anchors\\nseed (KOL) wallets with >= 20 tokens first bought in the window,\\n>= e events, crowd > 0"];
p [label="Placebo pool and matching\\nnon-seed, non-deny-listed wallets with the same floors;\\nup to 4 placebos per anchor from its bin cell\\n(tokens decile x events decile x entry-rank quintile; crowd quintile as robustness arm)"];
r [label="Outcome: recurrers R(m)\\ncandidates whose first buy is strictly before the anchor on >= m events"];
s [label="Primary statistic (Amendment A, D29)\\nresidual of log(R + 0.5) on log events and log crowd, fitted on the pool only,\\nrefit in every window; d = anchor residual - mean placebo residual; D = mean d", fillcolor="#cfe0f5"];
n [label="Null calibration (placebo-only)\\npseudo-seed draws -> mean (bias), SE, false-positive rate,\\nMDE = 2.8 x SE; equivalence allowed only if MDE <= log 1.25"];
b [label="Percentile bootstrap over seed anchors\\n2,000 resamples, seed = CRC32 of the cell name"];
c [label="Cell class: excess | deficit | equivalent within 25% | inconclusive\\n(locked test: 'no difference detected, not powered for equivalence')"];
t [label="Tier over the declared grid (e in 10/15/20, m in 4/5/6; events and crowd arms: 18 cells)\\nstrong | partial | none; robust or grid-dependent\\none primary test per window: e = 15, m = 5, events arm", fillcolor="#cfe0f5"];
o [label="Observed on validation (C): {v['text']} ({v['lo_text']}, {v['hi_text']}), n = {v['n']} seed anchors\\nclass {N['h1']['val']['classification']['primary_class']}, tier {N['h1']['val']['classification']['tier']}, {N['h1']['val']['classification']['grid_agreement']}"];
st [label="Stages 2 (group consistency), 3 (lead time), 2b (specificity)\\nrun only if the tier is strong or partial: NOT RUN on confirmatory windows (X-22)", style="rounded,filled,dashed", fillcolor="#ffffff"];
a -> p -> r -> s -> b -> c -> t -> o; n -> c [label="rule 6 (i)"]; s -> n [style=dashed]; t -> st [label="only if strong / partial", style=dashed];
}}
'''
    dot("fig_h1_design", s, "H1 (RQ-b) stage 1 design: anchors, placebos, size-adjusted statistic, null calibration, classification and the conditional stages.",
        ["docs/METHODS_AND_STATISTICS.md section 2", "docs/PREREGISTRATION.md", "docs/VALIDATION_RUN_PROTOCOL.md", "results/validation_run.md", "docs/DEVIATIONS.md (X-22)"],
        "Flow chart of the H1 design from seed anchors and matched placebos through the recurrer count, the placebo-fitted size-adjusted residual, the bootstrap, the cell class and the tier, with the null calibration feeding the equivalence rule and the conditional stages not run.", width=6.0)


def d_rqa():
    md, mv = N["rqa"]["model_dev"], N["rqa"]["model_val"]
    c = next(r for r in mv["rows"] if r["cell"] == "C:funder" and r["evaluation"] == "full")
    s = "digraph G {\nrankdir=TB;\n" + DOTHEAD + f'''
pos [label="Positives: pairs linked by a public signal\\nfunder, transfer, bundle; swap = labelled small case\\n(a PROXY for common control; capped at 10,000 per signal)"];
neg [label="Hard negatives: co-trader pairs\\nsame token, first buys within 30 s, linked by no signal\\n10:1 (and 100:1), stratified by activity decile of the less active wallet"];
ft [label="Pair features (PAIR_FEATURES_SPEC.md, written first)\\n30 behaviour features P01-P30 in 9 groups + 6 edge features G01-G06\\nqualifying token excluded by one symmetric rule", fillcolor="#cfe0f5"];
lk [label="Leakage matrix and held-out configurations\\nA leave-one-signal-out | B leave-tier-out | C behaviour only\\n(10 modelling cells; edge features inflated in A and B, X-26)"];
bl [label="Label-free bar: best of A0, S0, AS0\\n(plus naive count and B0)"];
m [label="B1 graph heuristic; B2 histogram gradient boosting\\ndeclared grid of 16 configurations", fillcolor="#cfe0f5"];
dv [label="Development read (E, out of fold)\\n3 wallet-disjoint folds, straddling pairs dropped (ratio about 3:1, X-25)\\nbest 3 configurations by mean AUPRC (optimistic)"];
ab [label="Group ablation (E, development)\\nleave-one-group-out and one-group-only\\nswap contaminated by construction (X-27)"];
vl [label="Validation hold-out (E)\\ntrained on all development pairs; one of the 3 chosen on validation (X-28)\\nfull, co-trading-restricted and wallet-disjoint rows at 10:1"];
lt [label="Locked test for RQ-a: NOT YET RUN\\nneeds its own tagged, go-guarded protocol (milestone M8)\\nand Walker's open decisions", style="rounded,filled,dashed", fillcolor="#ffffff"];
pos -> ft; neg -> ft; ft -> lk -> m; bl -> dv [style=dashed, label="compared on the same pairs"]; m -> dv -> ab -> vl -> lt [style=dashed];
dv -> vl;
}}
'''
    dot("fig_rqa_pipeline", s, "RQ-a pipeline: pair sets, features and leakage matrix, configurations, models, development read out of fold, ablation, validation hold-out; the locked test has not been used.",
        ["docs/PAIR_FEATURES_SPEC.md", "docs/METHODS_AND_STATISTICS.md section 4", "results/model_dev_read.md", "results/model_val_read.md", "docs/DEVIATIONS.md (X-25 to X-28)"],
        "Flow chart of the RQ-a pipeline from positives and hard negatives to pair features, the leakage matrix and configurations A, B, C, the models B1 and B2, the development read, the ablation and the validation hold-out, ending in a dashed box for the locked test that has not been run.", width=6.0)


def d_governance():
    s = "digraph G {\nrankdir=TB;\n" + DOTHEAD + '''
p [label="1 Propose\\nregister entry opened (status proposed): question,\\nwhy, what each outcome would mean, class C / E / A / P"];
q [label="2 Pre-register (confirmatory) or label exploratory\\ndesign committed, pushed and tagged before the run"];
i [label="3 Implement and test\\nunit tests, deterministic seeds, verify script written"];
r [label="4 Run\\nevery test appended to a CSV log;\\nconfirmatory runs need a go string, refuse a second logged run\\nand refuse to overwrite", fillcolor="#cfe0f5"];
v [label="5 Verify\\nindependent verify_* script passes and was shown to fail on corrupted input;\\nits boundary is written down"];
d [label="6 Record, same day\\nregister entry completed; DEVIATIONS (X-nn); PHASES (D-nn);\\nledger entry; results/README; STATUS; ROADMAP; PAPER_OUTLINE", fillcolor="#cfe0f5"];
w [label="7 Review by the second reader\\n(pending for all entries, X-21)", style="rounded,filled,dashed", fillcolor="#ffffff"];
t [label="tests/test_docs_in_sync.py, test_record_keeping.py,\\ntest_results_index.py, test_validation_guard.py\\nfail when the documents and the records disagree"];
g [label="Git tags freeze a design:\\npre-minactivity, prereg-frozen,\\nvalidation-protocol, locked-test-protocol"];
p -> q -> i -> r -> v -> d -> w; d -> p [label="next experiment", style=dashed, constraint=false];
g -> q [style=dashed]; t -> d [style=dashed];
}
'''
    dot("fig_governance", s, "Record-keeping and governance loop that every test follows (adopted D43; the after-every-task rule was added on 10 Oct, D49).",
        ["docs/RECORD_KEEPING_STANDARD.md section 2", "CLAUDE.md", "docs/STATUS.md section 4", "tests/"],
        "Loop diagram of the experiment lifecycle: propose, pre-register or label exploratory, implement, run with logs and guards, verify, record the same day, review; git tags and consistency tests support the loop.", width=5.6)


def d_gates():
    s = "digraph G {\nrankdir=TB;\n" + DOTHEAD + '''
node [width=1.9];
g0 [label="G0\\nspec and pre-registration\\nagreed by both\\n\\nTreated as agreed informally\\n(D24); initials blank", fillcolor="#fff3d6"];
g1 [label="G1\\nlookahead audit passes\\n\\nPASSES on synthetic and on\\nreal data (dev, val); builders only", fillcolor="#d7f0e5"];
gk [label="G-KOL\\n>= 30 seed wallets with\\n100+ swaps and 50+ tokens\\n\\nGO recorded (D38)", fillcolor="#d7f0e5"];
gh [label="G-H1\\nlocked test once; H1 outcome and\\nRQ-a numbers reported\\n\\nH1 part DONE (D37);\\nRQ-a part NOT done", fillcolor="#fff3d6"];
g5 [label="G5 (stretch only)\\ncompute budget for the\\nlanguage-model work\\n\\nNot reached", fillcolor="#ffffff", style="rounded,filled,dashed"];
gf [label="G-FREEZE (20 Nov)\\nevery reported number regenerates\\nfrom a clean checkout\\n\\nNot started (M10)", fillcolor="#ffffff"];
{rank=same; g0; g1; gk;} {rank=same; gh; g5; gf;}
g0 -> g1 -> gk; gk -> gh; gh -> g5 [style=dashed]; g5 -> gf [style=dashed]; gh -> gf [constraint=false];
}
'''
    dot("fig_gates", s, "Gates and their status on 10 Oct 2026 (green: passed; amber: partly met or informal; white: not reached).",
        ["docs/PHASES.md (Gates; D24, D37, D38)", "docs/ROADMAP.md"],
        "Flow of the project gates G0, G1, G-KOL, G-H1, G5 and G-FREEZE with their status: G1 and G-KOL passed, G0 informal, G-H1 done for H1 only, G5 and G-FREEZE not reached.", width=6.3)


# ============================================================================================ timelines
def f_windows():
    wins = {a: (dt.date.fromisoformat(b), dt.date.fromisoformat(c)) for a, b, c in N["data"]["windows"]}
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(W, 6.2), gridspec_kw={"height_ratios": [1.0, 2.1], "hspace": 0.3})
    for k, (lab, col, _) in WIN.items():
        a, b = wins[k]
        ax.barh(0, (b - a).days, left=mdates.date2num(a), height=0.5, color=col, alpha=0.85, edgecolor="white", linewidth=2,
                hatch={"dev": "", "val": "//", "test": "xx"}[k])
        ax.text(mdates.date2num(a) + (b - a).days / 2, 0.36, f"{lab}\n{a.strftime('%-d %b %Y')} to\n{b.strftime('%-d %b %Y')} (excl.)",
                ha="center", va="bottom", fontsize=7.8)
    ax.axvline(mdates.date2num(dt.date(2024, 12, 9)), color=INK2, lw=0.8, ls=":")
    ax.text(mdates.date2num(dt.date(2024, 12, 9)) + 1, -0.52, "MELT data start\n9 Dec 2024", fontsize=7.5, va="top", color=INK2)
    for d, lab in ((dt.date(2025, 2, 20), "snapshot\n20 Feb"), (dt.date(2025, 3, 8), "snapshot\n8 Mar"), (dt.date(2025, 3, 19), "snapshot\n19 Mar")):
        ax.plot(mdates.date2num(d), -0.36, marker="v", color=INK, ms=6, clip_on=False)
        ax.text(mdates.date2num(d), -0.52, lab, ha="center", va="top", fontsize=7.5)
    ax.annotate("$LIBRA collapse (14 Feb)", xy=(mdates.date2num(dt.date(2025, 2, 14)), 0.27), xytext=(mdates.date2num(dt.date(2025, 2, 22)), 1.9), fontsize=7.5, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    ax.set_ylim(-1.15, 2.2)
    ax.set_xlim(mdates.date2num(dt.date(2024, 11, 27)), mdates.date2num(dt.date(2025, 3, 24)))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_title("Evaluation windows on event time (data period) and the dates of the archived leaderboard snapshots", loc="left")
    # exposure rows (project time, Oct 2026): text exactly as in RESEARCH_PLAN.md section 6
    ax2.axis("off")
    rows = N["records"]["exposure"]
    cols = ["Window", "Looked at before the\ndesign was frozen", "Confirmatory H1", "RQ-a"]
    xs = [0.0, 0.13, 0.46, 0.66]
    ws = [0.12, 0.32, 0.19, 0.34]
    import textwrap
    y = 1.0
    for x, c in zip(xs, cols):
        ax2.text(x, y, c, fontsize=8.5, fontweight="bold", va="top", transform=ax2.transAxes)
    y -= 0.105
    LH = 0.047
    for r, k in zip(rows, WIN):
        ax2.plot([0, 1], [y + 0.012, y + 0.012], color=GRID, lw=0.8, transform=ax2.transAxes, clip_on=False)
        hmax = 0
        for x, wd, cell in zip(xs, ws, r["cells"]):
            t = "\n".join(textwrap.wrap(cell.replace("**", "").replace("`", ""), int(wd * 112)))
            ax2.text(x, y, t, fontsize=7.4, va="top", transform=ax2.transAxes, linespacing=1.18)
            hmax = max(hmax, t.count("\n") + 1)
        ax2.add_patch(Rectangle((-0.014, y - hmax * LH + 0.012), 0.007, hmax * LH - 0.005, transform=ax2.transAxes, color=WIN[k][1], clip_on=False))
        y -= hmax * LH + 0.03
    ax2.set_title("Exposure of each window: what was looked at, and when (project time, October 2026)", loc="left")
    save(fig, "fig_windows_exposure",
         "Evaluation windows and their exposure. Top: the three windows on event time with the dates of the leaderboard snapshots (all post-date the development and validation windows, X-18). Bottom: the exposure table, text as in the research plan.",
         ["src/wallet_linking/eval/splits.py", "docs/RESEARCH_PLAN.md section 6", "docs/DATA_SOURCES.md", "docs/DEVIATIONS.md (X-01, X-02, X-18, X-28)"],
         "Timeline of the development, validation and locked-test windows from December 2024 to March 2025 with snapshot dates, above a table stating what was inspected in each window before and after the design was frozen.")


def f_timeline():
    commits = [(dt.datetime.strptime(c["date"], "%Y-%m-%d %H:%M"), c["commit"], c["subject"]) for c in N["meta"]["commits"]]
    ledger = [dt.datetime.strptime(l["when"], "%Y-%m-%d %H:%M") for l in N["records"]["ledger"]]
    tags = {t["tag"]: dt.datetime.strptime(t["date"], "%Y-%m-%d %H:%M") for t in N["meta"]["tags"]}
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(W, 6.6), gridspec_kw={"height_ratios": [1.0, 1.75], "hspace": 0.42})
    days = [dt.date(2026, 10, d) for d in range(2, 11)]
    cc = Counter(c[0].date() for c in commits)
    lc = Counter(l.date() for l in ledger)
    x = range(len(days))
    ax.bar([i - 0.2 for i in x], [cc.get(d, 0) for d in days], 0.38, color=BLUE, label="git commits", zorder=3)
    ax.bar([i + 0.2 for i in x], [lc.get(d, 0) for d in days], 0.38, color=LIGHTBLUE, hatch="//", edgecolor=DARKBLUE, linewidth=0.4, label="ledger entries", zorder=3)
    for i, d in enumerate(days):
        if cc.get(d):
            ax.text(i - 0.2, cc[d] + 0.7, str(cc[d]), ha="center", fontsize=8)
        if lc.get(d):
            ax.text(i + 0.2, lc[d] + 0.7, str(lc[d]), ha="center", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels([d.strftime("%a\n%-d Oct") for d in days])
    ax.set_ylabel("count per day")
    ax.set_ylim(0, max(cc.values()) + 22)
    hgrid(ax, "y")
    bands = [(0, 0, "plan v2\n(D1-D11)"), (2, 3, "Foundations: data, PnL, edges,\nwindows, audit (D12-D15)"),
             (5, 6, "KOL seeds, old-H3 test,\nproxy tests (D16)"), (7, 7, "see panel\nbelow"), (8, 8, "RQ-a validation\nhold-out, audit")]
    for a, b, lab in bands:
        ax.annotate("", xy=(a - 0.45, max(cc.values()) + 7.2), xytext=(b + 0.45, max(cc.values()) + 7.2), arrowprops=dict(arrowstyle="-", color=INK2, lw=1.2))
        ax.text((a + b) / 2, max(cc.values()) + 7.8, lab, ha="center", va="bottom", fontsize=7.2, color=INK2)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.78))
    ax.set_title("Project activity by day, 2 to 10 October 2026 (local time, UTC-4)", loc="left", pad=14)

    # 9 Oct by the hour
    d9 = dt.date(2026, 10, 9)
    ev = [  # (source kind, matcher, label) - times are read from git / ledger, never typed
        ("ledger", "Deny-list v1", "deny-list v1"), ("ledger", "Template-bot filter v2", "template filter v2"),
        ("ledger", "Feature ablation", "feature ablation"), ("ledger", "Repo aligned with the submitted proposal", "repo aligned with proposal (D21-D23)"),
        ("ledger", "Threshold sweep and exploration log built", "sweep v1 + exploration log (D25, D26)"),
        ("tag", "pre-minactivity", "TAG pre-minactivity"), ("tag", "prereg-frozen", "TAG prereg-frozen (D28, D29)"),
        ("commit", "lookahead audit on real data", "G1 on real data"),
        ("tag", "validation-protocol", "TAG validation-protocol (D33)"), ("commit", "Validation run done", "VALIDATION RUN (D34)"),
        ("tag", "locked-test-protocol", "TAG locked-test-protocol (D36)"), ("commit", "Locked-test run done", "LOCKED-TEST RUN (D37)"),
        ("commit", "End-of-day audit", "audit: exposure corrected (X-01, X-02)"), ("commit", "RQ-a started: B0", "B0 read (D40)"),
        ("commit", "RQ-a baselines", "A0 / S0 / AS0 read (D42)"), ("commit", "Research record standard", "record standard (D43)"),
        ("commit", "Pair-feature and model specification", "pair-feature spec (D44)"), ("commit", "Implement and verify pair features", "features verified (D45)"),
        ("commit", "B1 and B2 first dev read", "B1 / B2 dev read (D46)"), ("commit", "B2 group ablation", "ablation (D47)"),
    ]
    pts = []
    for kind, pat, lab in ev:
        if kind == "tag":
            t = tags[pat]
        elif kind == "commit":
            t = next(c[0] for c in commits if c[2].startswith(pat) or pat in c[2])
        else:
            t = dt.datetime.strptime(next(l for l in N["records"]["ledger"] if l["title"].startswith(pat))["when"], "%Y-%m-%d %H:%M")
        if t.date() == d9:
            pts.append((t, lab, kind))
    pts.sort()
    ax2.set_ylim(len(pts) + 0.2, -0.8)
    for i, (t, lab, kind) in enumerate(pts):
        h = t.hour + t.minute / 60
        conf = lab.isupper() or "RUN" in lab
        col = ORANGE if conf else (DARKBLUE if kind == "tag" else BLUE)
        ax2.plot([h, h], [i, len(pts)], color=GRID, lw=0.5, zorder=1)
        ax2.plot(h, i, marker={"tag": "D", "commit": "o", "ledger": "s"}[kind], color=col, ms=6.5 if conf else 5, zorder=3)
        ax2.text(h + 0.25, i, f"{t.strftime('%H:%M')}  {lab}", va="center", fontsize=7.6, fontweight="bold" if conf or kind == "tag" else "normal")
    ax2.set_xlim(-0.3, 31)
    ax2.set_xticks(range(0, 25, 3))
    ax2.set_xticklabels([f"{h:02d}:00" for h in range(0, 25, 3)])
    ax2.set_yticks([])
    ax2.spines["left"].set_visible(False)
    hgrid(ax2, "x")
    ax2.legend(handles=[Line2D([], [], marker="s", ls="", color=BLUE, label="ledger entry"), Line2D([], [], marker="o", ls="", color=BLUE, label="commit"),
                        Line2D([], [], marker="D", ls="", color=DARKBLUE, label="git tag (freeze)"), Line2D([], [], marker="o", ls="", color=ORANGE, label="confirmatory run (commit of the result)")],
               loc="lower left", bbox_to_anchor=(0.0, 0.0), fontsize=7.8)
    ax2.set_title("Friday 9 October 2026 by the hour: freezes, protocols and the two single confirmatory runs", loc="left")
    save(fig, "fig_timeline_project",
         "Project timeline from the real dates of the record. Top: commits and ledger entries per day with the phases as bands. Bottom: 9 October by the hour, when the H1 design was frozen, both confirmatory runs were made and the RQ-a work started (times of commits, tags and ledger entries).",
         ["git log and git tags (commit " + N["meta"]["commit_short"] + ")", "docs/ledger/entries/", "docs/PHASES.md"],
         "Two-panel timeline. The upper panel shows counts of commits and ledger entries per day from 2 to 10 October 2026, most of them on 9 October. The lower panel lists the events of 9 October in time order, including four git tags, the validation run and the locked-test run.")


def f_forward():
    ms = N["records"]["milestones"]
    def due(s):
        out = []
        for m in re.finditer(r"(\d{1,2}) (Oct|Nov|Dec)", s):
            out.append(dt.date(2026, {"Oct": 10, "Nov": 11, "Dec": 12}[m.group(2)], int(m.group(1))))
        return out
    def status(s):
        s = s.replace("*", "").lower()
        return "done" if s.startswith("done") else "in progress" if s.startswith("in progress") else "on hold" if s.startswith("on hold") else \
            "open" if s.startswith("open") else "not started"
    col = {"done": AQUA, "in progress": BLUE, "open": YELLOW, "not started": "#ffffff", "on hold": PALE}
    mk = {"done": "o", "in progress": "s", "open": "^", "not started": "o", "on hold": "x"}
    fig, ax = plt.subplots(figsize=(W, 4.6))
    rows = [m for m in ms if due(m["cells"][3])]
    start = dt.date(2026, 10, 4)
    for i, m in enumerate(rows):
        st = status(m["cells"][4])
        dd = due(m["cells"][3])
        ax.plot([mdates.date2num(start), mdates.date2num(dd[-1])], [i, i], color=GRID, lw=3, solid_capstyle="round", zorder=1)
        for d in dd:
            ax.plot(mdates.date2num(d), i, marker=mk[st], ms=9, color=col[st] if st != "on hold" else INK2, markeredgecolor=INK, markeredgewidth=0.8, zorder=3)
        ax.text(mdates.date2num(dd[-1]) + 1.6, i, f"due {m['cells'][3]}: {st}", va="center", fontsize=7.8, color=INK2, bbox=dict(fc="white", ec="none", pad=0.6), zorder=5)
    ax.set_yticks(range(len(rows)))
    import textwrap
    ax.set_yticklabels(["\n".join(textwrap.wrap(m["cells"][0] + " " + m["cells"][1].split(":")[0], 44)) for m in rows], fontsize=7.8)
    ax.invert_yaxis()
    for d, lab in ((dt.date(2026, 10, 10), "status date\n10 Oct"), (dt.date(2026, 11, 20), "code freeze\n20 Nov"), (dt.date(2026, 12, 1), "presentation\n1 Dec"),
                   (dt.date(2026, 12, 15), "report\n15 Dec")):
        ax.axvline(mdates.date2num(d), color=INK2, lw=0.8, ls="--" if d.month > 10 else ":")
        ax.text(mdates.date2num(d), -1.0, lab, ha="center", va="bottom", fontsize=7.5, color=INK2)
    ax.set_xlim(mdates.date2num(dt.date(2026, 10, 2)), mdates.date2num(dt.date(2026, 12, 30)))
    ax.set_ylim(len(rows) - 0.4, -1.9)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
    ax.legend(handles=[Line2D([], [], marker=mk[s], ls="", color=col[s] if s != "on hold" else INK2, markeredgecolor=INK, label=s) for s in ("done", "in progress", "open", "not started")],
              loc="lower right", ncol=4, fontsize=7.8, bbox_to_anchor=(1.0, -0.2))
    ax.set_title("Milestones M0 to M11 by due date, with status on 10 October 2026", loc="left", pad=22)
    save(fig, "fig_forward_plan",
         "Forward plan: milestone due dates and status on 10 Oct 2026 against the code freeze (20 Nov), the presentation (1 Dec) and the report (15 Dec). The roadmap gives due dates only, so no start dates are drawn; MX (optional and stretch, on hold, 'only if on time') has no date and is not drawn.",
         ["docs/ROADMAP.md (Overview)", "docs/STATUS.md section 1"],
         "Chart of milestones M0 to M11 as markers at their due dates between 9 October and 15 December 2026, coloured by status: M0 to M4 done, M5 and M7 in progress, M6 open, M8 to M11 not started.")


def f_decisions():
    dec = [(r["cells"][0], r["cells"][2]) for r in N["records"]["decisions"] if r["cells"][2]]
    by = OrderedDict()
    by["2 Oct (plan v2)"] = [r["id"] for r in N["records"]["decisions_plan_v2"]["rows"]]
    for d, day in dec:
        by.setdefault(day, []).append(d)
    themes = [("D12-D16", "KOL labels, effort, compute, seeds out of git"), ("D17-D23", "deny-list, framing, live design, thresholds as approaches, H1 primary, snapshot policy"),
              ("D24-D27", "swap as labelled case, sweep and exploration log, event-matched placebos"), ("D28-D31", "pre-run rules, Amendment A, gap diagnostics, floor grid"),
              ("D32-D37", "validation and locked-test preparation, protocols and the two runs"), ("D38-D42", "G-KOL go, B0 and the label-free baselines"),
              ("D43-D47", "record standard, pair-feature spec, features, B1 / B2 read, ablation"), ("D48-D49", "validation hold-out, documentation audit")]
    fig, ax = plt.subplots(figsize=(W, 2.8))
    labs = list(by)
    vals = [len(v) for v in by.values()]
    ax.bar(range(len(labs)), vals, color=BLUE, width=0.55, zorder=3)
    for i, (k, v) in enumerate(by.items()):
        ax.text(i, len(v) + 0.6, f"{len(v)}\n{v[0]} to {v[-1]}" if len(v) > 1 else f"1\n{v[0]}", ha="center", fontsize=8)
    ax.set_xticks(range(len(labs)))
    ax.set_xticklabels([l + (" 2026" if "plan" not in l else "") for l in labs])
    ax.set_ylabel("decisions recorded")
    ax.set_ylim(0, max(vals) + 7)
    hgrid(ax, "y")
    fig.text(0.1, -0.02, "\n".join(f"{a}: {b}" for a, b in themes), va="top", fontsize=7.6, color=INK2, linespacing=1.4)
    ax.set_title("Decision log by date (D1 to D49)", loc="left")
    save(fig, "fig_decisions_timeline",
         "Decision timeline: number of decisions recorded per date, with the ranges of decision numbers and their themes. D1 to D11 are in the Word plan v2 of 2 Oct; D12 to D49 in docs/PHASES.md.",
         ["docs/PHASES.md (Decisions added since plan v2)", "docs/plan-documents/Transparency_Shadow_Detailed_Plan_v2.docx (section 10)"],
         "Bar chart of decisions per date: eleven on 2 October in plan v2, four on 4 October, one on 7 October, thirty-one on 9 October and two on 10 October 2026.")


# ============================================================================================ H1 results
def f_h1_primary():
    fig, ax = plt.subplots(figsize=(W, 3.8))
    L = 0.2231  # drawn guide only: log 1.25 (the declared margin Delta, PREREGISTRATION rule 6); not a result
    ax.axvspan(-L, L, color=PALE, zorder=0)
    ax.axvline(0, color=INK2, lw=0.8)
    for x, t in ((-L, "-log 1.25"), (L, "+log 1.25")):
        ax.axvline(x, color=MUTED, lw=0.8, ls="--")
        ax.text(x, -0.72, t, ha="center", fontsize=7.5, color=INK2)
    for i, (w, (lab, col, mk)) in enumerate(WIN.items()):
        k = key(f"h1.{w}.primary.adjusted")
        dg = next(x for x in N["h1"]["diag_" + w]["null"] if (x["e"], x["m"]) == (15, 5))
        mde = fnum(dg["adj_mde_log"])
        ax.plot([-mde, mde], [i + 0.33, i + 0.33], color=INK2, lw=1.2, marker="|", ms=7)
        ax.text(mde + 0.012, i + 0.33, f"MDE: log {key(f'h1.{w}.mde')['text']} = {dg['adj_mde_log']}", va="center", fontsize=7.5, color=INK2)
        ax.errorbar(k["value"], i, xerr=[[k["value"] - k["lo"]], [k["hi"] - k["value"]]], fmt=mk, color=col, ms=8, capsize=4, lw=2, markeredgecolor=INK, markeredgewidth=0.6, zorder=3)
        ax.text(-0.87, i + 0.06, f"{k['text']} ({k['lo_text']}, {k['hi_text']})", ha="left", va="center", fontsize=9, fontweight="bold")
        cl = N["h1"][w]["classification"]
        role = {"dev": "E, exploratory", "val": "C, pre-registered single run (window had been inspected, X-01)", "test": "C, single run, never inspected, underpowered"}[w]
        ax.text(-0.87, i - 0.36, f"{lab}  [{role}]", fontsize=8, fontweight="bold", va="center")
        ax.text(-0.87, i - 0.17, f"n = {k['n']} seed anchors; class {cl['primary_class']}; tier {cl['tier']}; {cl['grid_agreement']}", fontsize=7.6, color=INK2, va="center")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(2.6, -0.9)
    ax.set_xlim(-0.89, 0.56)
    ax.set_xlabel("size-adjusted log-ratio D at the primary cell (e = 15, m = 5, events arm); 0 = no difference at equal size; negative = fewer recurrers")
    hgrid(ax, "x")
    ax.set_title("H1 stage 1, primary cell by window, with 95% bootstrap intervals and each window's minimum detectable effect", loc="left", fontsize=9.5)
    save(fig, "fig_h1_primary",
         "H1 (RQ-b) primary cell by window: estimate and 95% percentile-bootstrap interval, number of seed anchors, class, tier and the placebo-only minimum detectable effect (bar of half-width MDE (log) around 0). Shaded band: the declared margin log 1.25. Windows are shown side by side; no pooled estimate exists by design.",
         ["results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md", "results/placebo_diagnostics.md", "results/validation_prep.md", "results/test_prep.md"],
         "Interval plot of the H1 primary cell: development minus 0.181, validation minus 0.193, locked test minus 0.230, each with its interval below zero; the locked-test interval is wide and its minimum detectable effect exceeds the 1.25 margin.")


def f_h1_grid():
    fig, axes = plt.subplots(1, 3, figsize=(W, 4.6), sharey=True)
    rowsdef = [(e, arm) for arm in ("events", "crowd") for e in (10, 15, 20)]
    vmax = 0.6
    for ax, (w, (lab, col, _)) in zip(axes, WIN.items()):
        M = [[h1cell(w, e, arm, m) for m in (4, 5, 6)] for e, arm in rowsdef]
        ax.imshow([[min(abs(c["value"]), vmax) for c in r] for r in M], cmap=SEQ, vmin=0, vmax=vmax, aspect="auto")
        for i, r in enumerate(M):
            for j, c in enumerate(r):
                inc0 = c["lo"] <= 0 <= c["hi"]
                tc = "white" if abs(c["value"]) > 0.33 else INK
                ax.text(j, i - 0.2, c["text"], ha="center", va="center", fontsize=8.5, color=tc, fontweight="bold")
                ax.text(j, i + 0.18, f"({c['lo_text']},\n{c['hi_text']})", ha="center", va="center", fontsize=6.2, color=tc, linespacing=1.0)
                if inc0:
                    ax.add_patch(Rectangle((j - 0.47, i - 0.47), 0.94, 0.94, fill=False, ec=ORANGE, lw=2, ls="--"))
                if (rowsdef[i], (4, 5, 6)[j]) == ((15, "events"), 5):
                    ax.add_patch(Rectangle((j - 0.47, i - 0.47), 0.94, 0.94, fill=False, ec=INK, lw=2))
        ax.set_xticks(range(3))
        ax.set_xticklabels(["m = 4", "m = 5", "m = 6"])
        ax.set_yticks(range(6))
        ax.set_yticklabels([f"{arm} arm, e = {e}" for e, arm in rowsdef])
        ax.axhline(2.5, color="white", lw=3)
        cl = N["h1"][w]["classification"]["grid_classes"]
        ax.set_title(f"{lab} ({N['h1'][w]['status']})\n" + ", ".join(f"{v} {k.split('_')[0] if k != 'deficit' else 'deficit'}" for k, v in cl.items()).replace("no", "no difference"), fontsize=8.6)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0)
    fig.legend(handles=[Patch(fill=False, ec=INK, lw=2, label="primary cell"), Patch(fill=False, ec=ORANGE, lw=2, ls="--", label="95% interval includes 0")],
               loc="lower center", ncol=2, bbox_to_anchor=(0.55, -0.03))
    fig.suptitle("Size-adjusted statistic in the 18 cells of the declared grid (cell shade = size of the deficit)", x=0.02, ha="left", fontsize=10, fontweight="bold", y=1.0)
    save(fig, "fig_h1_grid",
         "The 18 events-arm and crowd-arm cells of the declared grid, one panel per window: mean log-ratio with its 95% interval. Black frame: primary cell. Dashed orange frame: interval includes 0 (on the locked test these four m = 4 cells are classed 'no difference detected, not powered for equivalence').",
         ["results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md"],
         "Three heat maps of the 18 grid cells. All cells are negative in every window; development and validation have every interval below zero, the locked test has four m equals 4 cells whose intervals include zero.")


def f_h1_equiv():
    fig, ax = plt.subplots(figsize=(W, 3.6))
    order = [(e, arm, m) for arm in ("events", "crowd") for e in (10, 15, 20) for m in (4, 5, 6)]
    for w, (lab, col, mk) in WIN.items():
        eq = {(q["e"], q["arm"], q["m"]): q for q in N["h1"][w]["equivalence"]}
        xs = [eq[o]["rho_min"] for o in order]
        ax.plot(xs, range(len(order)), ls="", marker=mk, color=col, ms=6, markeredgecolor=INK, markeredgewidth=0.4, label=lab, zorder=3)
    ax.axvline(1.25, color=INK2, lw=1, ls="--")
    ax.text(1.255, -1.1, "declared margin 1.25", fontsize=7.8, color=INK2)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([f"{arm}, e={e}, m={m}" + ("  (primary)" if (e, arm, m) == (15, "events", 5) else "") for e, arm, m in order], fontsize=7.5)
    ax.get_yticklabels()[order.index((15, "events", 5))].set_fontweight("bold")
    ax.axhline(8.5, color=GRID, lw=1)
    ax.invert_yaxis()
    ax.set_ylim(len(order) - 0.5, -1.6)
    ax.set_xlabel("rho_min: smallest ratio margin such that the 95% interval lies inside (-log rho, +log rho)")
    hgrid(ax, "x")
    ax.legend(loc="lower right")
    ax.set_title("Equivalence sensitivity: smallest margin each cell supports", loc="left")
    save(fig, "fig_h1_equivalence",
         "Equivalence sensitivity curve summarised as rho_min per grid cell and window. A cell meets two-sided equivalence at 25% only if rho_min is at most 1.25; the primary cell supports 1.285 (development), 1.304 (validation) and 1.523 (locked test, where no equivalence statement is allowed because the MDE exceeds the margin).",
         ["results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md (Equivalence sensitivity curve)"],
         "Dot plot of rho_min for the 18 grid cells in three windows. Development and validation cells cluster around the declared margin of 1.25; every locked-test cell lies above it, most of them far above.")


def f_h1_null():
    fig, axes = plt.subplots(1, 3, figsize=(W, 2.9))
    cells = [(e, m) for e in (10, 15, 20) for m in (4, 5, 6)]
    for w, (lab, col, mk) in WIN.items():
        d = {(x["e"], x["m"]): x for x in N["h1"]["diag_" + w]["null"]}
        for ax, fld in zip(axes, ("adj_mean", "adj_se", "adj_fpr")):
            ax.plot(range(9), [fnum(d[c][fld]) for c in cells], marker=mk, color=col, lw=1.2, ms=4.5, label=lab, markeredgecolor=INK, markeredgewidth=0.3)
    axes[0].axhline(0, color=INK2, lw=0.8)
    axes[0].set_ylim(-0.03, 0.03)
    axes[0].set_title("Mean over 300 null draws\n(0 = unbiased)", fontsize=8.8)
    axes[1].set_title("SE of the null contrast\n(MDE = 2.8 x SE)", fontsize=8.8)
    axes[1].axhline(0.2231 / 2.8, color=INK2, lw=0.8, ls="--")
    axes[1].text(8.3, 0.2231 / 2.8 - 0.007, "SE at which\nMDE = log 1.25", fontsize=6.5, ha="right", color=INK2, linespacing=0.95)
    axes[2].axhline(5, color=INK2, lw=0.8, ls="--")
    axes[2].text(8.3, 5.25, "5% expected", fontsize=6.8, ha="right", color=INK2)
    axes[2].set_title("Bootstrap false-positive rate, %\n(first 100 draws)", fontsize=8.8)
    axes[2].set_ylim(0, 12)
    for ax in axes:
        ax.set_xticks(range(9))
        ax.set_xticklabels([f"{e}/{m}" for e, m in cells], fontsize=7, rotation=45)
        ax.set_xlabel("e / m")
        hgrid(ax, "y")
        ax.axvline(4, color=GRID, lw=3, zorder=0)
    axes[0].legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    save(fig, "fig_h1_null",
         "Null-contrast calibration of the adjusted statistic (placebo-only; pseudo-seed anchors against matched placebos) in the nine (e, m) cells of the declared grid, per window: mean over draws, standard error and bootstrap false-positive rate. The grey bar marks the primary cell (15/5). The locked-test SE is about twice that of the other windows.",
         ["results/placebo_diagnostics.md", "results/validation_prep.md", "results/test_prep.md (section 3)"],
         "Three line panels. Null means stay close to zero in all windows; the standard errors of the locked test are about twice those of development and validation; false-positive rates scatter around the expected 5 percent.")


def f_h1_fit():
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.8), sharex=True)
    st = N["h1"]["test"]["stability_vs_dev"]
    labs = [f"{r['e']}/{r['m']}" for r in st]
    for ax, co in zip(axes, ("b_events", "b_crowd")):
        for w, (lab, col, mk) in WIN.items():
            ax.plot(range(9), [fnum(r[f"{co}_{w}"]) for r in st], marker=mk, color=col, lw=1.2, ms=4.5, label=lab, markeredgecolor=INK, markeredgewidth=0.3)
        ax.set_xticks(range(9))
        ax.set_xticklabels(labs, fontsize=7, rotation=45)
        ax.set_xlabel("e / m")
        hgrid(ax, "y")
        ax.set_title({"b_events": "Slope on log events", "b_crowd": "Slope on log crowd"}[co], fontsize=9)
    fig.tight_layout()
    axes[0].legend(fontsize=7.8, loc="upper center", bbox_to_anchor=(1.1, -0.3), ncol=3)
    save(fig, "fig_h1_fit",
         "Pool-fit coefficients of the size-adjusted statistic (log recurrers on log events and log crowd), refit in each window. Validation is within 0.08 of development everywhere; the locked test differs by more than 0.15 in every cell (flagged; reported as a finding, cause not established).",
         ["results/locked_test_run.md (Pool-fit stability table)", "results/validation_prep.md (section 4)", "results/test_prep.md (section 4)"],
         "Two line panels of regression slopes per grid cell. The events slope is lowest on development, slightly higher on validation and clearly higher on the locked test; the crowd slope is similar on development and validation and much lower on the locked test.")


def f_h1_secondaries():
    fig, ax = plt.subplots(figsize=(W, 3.0))
    stats = [("adjusted", "size-adjusted residual\n(sole primary)"), ("per_slot", "per-slot rate S*\n(secondary)"), ("raw", "raw count log(R + 1)\n(secondary)")]
    for si, (s, sl) in enumerate(stats):
        for wi, (w, (lab, col, mk)) in enumerate(WIN.items()):
            k = key(f"h1.{w}.primary.{s}")
            y = si + (wi - 1) * 0.24
            ax.errorbar(k["value"], y, xerr=[[k["value"] - k["lo"]], [k["hi"] - k["value"]]], fmt=mk, color=col, ms=6, capsize=3, lw=1.6, markeredgecolor=INK, markeredgewidth=0.4,
                        label=lab if si == 0 else None, zorder=3)
            ax.text(k["hi"] + 0.012, y, f"{k['text']} ({k['lo_text']}, {k['hi_text']})", va="center", fontsize=7.3, color=INK2, bbox=dict(fc="white", ec="none", pad=0.4), zorder=4)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(3))
    ax.set_yticklabels([s[1] for s in stats])
    ax.invert_yaxis()
    ax.set_xlim(-0.56, 0.42)
    ax.set_xlabel("mean log-ratio at e = 15, m = 5, events arm (95% interval)")
    hgrid(ax, "x")
    ax.legend(loc="lower left", fontsize=7.8)
    ax.set_title("Primary and secondary statistics at the primary cell", loc="left")
    save(fig, "fig_h1_secondaries",
         "Primary statistic and the two secondaries at the primary cell, by window. The secondaries are reported regardless and never change the classification; the raw count alone would classify as equivalent within 25% on validation (-0.029, interval -0.148 to +0.082), a divergence that is reported, not used.",
         ["results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md"],
         "Interval plot of three statistics in three windows. The adjusted and per-slot statistics are negative with intervals below zero in every window; the raw count is near zero with intervals that include zero.")


def f_h1_power():
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.6))
    labs = [v[0] for v in WIN.values()]
    cols = [v[1] for v in WIN.values()]
    seed = [key(f"h1.{w}.primary.adjusted")["n"] for w in WIN]
    pool = [next(x for x in N["h1"][w]["fits"] if (x["e"], x["m"]) == (15, 5)) for w in WIN]
    b = axes[0].bar(labs, seed, color=cols, width=0.55, zorder=3)
    b[1].set_hatch("//"); b[2].set_hatch("xx")
    for i, v in enumerate(seed):
        axes[0].text(i, v + 1.5, str(v), ha="center", fontsize=9, fontweight="bold")
    axes[0].axhline(50, color=INK2, ls="--", lw=0.8)
    axes[0].text(-0.42, 92, "dashed line: rule (c), fewer than\n50 seed anchors = underpowered", ha="left", fontsize=7.2, color=INK2)
    axes[0].set_title("Seed anchors at the primary cell", fontsize=9)
    axes[0].set_ylim(0, 105)
    b = axes[1].bar(labs, [p["pool"] for p in pool], color=cols, width=0.55, zorder=3)
    b[1].set_hatch("//"); b[2].set_hatch("xx")
    for i, p in enumerate(pool):
        axes[1].text(i, p["pool"] + 250, p["pool_text"], ha="center", fontsize=9, fontweight="bold")
    axes[1].set_title("Placebo pool anchors at e = 15", fontsize=9)
    axes[1].set_ylim(0, 12000)
    for ax in axes:
        hgrid(ax, "y")
    fig.tight_layout()
    save(fig, "fig_h1_power",
         "Why the locked test is underpowered: seed anchors eligible at the primary cell and size of the placebo pool at e = 15, by window (the locked-test window is 16 days long).",
         ["results/threshold_sweep.md", "results/validation_run.md", "results/locked_test_run.md (section headers and fitted-coefficient lines)"],
         "Two bar charts: seed anchors 70, 83 and 49 and pool anchors 10,131, 9,851 and 2,087 for the development, validation and locked-test windows.")


def f_spec2b():
    t = N["h1"]["specificity_2b"][0]
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.8))
    ms = [r["cells"][0] for r in t["rows"]]
    for j, (ci_, lab, col, mk) in enumerate(((3, "own anchor", BLUE, "o"), (4, "other seed anchors", ORANGE, "s"), (5, "matched placebo anchors", MUTED, "D"))):
        axes[0].plot(range(3), [fnum(r["cells"][ci_]) for r in t["rows"]], marker=mk, color=col, lw=1.2, ms=6, label=lab, markeredgecolor=INK, markeredgewidth=0.4)
    axes[0].axhline(0.5, color=INK2, lw=0.8, ls="--")
    axes[0].text(0.0, 0.505, "0.5 = no tendency", fontsize=7, ha="left", color=INK2)
    axes[0].set_ylim(0.48, 0.72)
    axes[0].set_xticks(range(3)); axes[0].set_xticklabels([f"m = {m}" for m in ms])
    axes[0].set_ylabel("mean before-share on second-half events")
    axes[0].legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1)
    axes[0].set_title("Group's before-share", fontsize=9)
    for j, (ci_, lab, col, mk) in enumerate(((6, "own minus other seed anchors", ORANGE, "s"), (7, "own minus placebos", MUTED, "D"))):
        for i, r in enumerate(t["rows"]):
            m = re.match(r"([+\-][\d.]+) \(([+\-][\d.]+), ([+\-][\d.]+)\)", r["cells"][ci_])
            v, lo, hi = map(float, m.groups())
            axes[1].errorbar(i + (j - 0.5) * 0.25, v, yerr=[[v - lo], [hi - v]], fmt=mk, color=col, ms=6, capsize=3, lw=1.4, markeredgecolor=INK, markeredgewidth=0.4, label=lab if i == 0 else None)
    axes[1].axhline(0, color=INK2, lw=0.8)
    axes[1].set_xticks(range(3)); axes[1].set_xticklabels([f"m = {m}" for m in ms])
    axes[1].set_ylim(-0.05, 0.085)
    axes[1].legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1)
    axes[1].set_title("Specificity (95% interval)", fontsize=9)
    for ax in axes:
        hgrid(ax, "y")
    fig.tight_layout()
    save(fig, "fig_h1_stage2b",
         "Stage 2b specificity on the development window (E, exploratory; 70 seed anchors, halves design): the recurring group is as early before placebo anchors as before its own anchor, and every specificity interval includes 0. Not run on the confirmatory windows (X-22).",
         ["results/specificity_2b.md"],
         "Two panels. Left: before-shares of about 0.65 to 0.69 for own, other-seed and placebo anchors, nearly identical. Right: differences own minus other and own minus placebo, all with intervals that include zero.")


# ============================================================================================ RQ-a results
SIGS = ["funder", "transfer", "bundle", "swap"]
SIGLAB = {"funder": "funder", "transfer": "transfer", "bundle": "bundle", "swap": "swap\n(labelled case)"}


def f_baselines():
    rows = [b for b in N["rqa"]["baselines"] if b["variant"].startswith("Primary results") and b["ratio"] == "10:1" and not b["score"].startswith("diff")]
    scores = [("naive shared-token count", "naive count", MUTED, "x"), ("B0 z", "B0", MAGENTA, "v"), ("A0 activity only", "A0", AQUA, "^"),
              ("S0 size only", "S0", YELLOW, "s"), ("AS0 activity and size", "AS0", BLUE, "o")]
    fig, axes = plt.subplots(1, 2, figsize=(W, 3.5), gridspec_kw={"width_ratios": [1.5, 1]}, sharey=True)
    for si, sig in enumerate(SIGS):
        for j, (sc, lab, col, mk) in enumerate(scores):
            b = next(r for r in rows if r["signal"] == sig and r["score"] == sc)
            y = si + (j - 2) * 0.15
            a = b["auc"]
            axes[0].errorbar(a["value"], y, xerr=[[a["value"] - a["lo"]], [a["hi"] - a["value"]]], fmt=mk, color=col, ms=5.5, capsize=2.5, lw=1.3, markeredgecolor=INK, markeredgewidth=0.3,
                             label=lab if si == 0 else None, zorder=3)
            axes[0].text(1.012, y, a["text"], va="center", fontsize=6.6, color=INK2)
            r1 = fnum(b["recall_1pct"])
            axes[1].plot(r1, y, marker=mk, color=col, ms=5.5, markeredgecolor=INK, markeredgewidth=0.3, ls="", zorder=3)
            axes[1].text(r1 + 0.012, y, b["recall_1pct"], va="center", fontsize=6.6, color=INK2)
    axes[0].axvline(0.5, color=INK2, lw=0.8, ls="--")
    axes[0].text(0.505, 3.62, "chance", fontsize=7, color=INK2)
    axes[0].set_xlim(0.4, 1.07)
    axes[0].set_yticks(range(4)); axes[0].set_yticklabels([SIGLAB[s] for s in SIGS])
    axes[0].invert_yaxis()
    axes[0].set_xlabel("AUC against hard co-trader negatives (95% interval)")
    axes[1].set_xlabel("recall at 1% false-positive rate")
    axes[1].set_xlim(-0.02, 0.42)
    for ax in axes:
        hgrid(ax, "x")
        for y in (0.5, 1.5, 2.5):
            ax.axhline(y, color=GRID, lw=0.6)
    axes[0].legend(loc="upper center", ncol=5, bbox_to_anchor=(0.82, 1.13), fontsize=7.8, columnspacing=1.0, handletextpad=0.2)
    fig.suptitle("RQ-a baselines on the development window (E; floor 5, deny-list, 10:1, 10,000 positives and 100,000 negatives per signal)", x=0.02, ha="left", fontsize=9.3, fontweight="bold", y=1.06)
    save(fig, "fig_rqa_baselines",
         "RQ-a baselines, first development read (E, exploratory): AUC with bootstrap interval over positive components, and recall at 1% false-positive rate, per signal for the naive shared-token count, B0, A0, S0 and AS0. Positives are pairs linked by a public signal (a proxy for common control, not proven same-owner); swap is the labelled small case.",
         ["results/baselines_dev_read.md (Primary results, 10:1)"],
         "Dot plots per signal. AS0 has the highest AUC for every signal (0.909 funder, 0.812 transfer, 0.781 bundle, 0.977 swap); B0 and the naive count lie between 0.52 and 0.65. Recall at 1 percent false-positive rate is 0.15 to 0.33 for AS0 and at most 0.11 for B0.")


def f_b0cov():
    t = N["rqa"]["b0_covered_only"][0]
    fig, ax = plt.subplots(figsize=(W, 2.9))
    for i, r in enumerate(t["rows"]):
        c = r["cells"]
        a = fnum(c[2]); m = re.match(r"([\d.]+) \(([\d.]+), ([\d.]+)\)", c[3]); b, lo, hi = map(float, m.groups()); nv = fnum(c[4])
        ax.plot(a, i - 0.22, marker="s", color=MUTED, ms=7, markeredgecolor=INK, markeredgewidth=0.4, ls="", label="(a) AUC of the bare indicator 'B0 score is defined'" if i == 0 else None)
        ax.errorbar(b, i, xerr=[[b - lo], [hi - b]], fmt="v", color=MAGENTA, ms=7, capsize=3, markeredgecolor=INK, markeredgewidth=0.4, label="(b) B0 z among pairs where it is defined" if i == 0 else None)
        ax.plot(nv, i + 0.22, marker="x", color=INK2, ms=7, ls="", label="naive shared-token count among the same pairs" if i == 0 else None)
        for x, y, tx in ((a, i - 0.22, c[2]), (b, i, m.group(1)), (nv, i + 0.22, c[4])):
            ax.text(x + 0.012, y, tx, va="center", fontsize=7.5, color=INK2)
    ax.axvline(0.5, color=INK2, lw=0.8, ls="--")
    ax.set_yticks(range(4)); ax.set_yticklabels([r["cells"][0].replace(" (labelled case)", "\n(labelled case)") for r in t["rows"]])
    ax.invert_yaxis()
    ax.set_xlim(0.2, 0.78)
    ax.set_xlabel("AUC (0.5 = chance)")
    hgrid(ax, "x")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=7.8, ncol=1)
    ax.set_title("Where B0's AUC comes from: coverage, not co-entry (development, E)", loc="left")
    save(fig, "fig_rqa_b0_coverage",
         "B0 coverage diagnostic (E, development): the bare indicator that a B0 score exists (at least 3 shared tokens) separates the classes about as well as B0 itself, while among covered pairs B0 is at or below chance. Co-trader negatives are co-early by construction.",
         ["results/b0_covered_only.md"],
         "Dot plot per signal: the defined-indicator AUC is 0.57 to 0.65; B0 among covered pairs is 0.25 funder, 0.42 transfer, 0.46 bundle and 0.47 swap; the naive count among covered pairs is 0.52 to 0.70.")


EVS = [("dev", "full", "development, out of fold: full", MUTED, "o"), ("dev", "restricted", "development, out of fold: co-trading-restricted", MUTED, "^"),
       ("val", "full", "validation hold-out: full", BLUE, "s"), ("val", "restricted", "validation hold-out: co-trading-restricted", BLUE, "^"),
       ("val", "wallet_disjoint", "validation hold-out: wallet-disjoint", DARKBLUE, "D")]


def f_b2_diff():
    fig, axes = plt.subplots(1, 2, figsize=(W, 4.3), sharey=True)
    for ax, fld, xl in zip(axes, ("d_auprc", "d_auc"), ("AUPRC difference: B2 minus best baseline", "AUC difference: B2 minus best baseline")):
        for si, sig in enumerate(SIGS):
            for j, (w, ev, lab, col, mk) in enumerate(EVS):
                k = key(f"rqa.{w}.C.{sig}.{ev}.{fld}")
                y = si + (j - 2) * 0.16
                ax.errorbar(k["value"], y, xerr=[[k["value"] - k["lo"]], [k["hi"] - k["value"]]], fmt=mk, color=col, ms=5.5, capsize=2.5, lw=1.3,
                            markeredgecolor=INK, markeredgewidth=0.3, label=lab if si == 0 else None, alpha=0.55 if sig == "swap" else 1, zorder=3)
                ax.text(k["hi"] + 0.008, y, k["text"], va="center", fontsize=6.6, color=INK2)
        ax.axvline(0, color=INK2, lw=0.9)
        ax.set_xlabel(xl)
        hgrid(ax, "x")
        for y in (0.5, 1.5, 2.5):
            ax.axhline(y, color=GRID, lw=0.6)
        ax.axhspan(2.5, 3.5, color=PALE, zorder=0)
    axes[0].set_yticks(range(4))
    axes[0].set_yticklabels(["funder", "transfer", "bundle\n(rests on SIZE,\nE-029)", "swap\n(labelled case;\nconstruction, X-27:\nnot a behavioural\nresult)"], fontsize=7.8)
    axes[0].invert_yaxis()
    axes[0].set_xlim(-0.02, 0.58); axes[1].set_xlim(-0.01, 0.31)
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.0, -0.14), ncol=2, fontsize=7.6)
    fig.suptitle("Configuration C (behaviour only): B2 against the best of A0, S0, AS0 on the same pairs (E, exploratory)", x=0.02, ha="left", fontsize=9.6, fontweight="bold", y=0.98)
    save(fig, "fig_rqa_b2_diff",
         "B2 minus the best label-free baseline (always AS0) in configuration C, with paired component-bootstrap 95% intervals: development out of fold (ratio about 3:1, optimistic by grid selection, X-25) and validation hold-out (10:1; one of 3 configurations chosen on validation, X-28), full, co-trading-restricted and wallet-disjoint. Exploratory; nothing here is confirmatory; the locked test has not been used. AUPRC levels are not comparable between the windows, differences are.",
         ["results/model_dev_read.md", "results/model_val_read.md"],
         "Interval plots of the AUPRC and AUC differences for funder, transfer, bundle and swap in five evaluations. All intervals lie above zero; validation full AUPRC differences are plus 0.334 funder, plus 0.406 transfer and plus 0.306 bundle.")


def f_b2_levels():
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.9), sharey=True)
    for ax, w, tl in zip(axes, ("dev", "val"), ("Development, out of fold (E)", "Validation hold-out (E; tuned on, X-28)")):
        for si, sig in enumerate(SIGS):
            a, b = key(f"rqa.{w}.C.{sig}.full.best_auc"), key(f"rqa.{w}.C.{sig}.full.b2_auc")
            ax.plot([a["value"], b["value"]], [si, si], color=INK2, lw=1.2, zorder=2, alpha=0.4 if sig == "swap" else 1)
            ax.plot(a["value"], si, marker="o", color="white", markeredgecolor=INK, ms=7, ls="", label="AS0 (label-free)" if si == 0 else None, zorder=3)
            ax.plot(b["value"], si, marker="o", color=BLUE, markeredgecolor=INK, markeredgewidth=0.4, ms=7, ls="", label="B2, configuration C" if si == 0 else None, zorder=3)
            ax.text(a["value"] - 0.008, si - 0.27, a["text"], ha="center", fontsize=7.5, color=INK2)
            ax.text(b["value"] + 0.004, si - 0.27, b["text"], ha="center", fontsize=7.5, fontweight="bold")
        ax.set_xlim(0.7, 1.02)
        ax.set_xlabel("AUC against hard co-trader negatives")
        ax.set_title(tl, fontsize=8.8)
        hgrid(ax, "x")
    axes[0].set_yticks(range(4)); axes[0].set_yticklabels([SIGLAB[s] for s in SIGS])
    axes[0].invert_yaxis()
    axes[0].set_ylim(3.5, -0.6)
    axes[0].legend(loc="lower left", fontsize=7.6)
    fig.tight_layout()
    save(fig, "fig_rqa_b2_levels",
         "AUC of B2 (configuration C, behaviour only) and of the best label-free baseline AS0 on the same pairs, full evaluation, development and validation. Swap is shown faded: its positives share one transaction, so it is not a test of behavioural linkability (X-27).",
         ["results/model_dev_read.md", "results/model_val_read.md (Full evaluation)"],
         "Dumbbell plots. Development: AS0 0.908, 0.806, 0.778, 0.978 against B2 0.966, 0.959, 0.871, 0.999. Validation: AS0 0.884, 0.739, 0.873, 0.949 against B2 0.965, 0.966, 0.962, 0.995, for funder, transfer, bundle, swap.")


def f_ablation():
    ab = [a for a in N["rqa"]["ablation"] if a["evaluation"] == "full" and a["cell"].startswith("C:")]
    groups = ["ACT", "SIZE", "STYLE", "OVERLAP", "TIMING", "LEADLAG", "SLOT", "EARLY", "TOD"]
    cells = ["C:funder", "C:transfer", "C:bundle", "C:swap"]
    def val(cell, variant):
        r = [a for a in ab if a["cell"] == cell and a["variant"] == variant]
        return r[0]["auc"] if r else None
    fig, axes = plt.subplots(2, 1, figsize=(W, 4.6))
    for ax, pref, tl in zip(axes, ("only", "without"), ("One group alone (AUC)", "Leave one group out (AUC)")):
        cols = ["baseline AS0", "all"] + [f"{pref} {g}" for g in groups]
        M = [[val(c, v) for v in cols] for c in cells]
        ax.imshow([[fnum(x) if x else float("nan") for x in r] for r in M], cmap=SEQ, vmin=0.35, vmax=1.0, aspect="auto")
        for i, r in enumerate(M):
            for j, x in enumerate(r):
                if x is None:
                    ax.text(j, i, "removed\n(matrix)", ha="center", va="center", fontsize=5.8, color=MUTED)
                    ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=True, fc=PALE, ec="white", hatch="///", lw=0))
                    ax.text(j, i, "removed\n(matrix)", ha="center", va="center", fontsize=5.8, color=INK2)
                else:
                    ax.text(j, i, x, ha="center", va="center", fontsize=8, color="white" if fnum(x) > 0.8 else INK, fontweight="bold" if j < 2 else "normal")
        ax.set_xticks(range(len(cols)))
        ax.set_xticklabels(["AS0\n(baseline)", "all\ngroups"] + groups, fontsize=7.6)
        ax.set_yticks(range(4)); ax.set_yticklabels([c + (" *" if c.endswith("swap") else "") for c in cells], fontsize=8)
        ax.axvline(1.5, color="white", lw=3)
        ax.set_title(tl, fontsize=9, loc="left")
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.text(0.02, -0.01, "* swap: every group alone gives AUC at least 0.985 because swap positives share one transaction (construction, X-27); not a behavioural result.", fontsize=7.5, color=INK2)
    fig.tight_layout()
    save(fig, "fig_rqa_ablation",
         "B2 group ablation on the development window (E, exploratory; out of fold, hyperparameters of the best E-028 configuration fixed), configuration C, full evaluation: AUC with one feature group alone and with one group left out, next to the AS0 baseline and the full model. TIMING, LEADLAG, SLOT and EARLY are removed by the leakage matrix where the label is swap or bundle.",
         ["results/ablation_dev_read.md (Full evaluation; cells C:funder, C:transfer, C:bundle, C:swap)"],
         "Two heat maps of AUC per cell and feature group. For funder and transfer, leaving any one group out costs at most about 0.03; SIZE alone reaches 0.933 and 0.910. For bundle, SIZE alone gives 0.855 and without SIZE the AUC is 0.783. For swap every group alone gives at least 0.985.")


def f_mechanism():
    t = N["rqa"]["ablation_mechanism"][0]
    feats = [(5, "same IQR of ln spend\n(abs P08 < 1e-9)"), (6, "same activity\n(abs P01 < 1e-9)"), (7, "hour-of-day cosine\nabove 0.999 (P29)")]
    fig, axes = plt.subplots(1, 3, figsize=(W, 2.9), sharey=True)
    sig4 = ["funder", "transfer", "bundle", "swap (labelled case)"]
    for ax, (ci_, tl) in zip(axes, feats):
        for i, s in enumerate(sig4):
            p = next(r for r in t["rows"] if r["cells"][0] == s and r["cells"][1] == "positives")["cells"][ci_]
            n = next(r for r in t["rows"] if r["cells"][0] == s and r["cells"][1] == "negatives")["cells"][ci_]
            ax.barh(i - 0.18, fnum(p), 0.34, color=BLUE, zorder=3, label="positives (signal-linked pairs)" if i == 0 else None)
            ax.barh(i + 0.18, fnum(n), 0.34, color=PALE, edgecolor=INK2, hatch="///", linewidth=0.5, zorder=3, label="negatives (hard co-traders)" if i == 0 else None)
            ax.text(fnum(p) + 2, i - 0.18, p, va="center", fontsize=7.5)
            ax.text(fnum(n) + 2, i + 0.18, n, va="center", fontsize=7.5, color=INK2)
        ax.set_title(tl, fontsize=8.3)
        ax.set_xlim(0, 118)
        ax.set_xlabel("share of pairs, %")
        hgrid(ax, "x")
    axes[0].set_yticks(range(4)); axes[0].set_yticklabels(["funder", "transfer", "bundle", "swap\n(labelled case)"])
    axes[0].invert_yaxis()
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2, fontsize=7.8)
    save(fig, "fig_rqa_mechanism",
         "Near-identical behaviour by signal and class (E-029 follow-up; development; counts from the saved pair table, 10,000 positives and 100,000 negatives per signal; no verify script). 96.4% of swap positives have a near-identical hour-of-day profile against 1.5% of negatives.",
         ["results/ablation_mechanism.md"],
         "Three bar panels of the share of pairs that are near-identical on one feature. Positives: same spend dispersion 33.5, 6.3, 30.8 and 71.3 percent; same activity 22.6, 7.8, 22.2 and 45.6 percent; hour-of-day cosine above 0.999 46.5, 35.1, 42.0 and 96.4 percent, for funder, transfer, bundle and swap. Negatives are about 1 to 2 percent throughout.")


def f_artefacts():
    fig, axes = plt.subplots(1, 2, figsize=(W, 3.0), sharey=True)
    sig4 = ["funder", "transfer", "bundle", "swap (labelled case)"]
    for ax, ci_, tl in zip(axes, (3, 4), ("Qualifying token excluded\n(the pair co-trades within 30 s)", "At least 3 shared tokens left\n(timing features defined)")):
        for i, s in enumerate(sig4):
            for j, (wk, wl, hatch, col) in enumerate((("pair_features_dev", "development", "", BLUE), ("pair_features_val", "validation", "//", LIGHTBLUE))):
                t = N["rqa"][wk][0]
                p = next(r for r in t["rows"] if r["cells"][0] == s and r["cells"][1] == "positives")["cells"][ci_]
                n = next(r for r in t["rows"] if r["cells"][0] == s and r["cells"][1] == "negatives")["cells"][ci_]
                y = i + (j - 0.5) * 0.36
                ax.barh(y, fnum(p), 0.32, color=col, hatch=hatch, edgecolor=DARKBLUE if hatch else col, linewidth=0.4, zorder=3, label=f"positives, {wl}" if i == 0 else None)
                ax.plot(fnum(n), y, marker="|", ms=13, markeredgewidth=2.2, color=ORANGE, ls="", zorder=4, label=f"negatives, {wl}" if (i == 0 and j == 0) else None)
                lab_ = p if ci_ == 3 else f"{p}  (neg. {n})"
                ax.text(fnum(p) + 1.5 if fnum(p) < 80 else fnum(p) - 1.5, y, lab_, va="center", ha="left" if fnum(p) < 80 else "right", fontsize=7.2, color=INK if fnum(p) < 80 or hatch else "white",
                        bbox=dict(fc="white", ec="none", pad=0.3) if (fnum(p) >= 80 and hatch) else None)
        ax.set_title(tl, fontsize=8.6)
        ax.set_xlim(0, 112)
        ax.set_xlabel("share of pairs, %")
        hgrid(ax, "x")
    axes[0].set_yticks(range(4)); axes[0].set_yticklabels(["funder", "transfer", "bundle", "swap\n(labelled case)"])
    axes[0].invert_yaxis()
    h, l = axes[0].get_legend_handles_labels()
    l = [x.replace("negatives, development", "negatives (orange tick; 100% in the left panel)") for x in l]
    axes[0].legend(h, l, loc="upper center", bbox_to_anchor=(1.0, -0.2), ncol=3, fontsize=7.6)
    save(fig, "fig_rqa_artefacts",
         "Construction artefact of the pair sets (P, preparation; counts only): the qualifying token is excluded for 100% of the hard negatives (they are co-traders by construction) but only for part of the positives, and timing features are defined far more often for positives. This is why the co-trading-restricted evaluation is mandatory.",
         ["results/pair_features_dev.md (section 1)", "results/pair_features_val.md (section 1)"],
         "Bar charts by signal for development and validation. Qualifying token excluded for positives: 57.8, 73.8, 76.8 and 98.9 percent on development and 49.5, 60.9, 86.2 and 96.5 percent on validation; negatives 100 percent. Timing features defined for 19 to 70 percent of positives and 4 to 35 percent of negatives.")


def f_nan():
    fig, ax = plt.subplots(figsize=(W, 2.8))
    feats = ["P16", "P17", "P22", "P23", "P26"]
    labs = ["P16\n(OVERLAP)", "P17 to P21\n(TIMING)", "P22\n(LEADLAG)", "P23\n(LEADLAG)", "P26\n(EARLY)"]
    series = [("pair_features_dev", 2, "positives, development", BLUE, ""), ("pair_features_dev", 3, "negatives, development", ORANGE, ""),
              ("pair_features_val", 2, "positives, validation", LIGHTBLUE, "//"), ("pair_features_val", 3, "negatives, validation", "#f6c3ad", "//")]
    for j, (wk, ci_, lab, col, hatch) in enumerate(series):
        t = N["rqa"][wk][1]
        vals = [next(r for r in t["rows"] if r["cells"][0] == f)["cells"][ci_] for f in feats]
        xs = [i + (j - 1.5) * 0.2 for i in range(len(feats))]
        ax.bar(xs, [fnum(v) for v in vals], 0.18, color=col, hatch=hatch, edgecolor=INK2, linewidth=0.3, label=lab, zorder=3)
        for x, v in zip(xs, vals):
            ax.text(x, fnum(v) + 1.5, v.replace("%", ""), ha="center", fontsize=6.6, rotation=90, va="bottom")
    ax.set_xticks(range(len(feats))); ax.set_xticklabels(labs)
    ax.set_ylabel("share of pairs with an undefined value, %")
    ax.set_ylim(0, 112)
    hgrid(ax, "y")
    ax.legend(ncol=4, fontsize=7.4, loc="upper center", bbox_to_anchor=(0.5, -0.2), columnspacing=1.0)
    ax.set_title("Undefined feature values by class (all other features: 0.0% undefined)", loc="left")
    save(fig, "fig_rqa_undefined",
         "Share of pairs with an undefined value per pair feature (P, preparation): features that need at least 3 shared tokens are undefined for most pairs and more often for negatives; P16 is undefined for 25.6% of development positives (wallets whose only token was the qualifying token, X-24). The models handle missing values natively; nothing is imputed.",
         ["results/pair_features_dev.md (section 2)", "results/pair_features_val.md (section 2)"],
         "Grouped bar chart of undefined shares for P16, the timing features, the two lead-lag features and P26, for positives and negatives on development and validation. Timing features are undefined for 61.8 percent of development positives and 83.7 percent of negatives.")


def f_transfer():
    fig, ax = plt.subplots(figsize=(W, 2.7))
    variants = [("pseudopair_transfer", "no filter", MUTED, "o"), ("pseudopair_transfer_denylist", "deny-list", LIGHTBLUE, "s"), ("pseudopair_transfer_templates", "deny-list + template filter", BLUE, "D")]
    sigs = ["funder (T1)", "transfer (T1)", "bundle (T2)", "swap (T1)"]
    for i, s in enumerate(sigs):
        for j, (wk, lab, col, mk) in enumerate(variants):
            tb = [t for t in N["rqa"][wk] if t["heading"] == s]
            y = i + (j - 1) * 0.24
            if not tb:
                ax.text(0.52, y, f"{lab}: only 10 linked pairs left, not evaluated", fontsize=7, va="center", color=INK2)
                continue
            c = tb[0]["rows"][0]["cells"]
            v = float(c[1]); lo, hi = map(float, c[2].split(" to "))
            ax.errorbar(v, y, xerr=[[v - lo], [hi - v]], fmt=mk, color=col, ms=6, capsize=3, lw=1.4, markeredgecolor=INK, markeredgewidth=0.4, label=lab if i == 0 else None, zorder=3)
            ax.text(1.005, y, c[1], va="center", fontsize=7.3, color=INK2)
    ax.axvline(0.5, color=INK2, lw=0.8, ls="--")
    ax.set_yticks(range(4)); ax.set_yticklabels(["funder", "transfer", "bundle", "swap"])
    ax.invert_yaxis()
    ax.set_xlim(0.45, 1.05)
    ax.set_ylim(3.5, -0.5)
    ax.set_xlabel("AUC against co-trader pairs (95% interval over positive clusters)")
    hgrid(ax, "x")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=7.6)
    ax.set_title("Proxy test: same-wallet model scored on cross-wallet linked pairs (validation, E)", loc="left")
    save(fig, "fig_rqa_transfer",
         "Exploratory proxy test (E-007): a behaviour-only model trained on same-wallet halves of the development window, scored on signal-linked pairs of the validation window (wallets with 40+ tokens) against co-trader pairs, without filter, with the deny-list and with deny-list and template filter. The swap tier collapses after the deny-list (748 pairs to 10). This test is part of the validation window's exposure (X-01).",
         ["results/pseudopair_transfer.md", "results/pseudopair_transfer_denylist.md", "results/pseudopair_transfer_templates.md"],
         "Interval plot: funder AUC 0.940, 0.940, 0.921; transfer 0.790, 0.805, 0.798; bundle 0.659, 0.771, 0.783 for the three variants; swap 0.681 without filter and not evaluated afterwards.")


def f_logs():
    fig, axes = plt.subplots(1, 2, figsize=(W, 3.3), gridspec_kw={"width_ratios": [1, 1.25]})
    order = ["exploration_log.csv", "validation_prep_log.csv", "validation_run_log.csv", "test_prep_log.csv", "test_run_log.csv", "rqa_validation_log.csv"]
    wcol = {"dev": MUTED, "val": BLUE, "test": ORANGE}
    for i, n in enumerate(order):
        L = N["logs"][n]
        b = axes[0].barh(i, L["rows"], color=wcol[L["windows"][0]], hatch={"dev": "", "val": "//", "test": "xx"}[L["windows"][0]], zorder=3)
        axes[0].text(L["rows"] + 30, i, f"{L['rows']:,}", va="center", fontsize=8.5, fontweight="bold")
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels([n.replace("_log.csv", "").replace("_", " ") + f"\n({N['logs'][n]['windows'][0]})" for n in order], fontsize=7.6)
    axes[0].invert_yaxis()
    axes[0].set_xlim(0, 2500)
    axes[0].set_xlabel("logged tests (rows)")
    axes[0].set_title("Rows per log file", fontsize=9)
    hgrid(axes[0], "x")
    bs = N["logs"]["exploration_log.csv"]["by_script"]
    phase = OrderedDict([("H1: sweep (v1 and v2.1)", ["threshold_sweep.py"]), ("H1: placebo diagnostics, scaling", ["placebo_diagnostics.py", "placebo_scaling.py"]),
                         ("H1: gap diagnostics, stage 2b", ["gap_diagnostics.py", "specificity_2b.py"]), ("RQ-a: B0 and coverage", ["b0_dev_read.py", "b0_covered_only.py"]),
                         ("RQ-a: A0, S0, AS0", ["baselines_dev_read.py"]), ("RQ-a: pair features", ["pair_features_dev_read.py"]),
                         ("RQ-a: B1 / B2 development read", ["model_dev_read.py"]), ("RQ-a: ablation, mechanism", ["ablation_dev_read.py", "ablation_mechanism_check.py"])])
    assert sum(bs.values()) == sum(bs[s] for v in phase.values() for s in v)
    for i, (k, v) in enumerate(phase.items()):
        tot = sum(bs[s] for s in v)
        axes[1].barh(i, tot, color=MUTED if k.startswith("H1") else BLUE, hatch="" if k.startswith("H1") else "..", zorder=3)
        axes[1].text(tot + 10, i, str(tot), va="center", fontsize=8.5)
    axes[1].set_yticks(range(len(phase))); axes[1].set_yticklabels(list(phase), fontsize=7.6)
    axes[1].invert_yaxis()
    axes[1].set_xlim(0, 800)
    axes[1].set_xlabel("rows in exploration_log.csv (development window)")
    axes[1].set_title("Development log by script group", fontsize=9)
    hgrid(axes[1], "x")
    fig.tight_layout()
    save(fig, "fig_logs",
         "Number of logged tests: rows per log file (left) and the composition of the development exploration log by producing script (right). The development count (1,921) is the correction family for any exploratory finding; exploratory tests of 4 to 8 Oct predate the log (X-20); the first, non-reproducible B0 run left 120 rows in it (X-14).",
         ["results/exploration_log.csv", "results/validation_prep_log.csv", "results/validation_run_log.csv", "results/test_prep_log.csv", "results/test_run_log.csv", "results/rqa_validation_log.csv"],
         "Two bar charts. Rows per log: exploration 1,921; validation preparation 102; validation run 118; test preparation 102; test run 118; RQ-a validation 84. The development log is made up of 693 sweep rows, 225 placebo-diagnostic rows, 21 diagnostic rows and 982 RQ-a rows.")


def f_milestones():
    ms = N["records"]["milestones"]
    def status(s):
        s = s.replace("*", "").lower()
        return "Done" if s.startswith("done") else "In progress" if s.startswith("in progress") else "On hold" if s.startswith("on hold") else \
            "Open" if s.startswith("open") else "Not started"
    order = ["Done", "In progress", "Open", "Not started", "On hold"]
    col = {"Done": AQUA, "In progress": BLUE, "Open": YELLOW, "Not started": "#ffffff", "On hold": PALE}
    hat = {"Done": "", "In progress": "//", "Open": "..", "Not started": "", "On hold": "xx"}
    by = OrderedDict((o, [m["cells"][0] for m in ms if status(m["cells"][4]) == o]) for o in order)
    fig, ax = plt.subplots(figsize=(W, 1.6))
    left = 0
    for o in order:
        n = len(by[o])
        if not n:
            continue
        ax.barh(0, n, left=left, color=col[o], hatch=hat[o], edgecolor=INK2, linewidth=0.8, height=0.6)
        ax.text(left + n / 2, 0, f"{o}: {n}\n" + ", ".join(by[o]), ha="center", va="center", fontsize=7.6, fontweight="bold" if o == "Done" else "normal",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
        left += n
    ax.set_xlim(0, left); ax.set_yticks([]); ax.set_xticks(range(0, left + 1))
    for s in ("left",):
        ax.spines[s].set_visible(False)
    ax.set_xlabel("milestones (M0 to M11 and MX)")
    ax.set_title("Milestone status on 10 October 2026", loc="left")
    save(fig, "fig_milestones",
         "Milestone status on 10 Oct 2026: M0 to M4 done; M5 and M7 in progress; M6 open; M8 to M11 not started; MX (optional and stretch) on hold.",
         ["docs/ROADMAP.md (Overview)"],
         "Stacked bar of thirteen milestones by status: five done, two in progress, one open, four not started and one on hold.")


def f_leakage():
    lm = N["records"]["leakage_matrix"]
    groups = ["ACT", "SIZE", "STYLE", "OVERLAP", "TOD", "TIMING", "LEADLAG", "SLOT", "EARLY"]
    feat = {"ACT": "P01-P04", "SIZE": "P05-P09", "STYLE": "P10-P12", "OVERLAP": "P13-P16", "TOD": "P29, P30", "TIMING": "P17-P21", "LEADLAG": "P22, P23", "SLOT": "P24, P25", "EARLY": "P26-P28"}
    sigs = ["swap", "bundle", "transfer", "funder"]
    row_clean, row_cont = lm["rows"][0]["cells"], lm["rows"][1]["cells"]
    def spec(g, sj):
        row = row_clean if g in row_clean[0] else row_cont
        return row[1 + sj].replace("*", "")
    only = {a["variant"].split()[1]: a["auc"] for a in N["rqa"]["ablation"] if a["evaluation"] == "full" and a["cell"] == "C:swap" and a["variant"].startswith("only")}
    fig, ax = plt.subplots(figsize=(W, 4.0))
    for i, g in enumerate(groups):
        for j, s in enumerate(sigs):
            v = spec(g, j)
            if v == "yes":
                fc, hatch, txt, tc = INK2, "", "contaminated:\nremoved in A, B, C", "white"
            elif s == "swap":
                fc, hatch, txt, tc = "#f6c3ad", "///", f"listed clean, but separates swap\nalone: AUC {only[g]} (X-27)", INK
            else:
                fc, hatch, txt, tc = "#d7f0e5", "", "clean (kept)", INK
            ax.add_patch(Rectangle((j, i), 1, 1, fc=fc, ec="white", lw=2, hatch=hatch))
            ax.text(j + 0.5, i + 0.5, txt, ha="center", va="center", fontsize=7.2, color=tc)
    ax.set_xlim(0, 4); ax.set_ylim(len(groups), 0)
    ax.set_xticks([x + 0.5 for x in range(4)]); ax.set_xticklabels([f"label signal:\n{s}" + ("\n(labelled case)" if s == "swap" else "") for s in sigs], fontsize=8.3)
    ax.xaxis.tick_top()
    ax.set_yticks([y + 0.5 for y in range(len(groups))]); ax.set_yticklabels([f"{g}  ({feat[g]})" for g in groups], fontsize=8.3)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(handles=[Patch(fc="#d7f0e5", label="clean by the specification"), Patch(fc=INK2, label="contaminated by construction: group removed"),
                       Patch(fc="#f6c3ad", hatch="///", label="matrix too lenient for swap (X-27): one-group-only AUC from the ablation")],
              loc="upper center", bbox_to_anchor=(0.45, -0.02), ncol=1, fontsize=7.8)
    save(fig, "fig_leakage_matrix",
         "Leakage matrix: which behaviour feature group is contaminated by which label signal (specification, section 5), with the swap caveat found by the ablation. The matrix was not changed after X-27 (swap is not a primary cell): swap stays the labelled small case, never pooled and never a headline. Edge features G01 to G06 are used only in configurations A and B, never from the label signal, and are inflated by the negative sampler (X-26).",
         ["docs/PAIR_FEATURES_SPEC.md section 5", "docs/DEVIATIONS.md (X-26, X-27)", "results/ablation_dev_read.md (C:swap, one-group-only rows)"],
         "Coloured grid of nine feature groups by four label signals. Timing, lead-lag, same-slot and early-entry groups are contaminated by swap and bundle and removed; all groups are clean for transfer and funder; the five groups listed clean for swap are hatched because each alone separates swap positives with AUC of at least 0.985.")


for fn in (d_pipeline, f_windows, d_h1, d_rqa, d_governance, f_leakage, d_gates, f_timeline, f_forward, f_decisions, f_milestones,
           f_h1_primary, f_h1_grid, f_h1_equiv, f_h1_secondaries, f_h1_null, f_h1_fit, f_h1_power, f_spec2b,
           f_transfer, f_baselines, f_b0cov, f_artefacts, f_nan, f_b2_levels, f_b2_diff, f_ablation, f_mechanism, f_logs):
    fn()
(FIG / "manifest.json").write_text(json.dumps(MANIFEST, indent=1), encoding="utf-8")
print(f"{len(MANIFEST)} figures written to {FIG}")
