"""Figures for the final ACM paper (vector PDF). Usage: python make_figures_acm.py <data dir> <output dir>
The data dir is docs/paper_draft/figures (h1_grid.json, h1_null.json, ablation.json, secondary.json).

Adapted from draft_v4/make_figures.py (ACM two-column layout).

Reads only the data files in ../figures/ (h1_grid.json, h1_null.json, ablation.json,
secondary.json), which docs/paper_draft/figures/gen.py documents as parsed from the
results files named in each caption. No number is typed here except the anchor counts
of Figure 2 (70, 83, 49 from E-016, E-021, E-023), which the data files do not hold.

Run with the system Python (needs matplotlib only):  python make_figures.py
Writes PNGs (300 dpi) into ./figures/.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

import sys
DATA = sys.argv[1]
OUT = sys.argv[2]
from matplotlib import font_manager
FD = "/usr/share/texlive/texmf-dist/fonts/opentype/public/libertinus-fonts/"
for f in ("LibertinusSerif-Regular.otf", "LibertinusSerif-Bold.otf", "LibertinusSerif-Italic.otf"):
    try:
        font_manager.fontManager.addfont(FD + f)
    except (FileNotFoundError, OSError):
        pass  # falls back to DejaVu Serif where TeX Live's Libertinus fonts are not installed
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Libertinus Serif", "DejaVu Serif"],
    "pdf.fonttype": 3,
    "font.size": 7.5,
    "axes.titlesize": 7.5,
    "axes.labelsize": 7.5,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 300,
})
COL = 3.33  # ACM column width, inches
WIDE = 7.0  # ACM text width, inches
BLUE = "#1f5fa8"
GREY = "#8c8c8c"
LIGHT = "#c9c9c9"
WINDOWS = ["Development", "Validation", "Locked test"]
SHADE = {"Development": "#a9c4e6", "Validation": "#5b8fd0", "Locked test": "#1f5fa8"}


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


GRID = load("h1_grid.json")
NULL = load("h1_null.json")
ABL = load("ablation.json")
SEC = load("secondary.json")


def cell(window, e, arm, m):
    rows = [d for d in GRID if d["window"] == window and d["e"] == e and d["arm"] == arm and d["m"] == m]
    assert len(rows) == 1, (window, e, arm, m)
    return rows[0]


def save(fig, name):
    fig.savefig(os.path.join(OUT, name.replace(".png", ".pdf")), bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


# ---------------------------------------------------------------- Figure 1
def fig_design():
    """Which window each question used, and how (exposure schematic)."""
    rows = ["H1 (RQ1)", "H2 (RQ2)", "H3 (RQ3)", "H4 (RQ4)"]
    cols = [("Development", "1 Dec 2024 to 14 Jan 2025"),
            ("Validation", "15 Jan to 13 Feb 2025"),
            ("Locked test", "14 Feb to 1 Mar 2025")]
    # (text lines, kind) with kind in confirm / explore / tuned / none
    cells = {
        (0, 0): (["Exploratory: grid, calibration,", "diagnostics; KOL contrast seen", "before rules were fixed (X-09)"], "explore"),
        (0, 1): (["Confirmatory single run (E-021)", "window inspected by earlier", "exploratory tests (X-01)"], "confirm"),
        (0, 2): (["Confirmatory single run (E-023)", "never inspected for H1;", "underpowered (49 anchors)"], "confirm"),
        (1, 0): (["Training and exploratory reads:", "baselines, features, B1, B2", "out of fold, ablation"], "explore"),
        (1, 1): (["Model choice (tuned on, X-28);", "sensitivity, offset and", "failure analysis"], "tuned"),
        (1, 2): (["Confirmatory single run (E-034)", "of the frozen model; then", "exploratory secondaries (E-036)"], "confirm"),
        (2, 0): (["not used"], "none"),
        (2, 1): (["Simulation on the frozen", "models, run once (E-042);", "exploratory (window exposed)"], "explore"),
        (2, 2): (["not touched"], "none"),
        (3, 0): (["Fine-tuning pairs and a", "wallet-disjoint stopping fold"], "explore"),
        (3, 1): (["Rehearsal (never logged), then", "one logged run (E-047);", "exploratory (window exposed)"], "explore"),
        (3, 2): (["not touched"], "none"),
    }
    style = {
        "confirm": dict(fc="#dce8f7", ec=BLUE, lw=1.1),
        "explore": dict(fc="#f2f2f2", ec=GREY, lw=0.6),
        "tuned": dict(fc="#fbefd9", ec="#b07a1e", lw=0.8),
        "none": dict(fc="white", ec=LIGHT, lw=0.6),
    }
    fig, ax = plt.subplots(figsize=(WIDE, 2.95))
    ax.set_xlim(0, 100)
    ax.set_ylim(-7.3, 36)
    ax.axis("off")
    x0, cw, gap = 13.5, 27.5, 1.3
    yt, rh, rgap = 23.5, 6.4, 0.9
    for j, (name, dates) in enumerate(cols):
        cx = x0 + j * (cw + gap) + cw / 2
        ax.text(cx, 34.6, name, ha="center", va="center", fontweight="bold", fontsize=8)
        ax.text(cx, 32.2, dates, ha="center", va="center", fontsize=7, color="#444444")
    for i, r in enumerate(rows):
        y = yt - i * (rh + rgap)
        ax.text(x0 - 1.0, y + rh / 2 - 0.4, r, ha="right", va="center", fontweight="bold", fontsize=7.5)
        for j in range(3):
            lines, kind = cells[(i, j)]
            x = x0 + j * (cw + gap)
            ax.add_patch(FancyBboxPatch((x, y - 0.4), cw, rh, boxstyle="round,pad=0,rounding_size=0.8",
                                        **style[kind]))
            n = len(lines)
            for k, line in enumerate(lines):
                yy = y - 0.4 + rh / 2 + (n - 1) * 0.95 - k * 1.9
                ax.text(x + cw / 2, yy, line, ha="center", va="center", fontsize=6.8,
                        color="#888888" if kind == "none" else "black")
    # legend
    lx, ly = x0, -2.7
    for kind, label in [("confirm", "confirmatory, one guarded run"), ("tuned", "used for model choice"),
                        ("explore", "exploratory"), ("none", "not used")]:
        ax.add_patch(FancyBboxPatch((lx, ly - 0.7), 2.4, 1.6, boxstyle="round,pad=0,rounding_size=0.3", **style[kind]))
        ax.text(lx + 3.1, ly + 0.1, label, va="center", fontsize=6.8)
        lx += 5.0 + len(label) * 0.8
    ax.text(x0, -5.9, "KOL seed lists are dated Feb to Mar 2025, after the development and validation windows (X-18).",
            ha="left", va="center", fontsize=6.6, style="italic", color="#444444")
    save(fig, "fig1_design.png")


# ---------------------------------------------------------------- Figure 2
def fig_h1_primary():
    anchors = {"Development": 70, "Validation": 83, "Locked test": 49}  # E-016, E-021, E-023
    role = {"Development": "exploratory", "Validation": "confirmatory", "Locked test": "confirmatory"}
    fig, ax = plt.subplots(figsize=(COL, 2.05))
    margin = 0.2231  # log 1.25
    for i, w in enumerate(WINDOWS):
        c = cell(w, 15, "events", 5)
        mde = [n for n in NULL if n["window"] == w and n["e"] == 15 and n["m"] == 5][0]["mde"]
        col = BLUE if role[w] == "confirmatory" else GREY
        ax.plot([i, i], [c["lo"], c["hi"]], color=col, lw=1.4, solid_capstyle="butt")
        ax.plot(i, c["mean"], "o", color=col, ms=4.5)
        ax.text(i + 0.1, c["mean"] + 0.03, f"{c['mean']:.3f}", va="center", fontsize=6.8)
        ax.text(i, -0.5, f"{w}\n{role[w]}\n{anchors[w]} anchors\nMDE ratio {mde:.3f}",
                ha="center", va="top", fontsize=6.4, linespacing=1.15)
    ax.axhline(0, color="black", lw=0.6)
    for y in (margin, -margin):
        ax.axhline(y, color=GREY, lw=0.6, ls=(0, (3, 2)))
    ax.text(2.45, margin + 0.012, "equivalence margin ±log 1.25", ha="right", va="bottom", fontsize=6.4, color="#555555")
    ax.set_xlim(-0.45, 2.75)
    ax.set_ylim(-0.48, 0.28)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_ylabel("size-adjusted log-ratio,\nanchors minus placebos")
    save(fig, "fig2_h1_primary.png")


# ---------------------------------------------------------------- Figure 3
def fig_h1_grid():
    fig, axes = plt.subplots(3, 1, figsize=(COL, 2.85), sharex=True, sharey=True)
    for ax, w in zip(axes, WINDOWS):
        k, n_def = 0, 0
        for arm in ("events", "crowd"):
            for e in (10, 15, 20):
                for m in (4, 5, 6):
                    c = cell(w, e, arm, m)
                    deficit = c["hi"] < 0
                    n_def += deficit
                    primary = arm == "events" and e == 15 and m == 5
                    col = BLUE if primary else "#555555"
                    ax.plot([k, k], [c["lo"], c["hi"]], color=col, lw=0.9)
                    ax.plot(k, c["mean"], "o", ms=3.2, color=col, mfc=col if deficit else "white", mew=0.8)
                    k += 1
            k += 1
        ax.axhline(0, color="black", lw=0.5)
        ax.set_title(f"{w}: deficit in {n_def} of 18 cells", loc="left", pad=2, fontsize=7)
        ax.set_ylim(-0.85, 0.12)
        ax.set_yticks([-0.8, -0.4, 0.0])
    ticks = []
    k = 0
    for arm in ("events", "crowd"):
        for e in (10, 15, 20):
            ticks.append((k + 1, f"e={e}"))
            k += 3
        k += 1
    axes[-1].set_xticks([t for t, _ in ticks])
    axes[-1].set_xticklabels([s for _, s in ticks])
    axes[-1].text(4, -1.27, "events arm (m = 4, 5, 6 within each e)", ha="center", fontsize=6.6, transform=axes[-1].transData)
    axes[-1].text(14, -1.27, "crowd arm", ha="center", fontsize=6.6, transform=axes[-1].transData)
    axes[1].set_ylabel("log-ratio")
    save(fig, "fig3_h1_grid.png")


# ---------------------------------------------------------------- Figure 4
def fig_ablation():
    sig = ["funder", "transfer", "bundle"]
    groups_all = ["ACT", "SIZE", "STYLE", "OVERLAP", "TIMING", "LEADLAG", "SLOT", "EARLY", "TOD"]
    heights = []
    for s in sig:
        gs = [g for g in groups_all if any(a["signal"] == s and a["group"] == g for a in ABL)]
        heights.append(len(gs))
    fig, axes = plt.subplots(3, 1, figsize=(COL, 3.2), sharex=True, gridspec_kw={"height_ratios": heights})
    for ax, s in zip(axes, sig):
        full = [a for a in ABL if a["signal"] == s and a["kind"] == "all"][0]["auc"]
        gs = [g for g in groups_all if any(a["signal"] == s and a["group"] == g for a in ABL)]
        for i, g in enumerate(gs):
            y = len(gs) - 1 - i
            only = [a for a in ABL if a["signal"] == s and a["group"] == g and a["kind"] == "only"]
            wo = [a for a in ABL if a["signal"] == s and a["group"] == g and a["kind"] == "without"]
            if only:
                ax.plot(only[0]["auc"], y, "o", color=BLUE, ms=3.6)
            if wo:
                ax.plot(wo[0]["auc"], y, "o", color=GREY, mfc="white", ms=3.6, mew=0.9)
        ax.axvline(full, color="black", lw=0.6, ls=(0, (3, 2)))
        ax.set_yticks(range(len(gs)))
        ax.set_yticklabels(list(reversed(gs)), fontsize=6.4)
        ax.set_title(f"{s}: full model AUC {full:.3f}", loc="left", pad=2, fontsize=7)
        ax.set_ylim(-0.7, len(gs) - 0.3)
        ax.grid(axis="x", color="#e6e6e6", lw=0.5)
    axes[-1].set_xlim(0.35, 1.0)
    axes[-1].set_xlabel("AUC (development, out of fold)")
    axes[0].plot([], [], "o", color=BLUE, ms=3.6, label="group alone")
    axes[0].plot([], [], "o", color=GREY, mfc="white", ms=3.6, label="all groups except it")
    axes[0].legend(loc="lower left", frameon=False, handletextpad=0.2, borderaxespad=0.1)
    save(fig, "fig4_ablation.png")


# ---------------------------------------------------------------- Appendix figures
def fig_rho():
    fig, ax = plt.subplots(figsize=(WIDE, 1.9))
    k = 0
    centers = []
    for arm in ("loose", "events", "crowd"):
        start = k
        for e in (10, 15, 20):
            for m in (4, 5, 6):
                for w in WINDOWS:
                    c = cell(w, e, arm, m)
                    ax.plot(k, c["rho"], "o", ms=3.2, color=SHADE[w])
                k += 1
            k += 0.6
        centers.append(((start + k - 0.6) / 2 - 0.5, f"{arm} arm"))
        k += 1.2
    ax.axhline(1.25, color=GREY, lw=0.7, ls=(0, (3, 2)))
    ax.set_xticks([c for c, _ in centers])
    ax.set_xticklabels([s + " (e = 10, 15, 20; m = 4, 5, 6)" for _, s in centers])
    ax.set_ylabel("smallest supported\nratio margin")
    for w in WINDOWS:
        ax.plot([], [], "o", color=SHADE[w], ms=3.2, label=w)
    ax.legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.1)
    ax.text(-0.6, 1.236, "declared margin 1.25", ha="left", va="top", fontsize=6.4, color="#555555")
    ax.set_ylim(1.1, 2.4)
    save(fig, "figA1_rho.png")


def fig_null():
    fig, ax = plt.subplots(figsize=(COL, 1.65))
    k = 0
    ticks = []
    for e in (10, 15, 20):
        for m in (4, 5, 6):
            for j, w in enumerate(WINDOWS):
                r = [n for n in NULL if n["window"] == w and n["e"] == e and n["m"] == m][0]
                ax.plot(k + (j - 1) * 0.22, r["fpr"], "o", ms=3.2, color=SHADE[w])
            ticks.append((k, f"{e}/{m}"))
            k += 1
        k += 0.5
    ax.axhline(5, color=GREY, lw=0.7, ls=(0, (3, 2)))
    ax.set_xticks([t for t, _ in ticks])
    ax.set_xticklabels([s for _, s in ticks], fontsize=6.2)
    ax.set_xlabel("grid cell (e/m)")
    ax.set_ylabel("false-positive rate (%)")
    ax.set_ylim(0, 11.5)
    for w in WINDOWS:
        ax.plot([], [], "o", color=SHADE[w], ms=3.2, label=w)
    ax.legend(ncol=3, frameon=False, loc="upper left", fontsize=6.4, columnspacing=0.8, handletextpad=0.2)
    save(fig, "figA2_null.png")


def fig_secondary():
    sig = ["funder", "transfer", "bundle"]
    order = ["floor 1", "floor 3", "floor 5 (primary)", "floor 10", "floor 1, template filter on",
             "floor 3, template filter on", "floor 5, template filter on", "floor 10, template filter on"]
    fig, axes = plt.subplots(3, 1, figsize=(COL, 3.2), sharex=True)
    for ax, s in zip(axes, sig):
        n0 = 0
        for i, v in enumerate(order):
            r = [x for x in SEC if x["signal"] == s and x["variant"] == v][0]
            y = len(order) - 1 - i
            primary = "primary" in v
            col = BLUE if primary else GREY
            zero = r["lo"] <= 0
            n0 += zero
            ax.plot([r["lo"], r["hi"]], [y, y], color=col, lw=1.0)
            ax.plot(r["mean"], y, "o", ms=3.4, color=col, mfc="white" if zero else col, mew=0.9)
        ax.axvline(0, color="black", lw=0.6)
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels(list(reversed([v.replace(", template filter on", " + filter") for v in order])), fontsize=6.2)
        ax.set_title(f"{s}: interval includes 0 in {n0} of 8 variants", loc="left", pad=2, fontsize=7)
        ax.grid(axis="x", color="#e6e6e6", lw=0.5)
    axes[-1].set_xlabel("AUPRC difference, B2 minus best baseline (full evaluation)")
    save(fig, "figA3_secondary.png")


if __name__ == "__main__":
    fig_design()
    fig_h1_primary()
    fig_h1_grid()
    fig_ablation()
    fig_rho()
    fig_null()
    fig_secondary()
    print("figures written to", OUT)
