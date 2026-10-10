import re

from wallet_linking import config

DOCS = config.REPO_ROOT / "docs"
RECORD = re.compile(r"^### (E-\d{3}) ([^\n]*)\n(.*?)(?=^### |^## Template|\Z)", re.M | re.S)


def _read(name):
    return (DOCS / name).read_text(encoding="utf-8")


def test_every_experiment_in_the_index_has_a_complete_record_and_vice_versa():
    s = _read("EXPERIMENT_REGISTER.md")
    index = set(re.findall(r"^\| (E-\d{3}) \|", s, flags=re.M))
    records = {m.group(1): m.group(3) for m in RECORD.finditer(s)}
    assert index and index == set(records), f"index and records differ: {sorted(index ^ set(records))}"
    for eid, body in records.items():
        assert "**Method:**" in body, f"{eid} lacks **Method:**"
        assert "**Result" in body, f"{eid} lacks **Result:**"
        assert "**Meaning:**" in body or "**Verified:**" in body or "**Files:**" in body, f"{eid} has no interpretation, verification or files"


def test_every_results_file_is_in_the_experiment_register_or_allowlisted():
    reg = _read("EXPERIMENT_REGISTER.md")
    allow = {"README.md", ".gitkeep", "provenance.md"}
    missing = []
    for f in sorted((config.REPO_ROOT / "results").iterdir()):
        if f.name in allow or f.name.endswith("_log.csv"):
            continue
        if f.name in reg or (f.name.startswith("pseudopair_transfer") and "pseudopair_transfer*.md" in reg):
            continue
        if f.name.replace("_denylist.md", ".md").replace("_templates.md", ".md") in reg:
            continue
        missing.append(f.name)
    assert not missing, f"results files not referenced in docs/EXPERIMENT_REGISTER.md: {missing}"


def test_deviations_are_numbered_consecutively_and_complete():
    s = _read("DEVIATIONS.md")
    ids = re.findall(r"^\| (X-\d{2}) \|", s, flags=re.M)
    assert ids == [f"X-{i:02d}" for i in range(1, len(ids) + 1)] and len(ids) >= 22
    for line in s.splitlines():
        if re.match(r"^\| X-\d{2} \|", line):
            assert len(line.strip("|").split("|")) == 8, f"incomplete deviation row: {line[:40]}"


def test_required_record_documents_exist():
    for name in ("RECORD_KEEPING_STANDARD.md", "RESEARCH_PLAN.md", "METHODS_AND_STATISTICS.md", "ROADMAP.md", "EXPERIMENT_REGISTER.md", "DEVIATIONS.md", "PAPER_OUTLINE.md", "HOURS_LOG.md", "CONTRIBUTIONS.md"):
        assert (DOCS / name).exists(), name
