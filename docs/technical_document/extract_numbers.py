"""Step 1 of the technical-document build: read the repository record and write numbers.json.

Every number, interval, count and date that the document or a figure uses is read here from a file of the
repository (results/*.md, results/*_log.csv, docs/*.md) and stored with its source file and line. Nothing is
computed, re-rounded or estimated: values are kept as the exact strings of the source next to a parsed float
(the float is only used to position marks in charts). The build script and the figure script read
numbers.json and nothing else, so every figure and table is traceable.

Usage (from the repository root):  python docs/technical_document/extract_numbers.py

It also checks the anchors named in the brief (section 8) and stops if one differs from its source.
Read-only on the repository: it writes only docs/technical_document/numbers.json.
"""
import csv
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = ROOT / "results"
DOCS = ROOT / "docs"

NUM = r"[+\-]?\d[\d,]*\.?\d*"


def f(x):
    """Parsed float of a source string (for chart positions only)."""
    return float(str(x).replace(",", "").replace("+", "").replace("%", ""))


def read(path):
    return Path(path).read_text(encoding="utf-8")


def rel(path):
    return str(Path(path).resolve().relative_to(ROOT)).replace("\\", "/")


def md_tables(path):
    """All pipe tables of a markdown file with the heading (or bold line) above them and the line number."""
    out, head, lines = [], "", read(path).splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("#") or (ln.startswith("**") and ln.rstrip().endswith("**")):
            head = ln.strip("# *").strip()
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|\s*$", lines[i + 1]):
            header = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                rows.append({"line": j + 1, "cells": cells})
                j += 1
            out.append({"file": rel(path), "heading": head, "line": i + 1, "header": header, "rows": rows})
            i = j
            continue
        i += 1
    return out


def ci(cell):
    """'-0.193 (-0.265, -0.125)' or '+0.334 [+0.277, +0.388]' -> dict of exact strings and floats."""
    m = re.match(rf"\s*({NUM})\s*[\(\[]\s*({NUM})\s*(?:,|to)\s*({NUM})\s*[\)\]]", cell)
    if not m:
        m2 = re.match(rf"\s*({NUM})\s*$", cell)
        if m2:
            return {"text": m2.group(1), "value": f(m2.group(1))}
        return None
    return {"text": m.group(1), "value": f(m.group(1)), "lo_text": m.group(2), "lo": f(m.group(2)),
            "hi_text": m.group(3), "hi": f(m.group(3))}


# --------------------------------------------------------------------------------------------- H1 sweep files
def parse_sweep(path, window, status):
    """threshold_sweep.md (dev), validation_run.md, locked_test_run.md: every cell of the declared grid."""
    lines = read(path).splitlines()
    cells, fits, balance, sections, equiv, stab = [], [], [], [], [], []
    cur = None
    for n, ln in enumerate(lines, 1):
        m = re.match(r"### Fitted coefficients at e = (\d+) \(pool of ([\d,]+) anchors\): (.*)", ln)
        if m:
            for mm in re.finditer(rf"m = (\d): a ({NUM}), b_events ({NUM}), b_crowd ({NUM})", m.group(3)):
                fits.append({"e": int(m.group(1)), "m": int(mm.group(1)), "pool_text": m.group(2), "pool": f(m.group(2)),
                             "a": mm.group(2), "b_events": mm.group(3), "b_crowd": mm.group(4), "file": rel(path), "line": n})
        m = re.match(r"## e = (\d+), arm = (\w+): (\d+) KOL anchors, (\d+) with placebos, (\d+) with the full 4", ln)
        if m:
            cur = {"e": int(m.group(1)), "arm": m.group(2), "seed_anchors": int(m.group(3)), "with_placebos": int(m.group(4)),
                   "with_full_4": int(m.group(5)), "file": rel(path), "line": n}
            sections.append(cur)
        m = re.match(r"Size balance, KOL vs placebos .*: tokens (.*?); events (.*?); crowd (.*?)\.\s*$", ln)
        if m and cur:
            for q, g in zip(("tokens", "events", "crowd"), m.groups()):
                d = ci(g)
                d.update({"e": cur["e"], "arm": cur["arm"], "quantity": q, "file": rel(path), "line": n})
                balance.append(d)
        m = re.match(r"\| (size-adjusted residual|per-slot rate S\*|raw count log\(R \+ 1\)) \| (\d) \| (\d+) \| (.*?) \| (\d+)% \| (\d+) \|", ln)
        if m and cur:
            d = ci(m.group(4))
            stat = {"size-adjusted residual": "adjusted", "per-slot rate S*": "per_slot", "raw count log(R + 1)": "raw"}[m.group(1)]
            d.update({"window": window, "status": status, "e": cur["e"], "arm": cur["arm"], "m": int(m.group(2)), "statistic": stat,
                      "n": int(m.group(3)), "share_gt0_text": m.group(5) + "%", "seed": m.group(6), "file": rel(path), "line": n})
            cells.append(d)
        m = re.match(r"\| (\d+) \| (\w+) \| (\d) \| (.*?) \| ([\d.]+) \| (.*) \|\s*$", ln)
        if m and "fail" in ln + "pass" and re.search(r"pass|fail", ln):
            d = ci(m.group(4))
            pf = [c.strip() for c in m.group(6).split("|")]
            d.update({"window": window, "e": int(m.group(1)), "arm": m.group(2), "m": int(m.group(3)), "rho_min_text": m.group(5),
                      "rho_min": f(m.group(5)), "margins": dict(zip(["1.10", "1.15", "1.20", "1.25", "1.30", "1.40", "1.50"], pf)),
                      "file": rel(path), "line": n})
            equiv.append(d)
        m = re.match(r"\| (\d+) \| (\d) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([+\-][\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([+\-][\d.]+) \| (\w+) \|", ln)
        if m:
            stab.append({"e": int(m.group(1)), "m": int(m.group(2)), "b_events_test": m.group(3), "b_events_dev": m.group(4),
                         "b_events_val": m.group(5), "b_events_change": m.group(6), "b_crowd_test": m.group(7), "b_crowd_dev": m.group(8),
                         "b_crowd_val": m.group(9), "b_crowd_change": m.group(10), "flag": m.group(11), "file": rel(path), "line": n})
    txt = "\n".join(lines)
    cl = {}
    m = re.search(r"Primary cell .*?: \*\*(\w+)\*\*", txt)
    cl["primary_class"] = m.group(1)
    m = re.search(r"H1 outcome tier \(D21\): \*\*(\w+)\*\*", txt)
    cl["tier"] = m.group(1)
    m = re.search(r"Grid agreement over the 18 cells: ([\w\- ]+?)(?: \(all in one class\))?; classes (\{.*?\})", txt)
    cl["grid_agreement"] = m.group(1).strip()
    cl["grid_classes"] = json.loads(m.group(2).replace("'", '"'))
    m = re.search(r"holds (\d+) tests in total", txt)
    cl["log_rows_stated"] = int(m.group(1))
    cl["file"] = rel(path)
    return {"window": window, "status": status, "file": rel(path), "cells": cells, "fits": fits, "balance": balance,
            "sections": sections, "equivalence": equiv, "stability_vs_dev": stab, "classification": cl}


def parse_diag(path, window):
    """placebo_diagnostics.md / validation_prep.md / test_prep.md."""
    t = md_tables(path)
    txt = read(path)
    out = {"window": window, "file": rel(path)}
    m = re.search(r"Pool: ([\d,]+) eligible", txt)
    out["pool_e5_text"] = m.group(1)
    wb, null, bal, stab = [], [], [], []
    for tb in t:
        h = tb["header"]
        if h[:3] == ["e", "m", "pool anchors"]:
            for r in tb["rows"]:
                c = r["cells"]
                wb.append({"e": int(c[0]), "m": int(c[1]), "pool_text": c[2], "pool": f(c[2]), "zero_share_text": c[3], "zero_share": f(c[3]),
                           "sd_log_slot": c[4], "rel_change_text": c[5], "seed_eligible": int(c[6]), "file": tb["file"], "line": r["line"]})
        elif h[:2] == ["quantity", "n"]:
            for r in tb["rows"]:
                c = r["cells"]
                d = ci(c[2])
                d.update({"quantity": c[0], "n": int(c[1]), "file": tb["file"], "line": r["line"]})
                bal.append(d)
        elif h[:3] == ["e", "m", "KOL-like anchors per draw"]:
            for r in tb["rows"]:
                c = r["cells"]
                null.append({"e": int(c[0]), "m": int(c[1]), "n_per_draw": int(c[2]), "slot_mean": c[3], "slot_se": c[4], "slot_mde_ratio": c[5],
                             "slot_fpr": c[6], "adj_mean": c[7], "adj_se": c[8], "adj_mde_log": c[9], "adj_mde_ratio": c[10], "adj_fpr": c[11],
                             "file": tb["file"], "line": r["line"]})
        elif h[:3] == ["e", "m", "b_events dev"]:
            for r in tb["rows"]:
                c = r["cells"]
                stab.append({"e": int(c[0]), "m": int(c[1]), "b_events_dev": c[2], "b_events_win": c[3], "b_events_change": c[4],
                             "b_crowd_dev": c[5], "b_crowd_win": c[6], "b_crowd_change": c[7], "pool_text": c[8], "flag": c[9],
                             "file": tb["file"], "line": r["line"]})
    out.update({"well_behaved": wb, "null": null, "balance": bal, "stability": stab})
    m = re.search(r"holds (\d+) tests", txt)
    out["log_rows_stated"] = int(m.group(1))
    return out


# --------------------------------------------------------------------------------------------- RQ-a files
def parse_model(path, window):
    """model_dev_read.md / model_val_read.md: full, restricted, wallet-disjoint tables and the grid / choice table."""
    out = {"window": window, "file": rel(path), "rows": [], "grid": []}
    for tb in md_tables(path):
        h = tb["header"]
        if h[0] == "cell" and h[1] == "evaluated on":
            hd = tb["heading"].lower()
            ev = "restricted" if hd.startswith("restricted") else "wallet_disjoint" if hd.startswith("wallet-disjoint") else "full"
            for r in tb["rows"]:
                c = r["cells"]
                mb = re.match(r"(\w+) \(([\d.]+)\)", c[4])
                out["rows"].append({"window": window, "evaluation": ev, "cell": c[0], "config": c[0].split(":")[0], "signal": c[1],
                                    "positives_text": c[2], "positives": f(c[2]), "negatives_text": c[3], "negatives": f(c[3]),
                                    "best_baseline": mb.group(1), "best_auprc": mb.group(2), "b2_auprc": c[5], "d_auprc": ci(c[6]),
                                    "b2_auc": c[7], "best_auc": c[8], "d_auc": ci(c[9]), "b1_auprc": c[10], "naive_auprc": c[11],
                                    "file": tb["file"], "line": r["line"]})
        elif h[0] == "cell":
            for r in tb["rows"]:
                out["grid"].append({"header": h, "cells": r["cells"], "file": tb["file"], "line": r["line"]})
    m = re.search(r"holds (\d+) tests in total", read(path))
    out["log_rows_stated"] = int(m.group(1))
    return out


def parse_ablation(path):
    out = []
    ev = "full"
    lines = read(path).splitlines()
    cell = sig = None
    for n, ln in enumerate(lines, 1):
        if ln.startswith("## Restricted evaluation"):
            ev = "restricted"
        m = re.match(r"\*\*([ABC]:\w+), evaluated on (\w+)\*\*", ln)
        if m:
            cell, sig = m.group(1), m.group(2)
        m = re.match(r"\| ((?:baseline|without|only) \w+|all) \| (\d+) \| ([\d.]+) \| ([\d.]+) \|", ln)
        if m and cell:
            out.append({"evaluation": ev, "cell": cell, "signal": sig, "variant": m.group(1), "features": int(m.group(2)),
                        "auc": m.group(3), "auprc": m.group(4), "file": rel(path), "line": n})
    return out


def parse_baselines(path):
    """baselines_dev_read.md and b0_dev_read.md: rows of the score tables with the variant heading."""
    out = []
    for tb in md_tables(path):
        if tb["header"][:3] != ["signal", "ratio", "score"]:
            continue
        for r in tb["rows"]:
            c = r["cells"]
            d = {"variant": tb["heading"], "signal": c[0].replace(" (labelled case)", ""), "ratio": c[1], "score": c[2], "auc": ci(c[3]),
                 "auprc": c[4], "recall_1pct": c[5], "pairs": c[6], "file": tb["file"], "line": r["line"]}
            if len(c) > 7:
                d["coverage"] = c[7]
            out.append(d)
    return out


def generic(path):
    return md_tables(path)


# --------------------------------------------------------------------------------------------- record documents
def parse_register():
    s = read(DOCS / "EXPERIMENT_REGISTER.md")
    idx = {}
    for m in re.finditer(r"^\| (E-\d{3}) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|\s*$", s, flags=re.M):
        idx[m.group(1)] = {"id": m.group(1), "date": m.group(2), "title": m.group(3).strip("* "), "class": m.group(4).strip("* "),
                           "serves": m.group(5), "window": m.group(6), "status": m.group(7)}
    for m in re.finditer(r"^### (E-\d{3}) ([^\n]*)\n(.*?)(?=^### |^## Template|\Z)", s, flags=re.M | re.S):
        body = m.group(3)
        rec = idx[m.group(1)]
        rec["record_title"] = m.group(2)
        rec["line"] = s[:m.start()].count("\n") + 1

        def field(name, b=body):
            mm = re.search(r"\*\*" + name + r"[^*]*\*\*:?\s*(.*?)(?=\s\*\*[A-Z][A-Za-z /\-]*(?:\([^)]*\))?:?\*\*|\n- \*\*|\Z)", b, flags=re.S)
            return mm.group(1).strip() if mm else ""
        rec["question"] = field("Q:")
        rec["method"] = field("Method:")
        results = re.findall(r"\*\*Result[^*]*\*\*:?\s*(.*?)(?=\s\*\*(?:Meaning|Verified|Files|Commit|Related)[^*]*\*\*|\n- \*\*|\Z)", body, flags=re.S)
        rec["result"] = " || ".join(r.strip() for r in results)
        rec["meaning"] = field("Meaning:")
        rec["verified"] = field("Verified:")
        rec["files"] = field("Files:")
        rec["related"] = field("Related:")
    return list(idx.values())


def parse_pipe_rows(path, pattern, ncols):
    s = read(path)
    rows = []
    for n, ln in enumerate(s.splitlines(), 1):
        if re.match(pattern, ln):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows.append({"line": n, "cells": cells[:ncols] if ncols else cells})
    return rows


def parse_plan_v2_decisions():
    """D1 to D11 live in the Word plan v2; read with pandoc when it is installed, otherwise report a gap."""
    p = DOCS / "plan-documents" / "Transparency_Shadow_Detailed_Plan_v2.docx"
    try:
        txt = subprocess.run(["pandoc", str(p), "-t", "plain", "--wrap=none"], capture_output=True, text=True, check=True).stdout
    except Exception as exc:  # pragma: no cover
        return {"error": str(exc), "rows": []}
    rows = []
    for m in re.finditer(r"^\s*(D\d{1,2})\s{2,}(.*?)\s{2,}(AGREED|PROVISIONAL|OPEN[^\n]*?)\s{2,}([^\n]*)$", txt, flags=re.M):
        rows.append({"id": m.group(1), "decision": m.group(2).strip(), "status": m.group(3).strip(), "hard_to_reverse": m.group(4).strip()})
    return {"file": rel(p), "rows": rows}


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()


def main():
    N = {"meta": {}, "h1": {}, "rqa": {}, "data": {}, "records": {}, "logs": {}, "key": []}
    N["meta"] = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "commit": git("rev-parse", "HEAD"), "commit_short": git("rev-parse", "--short", "HEAD"),
        "commit_date": git("log", "-1", "--format=%ad", "--date=format:%Y-%m-%d %H:%M %z"),
        "commit_subject": git("log", "-1", "--format=%s"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "commit_count": int(git("rev-list", "--count", "HEAD") or 0),
        "tags": [dict(zip(("tag", "commit", "date"), ln.split("|"))) for ln in git(
            "for-each-ref", "--format=%(refname:short)|%(objectname:short)|%(creatordate:format:%Y-%m-%d %H:%M)", "refs/tags").splitlines()],
        "commits": [dict(zip(("commit", "date", "subject"), ln.split("|", 2))) for ln in git(
            "log", "--format=%h|%ad|%s", "--date=format:%Y-%m-%d %H:%M").splitlines()],
    }

    # ---- H1
    N["h1"]["dev"] = parse_sweep(RES / "threshold_sweep.md", "development", "E")
    N["h1"]["val"] = parse_sweep(RES / "validation_run.md", "validation", "C")
    N["h1"]["test"] = parse_sweep(RES / "locked_test_run.md", "locked test", "C")
    N["h1"]["diag_dev"] = parse_diag(RES / "placebo_diagnostics.md", "development")
    N["h1"]["diag_val"] = parse_diag(RES / "validation_prep.md", "validation")
    N["h1"]["diag_test"] = parse_diag(RES / "test_prep.md", "locked test")
    for name in ("placebo_scaling", "gap_diagnostics", "specificity_2b", "null_power_check", "early_entry_profile", "kol_anchored_test"):
        N["h1"][name] = generic(RES / f"{name}.md")

    # ---- RQ-a
    N["rqa"]["model_dev"] = parse_model(RES / "model_dev_read.md", "development")
    N["rqa"]["model_val"] = parse_model(RES / "model_val_read.md", "validation")
    N["rqa"]["ablation"] = parse_ablation(RES / "ablation_dev_read.md")
    N["rqa"]["baselines"] = parse_baselines(RES / "baselines_dev_read.md")
    N["rqa"]["b0"] = parse_baselines(RES / "b0_dev_read.md")
    for name in ("b0_covered_only", "pair_features_dev", "pair_features_val", "ablation_mechanism", "pseudopair_linkability",
                 "pseudopair_transfer", "pseudopair_transfer_denylist", "pseudopair_transfer_templates", "feature_ablation"):
        N["rqa"][name] = generic(RES / f"{name}.md")
    for name in ("baselines_dev_read", "pair_features_dev", "pair_features_val"):
        m = re.search(r"^([\d,]+ (?:eligible wallets|pair rows).*)$", read(RES / f"{name}.md"), flags=re.M)
        N["rqa"][name + "_header_line"] = m.group(1)

    # ---- data, filters, audits
    for name in ("dataset_summary", "signal_gate", "denylist_summary", "denylist_summary_test", "template_filter_summary",
                 "template_filter_v2_summary", "lookahead_audit_real", "kol_overlap"):
        tabs = generic(RES / f"{name}.md")
        if name == "kol_overlap":  # keep the list-level table only; the per-wallet table is not needed and is not copied
            tabs = [t for t in tabs if t["header"][0] == "list"]
        N["data"][name] = tabs
    N["data"]["provenance_text"] = read(RES / "provenance.md")
    N["data"]["validation_summary"] = read(RES / "data_validation.txt").strip().splitlines()[-1]
    N["data"]["windows"] = re.findall(r'"(\w+)": \(_ts\("([\d-]+)"\), _ts\("([\d-]+)"\)\)', read(ROOT / "src/wallet_linking/eval/splits.py"))

    # ---- logs (row counts and composition; never the content of a wallet-level table)
    for p in sorted(RES.glob("*_log.csv")):
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        by_script, by_test, by_day = {}, {}, {}
        for r in rows:
            by_script[r["script"]] = by_script.get(r["script"], 0) + 1
            by_test[r["script"] + ":" + r["test"]] = by_test.get(r["script"] + ":" + r["test"], 0) + 1
            by_day[r["when_utc"][:10]] = by_day.get(r["when_utc"][:10], 0) + 1
        N["logs"][p.name] = {"rows": len(rows), "by_script": by_script, "by_test": by_test, "by_day_utc": by_day,
                             "windows": sorted({r["window"] for r in rows}), "first_utc": rows[0]["when_utc"], "last_utc": rows[-1]["when_utc"],
                             "file": rel(p)}

    # ---- record documents
    R = N["records"]
    R["experiments"] = parse_register()
    R["deviations"] = parse_pipe_rows(DOCS / "DEVIATIONS.md", r"^\| X-\d{2} \|", 8)
    R["decisions"] = parse_pipe_rows(DOCS / "PHASES.md", r"^\| D\d+ \|", 3)
    R["decisions_plan_v2"] = parse_plan_v2_decisions()
    R["gates"] = parse_pipe_rows(DOCS / "PHASES.md", r"^\| G[\w\- ()]*\|", 3)
    R["phases"] = parse_pipe_rows(DOCS / "PHASES.md", r"^\| P\d ", 5)
    R["weekly_log"] = parse_pipe_rows(DOCS / "PHASES.md", r"^\| \d \(", 6)
    R["milestones"] = parse_pipe_rows(DOCS / "ROADMAP.md", r"^\| M[\dX]+ \|", 5)
    R["roadmap_detail"] = {m.group(1): m.group(3).strip() for m in re.finditer(
        r"^### (M[\dX]+(?: and M\d+)?) ([^\n]*)\n(.*?)(?=^### |^## |\Z)", read(DOCS / "ROADMAP.md"), flags=re.M | re.S)}
    R["roadmap_titles"] = {m.group(1): m.group(2).strip() for m in re.finditer(
        r"^### (M[\dX]+(?: and M\d+)?) ([^\n]*)\n", read(DOCS / "ROADMAP.md"), flags=re.M)}
    R["tasks"] = parse_pipe_rows(DOCS / "TASKS.md", r"^\| (?:W\d-\d+|S\d|E1) \|", 7)
    R["hypotheses"] = parse_pipe_rows(DOCS / "RESEARCH_PLAN.md", r"^\| \*\*H\d", 6)
    R["exposure"] = parse_pipe_rows(DOCS / "RESEARCH_PLAN.md", r"^\| (?:Development|Validation|Locked test) \|", 4)
    R["test_families"] = [r for r in md_tables(DOCS / "RESEARCH_PLAN.md") if r["header"][0] == "Family"][0]
    R["claims"] = parse_pipe_rows(DOCS / "PAPER_OUTLINE.md", r"^\| C\d+", 5)
    R["status_register"] = [t for t in md_tables(DOCS / "STATUS.md") if t["header"][0] == "What"][0]
    R["results_index"] = [t for t in md_tables(RES / "README.md")]
    R["pair_features"] = [t for t in md_tables(DOCS / "PAIR_FEATURES_SPEC.md") if t["header"][0] == "ID"]
    R["leakage_matrix"] = [t for t in md_tables(DOCS / "PAIR_FEATURES_SPEC.md") if t["header"][0] == "Feature group"][0]
    R["h1_side_by_side"] = [t for t in md_tables(DOCS / "H1_WORDING.md") if t["header"][0] == "Window"][0]
    R["rqa_wording"] = [t for t in md_tables(DOCS / "RQA_WORDING.md") if t["header"][0] == "Claim"][0]
    R["standards"] = [t for t in md_tables(DOCS / "RECORD_KEEPING_STANDARD.md")]
    R["ledger"] = []
    for p in sorted((DOCS / "ledger" / "entries").glob("20*.md")):
        s = read(p)
        R["ledger"].append({"file": rel(p), "title": s.splitlines()[0].lstrip("# ").strip(),
                            "when": re.search(r"\*\*When:\*\* ([\d\- :]+)", s).group(1).strip(),
                            "who": re.search(r"\*\*Who:\*\* (.*)", s).group(1).strip(),
                            "task": re.search(r"\*\*Task:\*\* (.*)", s).group(1).strip()})
    R["tests"] = {p.name: len(re.findall(r"^def test_", read(p), flags=re.M)) for p in sorted((ROOT / "tests").glob("test_*.py"))}
    R["code_lines"] = {rel(p): len(read(p).splitlines()) for p in sorted(list((ROOT / "src").rglob("*.py")) + list((ROOT / "scripts").glob("*.py")))}
    R["quotes"] = {
        "h1_4b": re.search(r'## 4b\..*?\n("At equal size.*?established\.")', read(DOCS / "H1_WORDING.md"), flags=re.S).group(1),
        "h1_4c": re.search(r'Locked test, worded by the protocol: (".*?in every cell\.")', read(DOCS / "H1_WORDING.md"), flags=re.S).group(1),
        "h1_scope": re.search(r'## 2\. Scope sentence.*?\n(".*?")', read(DOCS / "H1_WORDING.md"), flags=re.S).group(1).replace("\n", " "),
        "rqa_status": re.search(r'\*\*How to say the RQ-a result\*\*.*?: (".*?has not been used\.")', read(DOCS / "STATUS.md"), flags=re.S).group(1),
        "umbrella": re.search(r"Umbrella question \(EVAL_SPEC section 1\): \*(.*?)\*", read(DOCS / "RESEARCH_PLAN.md"), flags=re.S).group(1),
        "contribution": re.search(r"## 1\. One-sentence contribution\n(.*?)\n", read(DOCS / "RESEARCH_PLAN.md")).group(1),
    }

    # ---- named key numbers (the ones quoted in prose); each carries value, interval, n, source, status
    K = N["key"]

    def key(kid, d, unit, status, window, label, n=None):
        e = {"id": kid, "text": d["text"], "value": d["value"], "unit": unit, "status": status, "window": window, "label": label,
             "source_file": d.get("file"), "source_line": d.get("line")}
        for a in ("lo_text", "hi_text", "lo", "hi"):
            if a in d:
                e[a] = d[a]
        e["n"] = n if n is not None else d.get("n")
        K.append(e)
        return e

    def cell(w, e, arm, m, stat="adjusted"):
        return next(c for c in N["h1"][w]["cells"] if (c["e"], c["arm"], c["m"], c["statistic"]) == (e, arm, m, stat))

    for w, lab in (("dev", "development"), ("val", "validation"), ("test", "locked test")):
        st = N["h1"][w]["status"]
        for stat in ("adjusted", "per_slot", "raw"):
            key(f"h1.{w}.primary.{stat}", cell(w, 15, "events", 5, stat), "log ratio", st, lab, f"H1 primary cell (e=15, m=5, events arm), {stat}")
        key(f"h1.{w}.crowd.adjusted", cell(w, 15, "crowd", 5), "log ratio", st, lab, "H1 crowd arm at e=15, m=5, adjusted")
        d = next(x for x in N["h1"]["diag_" + w]["null"] if (x["e"], x["m"]) == (15, 5))
        key(f"h1.{w}.mde", {"text": d["adj_mde_ratio"], "value": f(d["adj_mde_ratio"]), "file": d["file"], "line": d["line"]}, "ratio",
            "A" if w == "dev" else "P", lab, "MDE of the adjusted statistic at the primary cell", n=d["n_per_draw"])
        key(f"h1.{w}.null_se", {"text": d["adj_se"], "value": f(d["adj_se"]), "file": d["file"], "line": d["line"]}, "log ratio",
            "A" if w == "dev" else "P", lab, "SE of the null contrast at the primary cell")
        q = next(x for x in N["h1"][w]["equivalence"] if (x["e"], x["arm"], x["m"]) == (15, "events", 5))
        key(f"h1.{w}.rho_min", {"text": q["rho_min_text"], "value": q["rho_min"], "file": q["file"], "line": q["line"]}, "ratio", st, lab,
            "smallest equivalence margin supported at the primary cell")

    def mrow(w, cellname, sig, ev):
        return next(r for r in N["rqa"]["model_" + w]["rows"] if (r["cell"], r["signal"], r["evaluation"]) == (cellname, sig, ev))

    for w, lab in (("dev", "development (out of fold)"), ("val", "validation (hold-out)")):
        for sig in ("funder", "transfer", "bundle", "swap"):
            for ev in ("full", "restricted") + (("wallet_disjoint",) if w == "val" else ()):
                r = mrow(w, "C:" + sig, sig, ev)
                d = dict(r["d_auprc"], file=r["file"], line=r["line"])
                key(f"rqa.{w}.C.{sig}.{ev}.d_auprc", d, "AUPRC difference (B2 minus best of A0/S0/AS0)", "E", lab,
                    f"B2 minus best label-free baseline, configuration C, {sig}, {ev}", n=int(r["positives"]))
                d = dict(r["d_auc"], file=r["file"], line=r["line"])
                key(f"rqa.{w}.C.{sig}.{ev}.d_auc", d, "AUC difference", "E", lab, f"B2 minus best baseline AUC, C, {sig}, {ev}", n=int(r["positives"]))
                for nm in ("b2_auc", "best_auc", "b2_auprc", "best_auprc"):
                    key(f"rqa.{w}.C.{sig}.{ev}.{nm}", {"text": r[nm], "value": f(r[nm]), "file": r["file"], "line": r["line"]}, nm.split("_")[1].upper(),
                        "E", lab, f"{nm}, C, {sig}, {ev}", n=int(r["positives"]))
    for b in N["rqa"]["baselines"]:
        if b["variant"].startswith("Primary results") and b["ratio"] == "10:1" and b["auc"] and not b["score"].startswith("diff"):
            sc = b["score"].split()[0] if b["score"][0] in "ASB" else "naive"
            key(f"rqa.dev.base.{b['signal']}.{sc}.auc", dict(b["auc"], file=b["file"], line=b["line"]), "AUC", "E", "development",
                f"{b['score']} against hard co-trader negatives, {b['signal']}")
    for name, logd in N["logs"].items():
        key("log." + name, {"text": str(logd["rows"]), "value": logd["rows"], "file": logd["file"], "line": None}, "rows", "log",
            ",".join(logd["windows"]), "rows in " + name)
    key("count.experiments", {"text": str(len(R["experiments"])), "value": len(R["experiments"]), "file": "docs/EXPERIMENT_REGISTER.md", "line": None},
        "records", "record", "n/a", "experiments in the register")
    key("count.deviations", {"text": str(len(R["deviations"])), "value": len(R["deviations"]), "file": "docs/DEVIATIONS.md", "line": None},
        "rows", "record", "n/a", "deviations")
    dmax = max(int(r["cells"][0][1:]) for r in R["decisions"])
    key("count.latest_decision", {"text": f"D{dmax}", "value": dmax, "file": "docs/PHASES.md", "line": None}, "id", "record", "n/a", "latest decision")

    # ---- anchors of the brief (section 8): stop if one differs
    def chk(cond, msg):
        if not cond:
            sys.exit("ANCHOR CHECK FAILED: " + msg)
    kv = {k["id"]: k for k in K}
    a = kv["h1.val.primary.adjusted"]
    chk((a["text"], a["lo_text"], a["hi_text"], a["n"]) == ("-0.193", "-0.265", "-0.125", 83), "validation primary cell")
    chk((N["h1"]["val"]["classification"]["primary_class"], N["h1"]["val"]["classification"]["tier"]) == ("deficit", "none"), "validation class")
    a = kv["h1.test.primary.adjusted"]
    chk((a["text"], a["lo_text"], a["hi_text"], a["n"]) == ("-0.230", "-0.421", "-0.056", 49), "locked-test primary cell")
    chk(N["h1"]["test"]["classification"]["primary_class"] == "deficit", "locked-test class")
    for sig, exp in (("funder", ("+0.334", "+0.277", "+0.388")), ("transfer", ("+0.406", "+0.184", "+0.491")), ("bundle", ("+0.306", "+0.275", "+0.336"))):
        a = kv[f"rqa.val.C.{sig}.full.d_auprc"]
        chk((a["text"], a["lo_text"], a["hi_text"]) == exp, f"B2 minus AS0 validation C {sig}")
        chk(mrow("val", "C:" + sig, sig, "full")["best_baseline"] == "AS0", f"best baseline is AS0 for {sig}")
    chk(N["logs"]["exploration_log.csv"]["rows"] == 1921, "dev log rows")
    chk(len(R["experiments"]) == 29 and len(R["deviations"]) == 29 and dmax == 49, "register / deviations / decisions counts")
    N["meta"]["anchors_checked"] = True

    (HERE / "numbers.json").write_text(json.dumps(N, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"numbers.json written: {len(K)} named numbers; H1 cells {sum(len(N['h1'][w]['cells']) for w in ('dev', 'val', 'test'))}; "
          f"experiments {len(R['experiments'])}, deviations {len(R['deviations'])}, decisions D12..D{dmax} + {len(R['decisions_plan_v2']['rows'])} from plan v2; "
          f"commit {N['meta']['commit_short']}")


if __name__ == "__main__":
    main()
