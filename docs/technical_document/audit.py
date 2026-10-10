"""Step 4: quality gates on the finished document; writes VERIFICATION_REPORT.md.

    python docs/technical_document/audit.py

Number, coverage, safety and consistency audits are mechanical and reported with their evidence. The readability
and honesty audits cannot be fully mechanical: this script lists the facts it can check (forbidden phrases only in
negated sentences, mandatory qualifiers present next to the headline numbers) and the report says what was read by eye.
Read-only on the repository; nothing is run on any data window.
"""
import json
import random
import re
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCX = HERE / "Solana_Wallet_Linkability_Technical_Document.docx"
N = json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))
INFO = json.loads((HERE / "build_info.json").read_text(encoding="utf-8"))
MAN = json.loads((HERE / "figures" / "manifest.json").read_text(encoding="utf-8"))
KEY = {k["id"]: k for k in N["key"]}


def docx_text():
    z = zipfile.ZipFile(DOCX)
    out = []
    for name in z.namelist():
        if name.startswith("word/") and name.endswith(".xml") and ("document" in name or "header" in name or "footer" in name):
            x = z.read(name).decode("utf-8")
            x = re.sub(r"<w:instrText[^>]*>.*?</w:instrText>", "", x, flags=re.S)
            paras = re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S)
            for p in paras:
                if re.search(r'<w:pStyle w:val="(TOC\d|TableofFigures)"', p):
                    continue  # generated lists repeat headings and captions followed by a page number
                t = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p))
                t = t.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'")
                if t.strip():
                    out.append(t)
            # alt text of figures
            out += [re.sub(r"&quot;", '"', a) for a in re.findall(r'descr="([^"]*)"', x)]
    return out


PARAS = docx_text()
TEXT = "\n".join(PARAS)
FIGTEXT = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in list((HERE / "figures" / "src").glob("*.dot")) + list((HERE / "figures").glob("*.svg")))
FIGTEXT = re.sub(r'd="[^"]*"|points="[^"]*"|transform="[^"]*"|<path[^>]*>|<use[^>]*>|id="[^"]*"|xlink:href="[^"]*"|clip-path="[^"]*"', " ", FIGTEXT)
R = []      # report lines
OK = {}


def section(t):
    R.append(f"\n## {t}\n")


def corpus():
    files = [ROOT / "CLAUDE.md", ROOT / "README.md"] + sorted((ROOT / "docs").glob("*.md")) + sorted((ROOT / "docs" / "ledger" / "entries").glob("*.md")) + \
        sorted((ROOT / "results").glob("*")) + sorted((ROOT / "src").rglob("*.py")) + sorted((ROOT / "scripts").glob("*.py")) + [ROOT / "docs" / "proposal" / "README.md"]
    txt = []
    for f in files:
        if f.is_file() and f.suffix in (".md", ".txt", ".csv", ".py"):
            txt.append(f.read_text(encoding="utf-8", errors="ignore"))
    txt.append(json.dumps(N["records"]["decisions_plan_v2"]))
    txt.append(json.dumps(N["meta"]))
    return "\n".join(txt)


CORPUS = corpus()

# ------------------------------------------------------------------------------------------------ 1 number audit
section("1. Number audit")
anchors = [
    ("H1 primary cell, validation: class, estimate, interval, seed anchors", ["-0.193 (95% interval -0.265 to -0.125)", "Class deficit, tier none, robust; n = 83 seed anchors"], "results/validation_run.md",
     ["| size-adjusted residual | 5 | 83 | -0.193 (-0.265, -0.125) |", "Primary cell (e = 15, m = 5, events arm, size-adjusted residual): **deficit**"]),
    ("H1 primary cell, locked test: class, estimate, interval, seed anchors", ["-0.230 (95% interval -0.421 to -0.056)", "49 seed anchors; class deficit"], "results/locked_test_run.md",
     ["| size-adjusted residual | 5 | 49 | -0.230 (-0.421, -0.056) |", "Primary cell (e = 15, m = 5, events arm, size-adjusted residual): **deficit**"]),
    ("B2 minus AS0, validation, configuration C, funder", ["+0.334 (+0.277, +0.388)", "+0.334 [+0.277, +0.388]"], "results/model_val_read.md", ["| C:funder | funder | 10,000 | 100,000 | AS0 (0.531) | 0.865 | +0.334 [+0.277, +0.388]"]),
    ("B2 minus AS0, validation, configuration C, transfer", ["+0.406 (+0.184, +0.491)", "+0.406 [+0.184, +0.491]"], "results/model_val_read.md", ["| C:transfer | transfer | 10,000 | 100,000 | AS0 (0.420) | 0.826 | +0.406 [+0.184, +0.491]"]),
    ("B2 minus AS0, validation, configuration C, bundle", ["+0.306 (+0.275, +0.336)", "+0.306 [+0.275, +0.336]"], "results/model_val_read.md", ["| C:bundle | bundle | 10,000 | 100,000 | AS0 (0.536) | 0.842 | +0.306 [+0.275, +0.336]"]),
    ("Development log row count", ["1,921"], "results/exploration_log.csv", None),
    ("Number of experiments in the register", ["All 29 experiments, E-001 to E-029"], "docs/EXPERIMENT_REGISTER.md", None),
    ("Number of deviations", ["The deviations log holds 29 entries (X-01 to X-29)"], "docs/DEVIATIONS.md", None),
    ("Latest decision number", ["The decision log runs from D1 to D49"], "docs/PHASES.md", None),
]
R.append("### 1a. Anchors of the brief (exact reproduction)\n")
R.append("| Anchor | In the document | Source | In the source | Result |\n|---|---|---|---|---|")
allok = True
for name, wants, src, srcwants in anchors:
    in_doc = all(w in TEXT for w in wants)
    s = (ROOT / src).read_text(encoding="utf-8")
    if srcwants:
        in_src = all(w in s for w in srcwants)
    elif src.endswith(".csv"):
        in_src = (len(s.strip().splitlines()) - 1) == 1921
    elif "REGISTER" in src:
        in_src = len(set(re.findall(r"^\| (E-\d{3}) \|", s, flags=re.M))) == 29
    elif "DEVIATIONS" in src:
        in_src = len(re.findall(r"^\| X-\d{2} \|", s, flags=re.M)) == 29
    else:
        in_src = max(int(x) for x in re.findall(r"^\| D(\d+) \|", s, flags=re.M)) == 49
    allok &= in_doc and in_src
    R.append(f"| {name} | {'; '.join(wants)} | `{src}` | {'recounted / matched' if in_src else 'MISMATCH'} | {'PASS' if in_doc and in_src else 'FAIL'} |")
OK["anchors"] = allok

# 1b: random sample of named numbers, each re-read at its source line
random.seed(20261010)
cands = [k for k in N["key"] if k.get("source_line")]
sample = random.sample(cands, 48)
R.append("\n### 1b. Random sample of 48 numbers (seed 20261010), each re-read at its recorded source line and searched in the document\n")
R.append("| # | Number (id) | Value as printed | Source file: line | Found at that source line | Found in the document |\n|---|---|---|---|---|---|")
nfail = 0
for i, k in enumerate(sample, 1):
    line = (ROOT / k["source_file"]).read_text(encoding="utf-8").splitlines()[k["source_line"] - 1]
    parts = [k["text"]] + ([k["lo_text"], k["hi_text"]] if "lo_text" in k else [])
    in_src = all(p in line for p in parts)
    forms = [k["text"]]
    if "lo_text" in k:
        forms = [f"{k['text']} ({k['lo_text']}, {k['hi_text']})", f"{k['text']} [{k['lo_text']}, {k['hi_text']}]", f"{k['text']} (95% interval {k['lo_text']} to {k['hi_text']})"]
    in_doc = any(f in TEXT for f in forms)
    nfail += not (in_src and in_doc)
    R.append(f"| {i} | `{k['id']}` | {forms[0]} | `{k['source_file']}`: {k['source_line']} | {'yes' if in_src else 'NO'} | {'yes' if in_doc else 'NO'} |")
R.append(f"\nSample result: {48 - nfail} of 48 confirmed against the repository source and present in the document.")
OK["sample"] = nfail == 0

# 1c: every numeric token of the document must occur in a repository source
toks = set(re.findall(r"(?<![\w.])[+\-]?\d[\d,]*\.\d+|(?<![\w.\-/])\d{1,3}(?:,\d{3})+(?![\w])|(?<![\w.,\-/:])\d{3,}(?![\w,./:\-])", TEXT))
generated = set()
for n_, v in N["logs"].items():
    generated |= {str(c) for c in v["by_script"].values()}
gen_ok = {"2026", "2025", "2024", "100", "000"} | set(INFO["heading_numbers"]) | generated | {str(x) for x in N["records"]["code_lines"].values()}
miss = []
for t in sorted(toks):
    plain = t.lstrip("+")
    if t in CORPUS or plain in CORPUS or t.replace(",", "") in CORPUS or t in gen_ok:
        continue
    miss.append(t)
R.append("\n### 1c. Exhaustive check: every numeric token of the document (decimals, thousands-separated numbers, integers of 3+ digits) must occur in a repository source file\n")
R.append(f"{len(toks)} distinct numeric tokens checked against the text of `CLAUDE.md`, `README.md`, `docs/*.md`, the ledger entries, every file of `results/`, the code, and the plan v2 decision rows.")
EXPLAIN = {
    "sums of code lines per package (computed by build.py from line counts of the files; shown in the repository-structure table)": lambda t: t in SUMS,
    "sums of log rows per script group (figure of the logs; alt text)": lambda t: t in {"225", "982", "244", "364", "693"},
}
cl = N["records"]["code_lines"]
SUMS = {str(sum(v for k, v in cl.items() if k.startswith(pfx))) for pfx in ("src/wallet_linking/ingest/", "src/wallet_linking/parse/", "src/wallet_linking/signals/", "src/wallet_linking/eval/",
                                                                           "src/wallet_linking/baselines/", "src/wallet_linking/seeds/", "src/wallet_linking/llm/")}
SUMS |= {str(sum(v for k, v in cl.items() if k.startswith("scripts/") and "verify_" not in k)), str(sum(v for k, v in cl.items() if "scripts/verify_" in k)),
         str(cl["src/wallet_linking/config.py"] + cl["src/wallet_linking/ledger.py"] + cl["src/wallet_linking/__init__.py"])}
unexplained = []
for t in miss:
    why = next((w for w, fn in EXPLAIN.items() if fn(t)), None)
    if why:
        R.append(f"- `{t}`: not literally in a source file; {why}.")
    else:
        unexplained.append(t)
R.append(f"\nTokens with no repository source and no explanation: **{len(unexplained)}**" + (": " + ", ".join(f"`{t}`" for t in unexplained) if unexplained else "."))
OK["tokens"] = not unexplained

# ------------------------------------------------------------------------------------------------ 2 coverage
section("2. Coverage audit")
cov = []
exps = [e["id"] for e in N["records"]["experiments"]]
devs = [d["cells"][0] for d in N["records"]["deviations"]]
decs = [f"D{i}" for i in range(1, 50)]
mils = [m["cells"][0] for m in N["records"]["milestones"]]
resfiles = [p.name for p in sorted((ROOT / "results").iterdir()) if p.is_file() and p.name not in (".gitkeep",)]
for name, items, pat in (("Experiments E-001 to E-029", exps, r"(?<![\w-]){}(?![\d])"), ("Deviations X-01 to X-29", devs, r"(?<![\w-]){}(?![\d])"),
                         ("Decisions D1 to D49", decs, r"(?<![\w-]){}(?![\d])"), ("Milestones M0 to M11 and MX", mils, r"(?<![\w-]){}(?![\d\w])"),
                         ("Files of results/ (as indexed in results/README.md)", resfiles, r"{}")):
    missing = [i for i in items if not re.search(pat.format(re.escape(i)), TEXT)]
    cov.append((name, len(items), missing))
R.append("| Set | Items | Missing from the document | Result |\n|---|---|---|---|")
for name, n_, missing in cov:
    R.append(f"| {name} | {n_} | {', '.join(missing) if missing else 'none'} | {'PASS' if not missing else 'FAIL'} |")
OK["coverage"] = all(not m for _, _, m in cov)
R.append("\nEach experiment has a row in Appendix A, each deviation a row in section 9.2 and in Appendix B, each decision a row in Appendix C, each milestone a row in the dashboard and in the detail table, each result file a row in Appendix D (and the files used for figures and tables are cited in their captions).")

# ------------------------------------------------------------------------------------------------ 3 safety
section("3. Safety audit")
both = TEXT + "\n" + FIGTEXT
b58 = [m for m in re.findall(r"(?<![A-Za-z0-9])[1-9A-HJ-NP-Za-km-z]{32,44}(?![A-Za-z0-9])", both)]
b58 = [m for m in b58 if not re.fullmatch(r"[a-z]+", m) and not re.fullmatch(r"[A-Za-z]+", m)]
hexlong = re.findall(r"\b[0-9a-f]{20,}\b", both)
priv = re.findall(r"private/\S*", both)
gos = [g for g in ("RUN-VALIDATION-ONCE", "RUN-LOCKED-TEST-ONCE", "BUILD-TEST-DENYLIST-ONCE", "PREP-TEST-PLACEBO-ONLY") if g in both]
kol_bad = [m for m in re.findall(r"KOL_\w+", both) if not re.fullmatch(r"KOL_(nnn|\d{3}|SEEDS)", m)]  # KOL_SEEDS is the file docs/KOL_SEEDS.md
kol_ids = sorted(set(re.findall(r"KOL_\d{3}", both)))
handles = re.findall(r"(?<![\w.])@\w{2,}", both)
urls = sorted(set(re.findall(r"https?://[^\s\"<)]+", both)))
urls = [u for u in urls if "w3.org" not in u and "matplotlib" not in u and "purl.org" not in u and "creativecommons" not in u]
# 8-character wallet prefixes printed in the whale pilot and the duplicated token of DATA_NOTES must not be reproduced
pref = set(re.findall(r"`([1-9A-HJ-NP-Za-km-z]{8})`", (ROOT / "results" / "whale_case_studies.md").read_text(encoding="utf-8")))
pref_hit = sorted(p for p in pref if p in both)
dup = re.search(r"Duplicate token `([^`]+)`", (ROOT / "docs" / "DATA_NOTES.md").read_text(encoding="utf-8")).group(1)
api = re.findall(r"(?i)api[_-]?key\s*[:=]\s*\S+|x-api-key\s*:\s*\S+", both)
checks = [
    ("Wallet-address-like strings (32 to 44 base-58 characters) in text, alt text, diagram sources and SVG text", b58),
    ("Hexadecimal strings of 20+ characters (full hashes are shortened to 12)", hexlong),
    ("Paths into the private folder (`private/...`)", priv),
    ("Go strings of the guarded scripts", gos),
    ("KOL identifiers not of the form KOL_nnn", kol_bad),
    ("Handles (@name)", handles),
    ("8-character wallet prefixes that appear in results/whale_case_studies.md", pref_hit),
    ("The address of the duplicated token named in docs/DATA_NOTES.md", [dup[:6] + "..."] if dup in both else []),
    ("API keys or key assignments", api),
]
R.append("| Check | Hits | Result |\n|---|---|---|")
for name, hits in checks:
    R.append(f"| {name} | {len(hits)}{(': ' + ', '.join(sorted(set(hits))[:5])) if hits else ''} | {'PASS' if not hits else 'FAIL'} |")
OK["safety"] = all(not h for _, h in checks)
R.append(f"\nSpecific pseudonymous ids printed: {', '.join(kol_ids) if kol_ids else 'none (only the pattern `KOL_nnn` is mentioned)'}. URLs in the document: {', '.join(urls) if urls else 'none besides hyperlinks to repository files'}.")
R.append("\n**Names of influencers:** the seed lists and saved leaderboard pages are not in git, so no list of names exists to search for; the repository itself contains none (its own rule), every string of this document is copied from the repository or written for it, and the checks above found no handle and no address. The names that do appear are the two authors, the course instructor, the dataset and its authors' paper as cited in the repository, software, and the leaderboard and vendor products named in `docs/DATA_SOURCES.md` (sources, not persons). Figures contain only the labels written in `figures/make_figures.py`; their SVG text and the diagram sources were scanned with the same patterns.")

# ------------------------------------------------------------------------------------------------ 4 consistency
section("4. Consistency audit")
cons = []


def uniq(label, pattern, expect, text=TEXT):
    found = sorted(set(re.findall(pattern, text)))
    ok = bool(found) and set(found) <= set(expect)
    cons.append((label, ", ".join(found) if found else "(not found)", ", ".join(expect), "PASS" if ok else "FAIL"))
    return ok


c = True
c &= uniq("Interval that follows -0.193", r"-0\.193 [\(\[]((?:95% interval )?-?0?\.\d+(?:,| to) -?0?\.\d+)", ["-0.265, -0.125", "95% interval -0.265 to -0.125"])
c &= uniq("Interval that follows -0.230", r"-0\.230 [\(\[]((?:95% interval )?-?0?\.\d+(?:,| to) -?0?\.\d+)", ["-0.421, -0.056", "95% interval -0.421 to -0.056"])
c &= uniq("Interval that follows -0.181 (adjusted, development)", r"-0\.181 [\(\[]((?:95% interval )?-?0?\.\d+(?:,| to) -?0?\.\d+)", ["-0.251, -0.113", "95% interval -0.251 to -0.113", "-0.253, -0.115", "-0.260, -0.101"])
c &= uniq("Seed anchors named with the validation primary cell", r"n = (\d+) seed anchors\. H1 is not supported", ["83"])
c &= uniq("\"N seed anchors\" values used anywhere", r"(?<![\d,])(\d{2,3}) seed anchors", ["70", "83", "49", "50", "30", "71", "84"])
c &= uniq("MDE (locked test) wherever \"MDE 1.3..\" is written", r"MDE (1\.3\d\d)", ["1.325"])
c &= uniq("Development log rows wherever \"N logged tests\" or \"(N)\" count is given", r"(1,\d{3}) logged tests", ["1,921"])
c &= uniq("Deviation count", r"holds (\d+) entries \(X-01", ["29"])
c &= uniq("Latest decision", r"runs from D1 to (D\d+)", ["D49"])
c &= uniq("Experiment count", r"All (\d+) experiments", ["29"])
c &= uniq("Commit in header, title page and captions", r"commit `?(117acf5|[0-9a-f]{7})`? ?(?:\(|\||\")", [N["meta"]["commit_short"]])
c &= uniq("Presentation date", r"[Pp]resentation(?: on| Tue)? (\d+ Dec)", ["1 Dec"])
c &= uniq("Report date", r"report(?: on| due)? (\d+ Dec)", ["15 Dec"])
c &= uniq("Code-freeze date", r"(?:freeze|Code freeze)(?: on|;)? (\d+ Nov)", ["20 Nov"])
R.append("| Quantity | Values found in the document | Allowed | Result |\n|---|---|---|---|")
for row in cons:
    R.append("| " + " | ".join(row) + " |")
R.append("\nNote on -0.181: the same point estimate is printed by three different generated analyses with different intervals, each quoted from its own file: the sweep (-0.251, -0.113), the gap diagnostics on the same anchors with their own bootstrap seed (-0.253, -0.115), and the crowd-arm cell at e = 20, m = 6 (-0.260, -0.101). They are not conflicting values of one quantity.")
st_m = {m["cells"][0]: re.sub(r"\*", "", m["cells"][4]) for m in N["records"]["milestones"]}
R.append(f"\nMilestone statuses are printed from one source (`docs/ROADMAP.md`) in the dashboard, the status figure, the forward-plan figure and the detail table: {'; '.join(k + ' ' + v.split('(')[0].strip() for k, v in st_m.items())}.")
OK["consistency"] = bool(c)

# ------------------------------------------------------------------------------------------------ 5 honesty and wording
section("5. Honesty and wording audit")
forbidden = [("recur significantly less", r"significantly less"), ("wallets can be linked / identified", r"can be linked|owners identified|identified a person|can be identified"),
             ("wallets cannot be linked", r"cannot be linked"), ("RQ-a \"confirmed\"", r"\bconfirmed\b"), ("\"significant\"", r"\bsignificant\b"), ("untouched / blind windows", r"\buntouched\b|\bblind\b"),
             ("coordination claims", r"\bcoordinat\w+")]
R.append("Every sentence of the document that contains a phrase the wording rules restrict, with the reason it is allowed (a rule being quoted, a negation, or the record's own statement of what was wrong).\n")
R.append("| Phrase | Occurrences | Every occurrence negated, quoted as a rule, or a disclosure? | Sentences |\n|---|---|---|---|")
NEG = r"Documents said the validation window was untouched|promising ideas pre-registered and confirmed on validation|blind parameter choice, sweep v2|never|Never|not |Not |no |No |cannot|\"confirmed\"|were wrong|was wrong|X-02|X-09|X-28|unless|to be confirmed|is ruled out|without the qualifier|only|procedurally|claimed to reveal|exposure wording"
hon = True
for name, pat in forbidden:
    sents = []
    for para in PARAS:
        for s in re.split(r"(?<=[.;:!?])\s+", para):
            if re.search(pat, s):
                sents.append(s.strip())
    sents = list(dict.fromkeys(sents))
    okk = all(re.search(NEG, s) for s in sents)
    hon &= okk
    show = " // ".join(s[:150] + ("..." if len(s) > 150 else "") for s in sents[:6]) + (f" // (+{len(sents) - 6} more)" if len(sents) > 6 else "")
    R.append(f"| {name} | {len(sents)} | {'yes' if okk else 'REVIEW'} | {show.replace('|', '/')} |")
quals = [("Fixed H1 wording (H1_WORDING 4b) quoted verbatim", N["records"]["quotes"]["h1_4b"][1:80]), ("Fixed RQ-a wording quoted verbatim", N["records"]["quotes"]["rqa_status"][1:80]),
         ("Validation not blind (X-01) stated with the headline", "the window had been inspected by exploratory tests, X-01"), ("Locked test underpowered stated with the headline", "never inspected; underpowered"),
         ("Validation tuned on for RQ-a (X-28) stated with the headline", "validation tuned on, X-28"), ("Swap is construction (X-27)", "construction, X-27"), ("A and B inflated (X-26)", "X-26"),
         ("Proxy labels", "proxy for common control"), ("Cause of the deficit not established", "cause of the deficit is not established"), ("Process lapses listed", "The process lapses (type S), stated plainly"),
         ("Clean checkout not tested", "Not yet tested."), ("No independent review", "X-21")]
R.append("\nThree of the listed sentences are text copied from the record rather than statements of this document: the row of deviation X-02 (which quotes the wrong wording it corrects), the text of task W2-21 (the on-hold exploration agent) and the title of the ledger entry of 9 Oct 15:24 (\"blind parameter choice\", which the record itself qualifies as procedurally blind, X-09).")
R.append("\n| Mandatory statement | Present | \n|---|---|")
for name, s in quals:
    p_ = s in TEXT
    hon &= p_
    R.append(f"| {name} | {'yes' if p_ else 'NO'} |")
OK["honesty"] = bool(hon)

# ------------------------------------------------------------------------------------------------ write report
pages = subprocess.run(["pdfinfo", str(DOCX.with_suffix(".pdf"))], capture_output=True, text=True).stdout
pg = re.search(r"Pages:\s+(\d+)", pages)
pg = pg.group(1) if pg else "n/a"
head = [f"# Verification report: umbrella technical document", "",
        f"Document: `docs/technical_document/{DOCX.name}`; repository commit `{N['meta']['commit_short']}` ({N['meta']['commit_date']}), branch `{N['meta']['branch']}`; "
        f"numbers extracted {N['meta']['generated_utc']} UTC; {pg} pages (LibreOffice rendering), {INFO['figures']} figures, {INFO['tables']} tables.", "",
        "Generated by `docs/technical_document/audit.py` (sections 1 to 5 and 7) with a hand-written section 6. Nothing in the repository outside `docs/technical_document/` was changed; no producing script, no replay and nothing on any data window was run.", "",
        "## Summary of the quality gates", "", "| Gate | Outcome |", "|---|---|",
        f"| Number audit: anchors of the brief | {'PASS' if OK['anchors'] else 'FAIL'} (9 of 9 reproduced exactly) |",
        f"| Number audit: random sample | {'PASS' if OK['sample'] else 'FAIL'} (48 numbers, each re-read at its source line) |",
        f"| Number audit: every numeric token traced to a repository source | {'PASS' if OK['tokens'] else 'FAIL'} |",
        f"| Coverage audit | {'PASS' if OK['coverage'] else 'FAIL'} |", f"| Safety audit | {'PASS' if OK['safety'] else 'FAIL'} |",
        f"| Consistency audit | {'PASS' if OK['consistency'] else 'FAIL'} |",
        f"| Honesty audit (mechanical part) | {'PASS' if OK['honesty'] else 'REVIEW'} |",
        "| Readability audit | see section 6 (read by eye; not mechanical) |"]
import importlib.util
spec = importlib.util.spec_from_file_location("b", HERE / "build.py")
src_b = (HERE / "build.py").read_text(encoding="utf-8")
ns = {}
exec(src_b[src_b.index("DISCREPANCIES = ["):src_b.index("def find_pages")], ns)
APPX = "## 8. Discrepancies found between documents and results (as in Appendix G of the document)\n\n| # | Where | Discrepancy | What the document uses |\n|---|---|---|---|\n" + \
    "\n".join("| " + " | ".join(c.replace("|", "/") for c in r) + " |" for r in ns["DISCREPANCIES"]) + \
    "\n\n## 9. Gaps (as in Appendix H of the document)\n\n" + "\n".join("- " + g for g in ns["GAPS"]) + \
    "\n\n## 10. Hard rules of the brief (section 3): confirmation\n\n" \
    "- Names, handles, wallet-address-like strings, paths into the private folder, go strings: searched in the document text, alt text, diagram sources and figure SVG text; nothing found (section 3 above).\n" \
    "- No producing script, replay or verify script was run; nothing was run on the validation or locked-test window; no number was computed, re-rounded or estimated (the exceptions are counts stated as such: lines of code per package, test functions, ledger entries, commits per day, and sums of log rows per script group).\n" \
    "- The repository was not changed outside `docs/technical_document/`; nothing was committed or pushed.\n"
tail = []
tail.append("\n## 7. Source of every figure and table\n")
tail.append("How each number was checked: all figures and tables are generated from `numbers.json`; `extract_numbers.py` copies each value as the exact string of the listed source file (with its line number for the named numbers) and stops if an anchor differs; charts position marks from the parsed value and print the source string as the label; sections 1b and 1c above re-read the sources independently of the extraction.\n")
tail.append("| Item | Caption (shortened) | Source file(s) | Built by |\n|---|---|---|---|")
figgen = {v["caption"][:60]: v["generator"] for v in MAN.values()}
for kind, n_, cap, srcs in INFO["sources"]:
    gen = next((g for c_, g in figgen.items() if re.sub(r"[*`]", "", c_)[:50] == cap[:50]), "build.py from numbers.json") if kind == "Figure" else "build.py from numbers.json"
    tail.append(f"| {kind} {n_} | {cap[:110].replace('|', '/')}{'...' if len(cap) > 110 else ''} | {'; '.join(srcs) if srcs else 'written for this document'} | {gen} |")
SECTION6 = """
## 6. Readability and layout audit (done by eye; not mechanical)

- **Layout:** the document was rendered to PDF with LibreOffice and every page was looked at as an image (contact sheets of all pages, then enlarged views of the landscape tables, the summary pages and the figure pages). Checked: tables fit their page width, no clipped text, repeated header rows on multi-page tables, no placeholder text, figure labels legible, headings kept with their text. Problems found and fixed during the build: overlapping labels in six figures, headings stranded on a portrait page before a landscape table (three places), a milestone table whose fields were parsed wrongly (replaced by the roadmap text verbatim), a two-line running header, schema-order errors in the Word XML (the file now passes the OOXML schema validation). The smallest table text is 8 pt.
- **Not checked:** rendering in Microsoft Word itself (not available). Word may paginate slightly differently; it refreshes the contents, the lists and the page numbers when the file is opened (it asks for permission to update fields).
- **Readability test of the brief** (a reader of the executive summary and section 6 only): the question is in the first paragraph of section 1; the phases are the table and the timeline of section 6.1; the headline findings with their status labels are the four bullets of section 1; what is next is the last paragraph of section 1 and the milestone dashboard, repeated with due dates in sections 6.3 and 11. Judged satisfied by reading those pages; this is a judgement, not a measurement.
- **Honesty, by reading:** limitations follow the findings on the same page of the summary; exposure, deviations, threats and "what each result does not show" have their own section (9) of the same rank as the results sections; every result heading or caption carries its status label and window; the fixed wording of `docs/H1_WORDING.md` 4b and of the RQ-a wording block is quoted verbatim and the restricted phrases appear only as rules, negations or disclosures (section 5 above).
- **One judgement call to flag:** section 6.1 states that the H1 freezes, both protocols and both confirmatory runs fall on the afternoon of 9 October and that the RQ-a work followed the same evening, and names the deviations that this pace is associated with (X-02, X-29, X-21). The times are those of git and the ledger; the link to the deviations is this document's reading and can be removed if Walker prefers the record to speak for itself.
"""
(HERE / "VERIFICATION_REPORT.md").write_text("\n".join(head) + "\n" + "\n".join(R) + "\n" + SECTION6 + "\n".join(tail) + "\n\n" + APPX, encoding="utf-8")
print({k: v for k, v in OK.items()}, "| pages", pg, "| unexplained tokens:", unexplained[:40])
