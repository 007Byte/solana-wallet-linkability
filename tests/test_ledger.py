import pytest

from wallet_linking import ledger


def _root(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "LEDGER.md").write_text(
        "# Ledger\n\n<!-- CLAIMS START -->\n| task | who |\n|---|---|\n| W2-01 | Ninad |\n<!-- CLAIMS END -->\n\nrest\n", encoding="utf-8")
    return tmp_path


def test_new_entry_is_created_with_the_template_fields(tmp_path):
    root = _root(tmp_path)
    p = ledger.new_entry(root, "Ninad + Claude", "W2-01", "Deny-list v1", when="2026-10-09 10:30", commits="abc1234")
    assert p.name == "2026-10-09_1030_deny-list-v1.md"
    t = p.read_text(encoding="utf-8")
    assert "**Who:** Ninad + Claude" in t and "**Task:** W2-01" in t and "abc1234" in t and "## Handoff" in t


def test_entries_are_append_only(tmp_path):
    root = _root(tmp_path)
    ledger.new_entry(root, "a", "T", "Same title", when="2026-10-09 10:30")
    with pytest.raises(FileExistsError):
        ledger.new_entry(root, "b", "T", "Same title", when="2026-10-09 10:30")


def test_recent_lists_newest_first_with_the_handoff(tmp_path):
    root = _root(tmp_path)
    ledger.new_entry(root, "Walker", "W1", "Older", when="2026-10-04 09:00",
                     body="# Older\n\n- **When:** 2026-10-04 09:00\n- **Who:** Walker\n- **Task:** W1\n\n## Handoff: next\n- do the older thing\n\n## Do not redo\n- x\n")
    ledger.new_entry(root, "Ninad", "W2", "Newer", when="2026-10-09 09:00",
                     body="# Newer\n\n- **When:** 2026-10-09 09:00\n- **Who:** Ninad\n- **Task:** W2\n\n## Handoff: next\n- do the newer thing\n")
    out = ledger.recent(root, 5)
    assert out.index("Newer") < out.index("Older")
    assert "do the newer thing" in out and "do the older thing" in out
    assert "Do not redo" not in out and "- x" not in out      # only the handoff section is shown, not the other sections
    assert ledger.recent(root, 1).count("===") == 1


def test_claims_reads_the_marked_table(tmp_path):
    root = _root(tmp_path)
    c = ledger.claims(root)
    assert "W2-01" in c and "Ninad" in c and "rest" not in c
