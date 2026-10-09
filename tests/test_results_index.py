from wallet_linking import config


def test_every_results_file_is_indexed():
    """results/README.md must name every file in results/ (keeps the index from drifting; the team relies on it)."""
    res = config.REPO_ROOT / "results"
    readme = (res / "README.md").read_text(encoding="utf-8")
    missing = [f.name for f in sorted(res.iterdir()) if f.is_file() and f.name not in ("README.md", ".gitkeep") and f.name not in readme]
    assert not missing, f"results files not indexed in results/README.md: {missing}"
