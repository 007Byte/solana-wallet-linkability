"""The documents must stay mechanically consistent with the records (added 10 Oct 2026, D49, after narrative documents were found stale: DEVIATIONS X-29; reduced 20 Oct 2026, D60, when the documentation tree was simplified).
These tests cannot check that prose is true; they catch mechanical failures: a status date older than the latest ledger entry, a next-number that is wrong, a reference to a decision, deviation or experiment that does not exist,
a register entry marked done that still says pending, a document missing from the index, a milestone without its file. They no longer force the same number into many documents (the cause of the old audits)."""
import datetime as dt
import re

from wallet_linking import config

ROOT = config.REPO_ROOT
DOCS = ROOT / "docs"
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
NARRATIVE = ["STATUS.md", "ROADMAP.md", "PAPER_OUTLINE.md", "RESEARCH_PLAN.md", "METHODS_AND_STATISTICS.md", "RQA_WORDING.md", "TASKS.md"]


def _read(path):
    return path.read_text(encoding="utf-8")


def _max_decision():
    return max(int(x) for x in re.findall(r"^\| D(\d+) \|", _read(DOCS / "PHASES.md"), flags=re.M))


def _max_deviation():
    return max(int(x) for x in re.findall(r"^\| X-(\d{2}) \|", _read(DOCS / "DEVIATIONS.md"), flags=re.M))


def _max_experiment():
    return max(int(x) for x in re.findall(r"^\| E-(\d{3}) \|", _read(DOCS / "EXPERIMENT_REGISTER.md"), flags=re.M))


def test_next_decision_number_at_the_end_of_the_decision_log_follows_the_latest_decision():
    m = re.search(r"Next number D(\d+)", _read(DOCS / "PHASES.md"))
    assert m and int(m.group(1)) == _max_decision() + 1, f"PHASES.md says next is D{m.group(1) if m else '?'}, latest decision is D{_max_decision()}"


def test_next_deviation_number_follows_the_latest_deviation():
    m = re.search(r"Next number X-(\d+)", _read(DOCS / "DEVIATIONS.md"))
    assert m and int(m.group(1)) == _max_deviation() + 1


def test_status_is_not_older_than_the_latest_ledger_entry_and_stays_short():
    s = _read(DOCS / "STATUS.md")
    m = re.search(r"Last updated: (\d{1,2}) ([A-Z][a-z]{2}) (\d{4})", s)
    assert m, "STATUS.md has no 'Last updated: D Mon YYYY' line"
    stamp = dt.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
    latest = max(dt.date.fromisoformat(p.name[:10]) for p in (DOCS / "ledger" / "entries").glob("20*.md"))
    assert stamp >= latest, f"STATUS.md was last updated {stamp} but a ledger entry is dated {latest}"
    assert len(s.splitlines()) <= 80, "STATUS.md is a one-page live document (D60); move detail to the milestone file or the register"


def test_narrative_documents_cite_only_decisions_deviations_and_experiments_that_exist():
    dmax, xmax, emax = _max_decision(), _max_deviation(), _max_experiment()
    names = [DOCS / n for n in NARRATIVE] + sorted((DOCS / "milestones").glob("*.md"))
    for path in names:
        text = _read(path)
        for d in re.findall(r"\bD(\d{2})\b", text):
            assert int(d) <= dmax, f"{path.name} cites D{d}, latest decision is D{dmax}"
        for x in re.findall(r"\bX-(\d{2})\b", text):
            assert int(x) <= xmax, f"{path.name} cites X-{x}, latest deviation is X-{xmax}"
        for e in re.findall(r"\bE-(\d{3})\b", text):
            assert int(e) <= emax or path.name == "TASKS.md", f"{path.name} cites E-{e}, latest experiment is E-{emax}"


def test_register_entries_marked_done_have_a_result():
    s = _read(DOCS / "EXPERIMENT_REGISTER.md")
    for m in re.finditer(r"^### (E-\d{3}) ([^\n]*)\n(.*?)(?=^### |^## Template|\Z)", s, flags=re.M | re.S):
        eid, title, body = m.groups()
        if "(proposed)" in title or "(running)" in title:
            continue
        assert "**Result:** pending" not in body and "**Verified:** pending" not in body, f"{eid} is not marked proposed or running but still says pending"


def test_every_document_is_in_the_index_and_every_milestone_has_its_file():
    index = _read(DOCS / "README.md")
    missing = [p.name for p in sorted(DOCS.glob("*.md")) if p.name != "README.md" and p.name not in index]
    missing += [p.name + "/" for p in sorted(DOCS.iterdir()) if p.is_dir() and p.name not in ("__pycache__",) and p.name + "/" not in index]
    assert not missing, f"documents not listed in docs/README.md: {missing}"
    roadmap = _read(DOCS / "ROADMAP.md")
    for mid in re.findall(r"^\| (M\d+) \|", roadmap, flags=re.M):
        assert any(f"M{int(mid[1:]):02d}" in p.name for p in (DOCS / "milestones").glob("M*.md")), f"{mid} has no file in docs/milestones/"
