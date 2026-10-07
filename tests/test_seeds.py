from wallet_linking.seeds import kol_import, registry

A = "A" * 44        # synthetic, valid base58 format; never a real wallet
B = "B" * 44
C = "C" * 44


def test_extract_wallets_from_wayback_style_page():
    html = f"""
    <a href="/web/20250220090508/https://kolscan.io/account/{A}?timeframe=1"><img/>SomeName</a>
    <a href="https://kolscan.io/account/{B}?timeframe=1">Another</a>
    <a href="/account/{A}?timeframe=1">repeat of the first</a>
    <a href="/account/notAWallet">too short</a>
    <a href="/account/{C}">last</a>
    """
    assert kol_import.extract_wallets(html) == [A, B, C]      # exact, distinct, page order; names ignored


def test_extract_does_not_run_past_the_address():
    assert kol_import.extract_wallets(f"/account/{A}?x=1&y=2") == [A]
    assert kol_import.extract_wallets(f'"/account/{A}"') == [A]


def test_registry_ids_are_stable_and_extend_in_order(tmp_path):
    f1 = tmp_path / "first.txt"
    f1.write_text(f"# header\n{A}\n{B}\n")
    ids = registry.extend(tmp_path, [f1])
    assert ids == {A: "KOL_001", B: "KOL_002"}

    f2 = tmp_path / "second.txt"
    f2.write_text(f"{C}\n{A}\n")                    # one new wallet, one already known
    ids2 = registry.extend(tmp_path, [f2])
    assert ids2 == {A: "KOL_001", B: "KOL_002", C: "KOL_003"}      # earlier ids never change
    assert registry.load(tmp_path) == ids2                         # persisted


def test_registry_ignores_malformed_lines(tmp_path):
    f = tmp_path / "s.txt"
    f.write_text(f"{A}\nnot-an-address\n\n")
    assert registry.extend(tmp_path, [f]) == {A: "KOL_001"}
