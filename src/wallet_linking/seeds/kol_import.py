"""Extract wallet addresses from a SAVED leaderboard web page (HTML) into a seed file in private/.

The leaderboard rows link to /account/<WALLET>, so the full addresses are in the link targets, in page rank order. This reads the
saved file locally with a regular expression, so there is no model in between and the addresses are exact. Names and handles on
the page are ignored and never stored.

Usage: python -m wallet_linking.seeds.kol_import private/wayback_2025-02-20.html [--out private/kolscan_wayback_2025-02-20_wallets.txt]
"""
import argparse
import re
from pathlib import Path

ACCOUNT = re.compile(r"/account/([1-9A-HJ-NP-Za-km-z]{32,44})(?![1-9A-HJ-NP-Za-km-z])")


def extract_wallets(html: str) -> list[str]:
    """Distinct wallet addresses from /account/<wallet> links, in page order."""
    seen: dict[str, None] = {}
    for m in ACCOUNT.finditer(html):
        seen.setdefault(m.group(1), None)
    return list(seen)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    wallets = extract_wallets(args.html.read_text(encoding="utf-8", errors="ignore"))
    date = re.search(r"20\d\d-\d\d-\d\d", args.html.name)
    out = args.out or args.html.with_name(f"kolscan_wayback_{date.group(0) if date else 'unknown'}_wallets.txt")
    out.write_text(f"# Source: saved copy of {args.html.name} (public leaderboard page). Addresses only, page rank order. No names.\n"
                   + "\n".join(wallets) + "\n", encoding="utf-8")
    print(f"{len(wallets)} distinct wallet addresses -> {out}")


if __name__ == "__main__":
    main()
