"""Team ledger helper. One file per entry, so two people or agents never edit the same file and nothing gets overwritten.

  python -m wallet_linking.ledger recent [N]        newest N entries: who, task, and the handoff notes (read this first)
  python -m wallet_linking.ledger claims            who is working on what right now (table in docs/LEDGER.md)
  python -m wallet_linking.ledger new --who "Ninad + Claude" --task W2-01 --title "Deny-list v1" [--commits abc1234]

Entries live in docs/ledger/entries/ and are append-only: never edit someone else's entry; add a new one that refers to it.
"""
import argparse
import datetime as dt
import re
from pathlib import Path

from wallet_linking import config

TEMPLATE = """# {title}

- **When:** {when}
- **Who:** {who}
- **Task:** {task}
- **Commits:** {commits}

## What changed
-

## How it was verified
-

## State left behind
-

## Handoff: next steps for whoever picks this up
-

## Do not redo
-

## Open questions
-
"""
CLAIMS_START, CLAIMS_END = "<!-- CLAIMS START -->", "<!-- CLAIMS END -->"


def entries_dir(root: Path) -> Path:
    return root / "docs" / "ledger" / "entries"


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50] or "entry"


def new_entry(root: Path, who: str, task: str, title: str, when: str | None = None, commits: str = "",
              body: str | None = None) -> Path:
    when = when or dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    stamp = when.replace(" ", "_").replace(":", "")
    path = entries_dir(root) / f"{stamp}_{slugify(title)}.md"
    if path.exists():
        raise FileExistsError(f"{path} already exists; entries are append-only, add a new one instead")
    path.parent.mkdir(parents=True, exist_ok=True)
    text = body if body is not None else TEMPLATE.format(title=title, when=when, who=who, task=task, commits=commits or "(none yet)")
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _field(text: str, name: str) -> str:
    m = re.search(rf"^- \*\*{name}:\*\* (.*)$", text, flags=re.M)
    return m.group(1).strip() if m else ""


def _handoff(text: str) -> str:
    m = re.search(r"^## Handoff.*?\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    return m.group(1).strip() if m else ""


def recent(root: Path, n: int = 5) -> str:
    files = sorted(entries_dir(root).glob("*.md"), reverse=True)[:n]
    if not files:
        return "no ledger entries yet"
    out = []
    for f in files:
        t = f.read_text(encoding="utf-8")
        title = t.splitlines()[0].lstrip("# ").strip() if t else f.stem
        out.append(f"=== {_field(t, 'When')} | {title} | {_field(t, 'Who')} | task {_field(t, 'Task')}\n    file: {f.name}\n"
                   f"    handoff:\n" + "\n".join("      " + line for line in _handoff(t).splitlines()))
    return "\n\n".join(out)


def claims(root: Path) -> str:
    text = (root / "docs" / "LEDGER.md").read_text(encoding="utf-8")
    if CLAIMS_START not in text or CLAIMS_END not in text:
        return "claims table markers not found in docs/LEDGER.md"
    return text.split(CLAIMS_START, 1)[1].split(CLAIMS_END, 1)[0].strip()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("recent")
    r.add_argument("n", nargs="?", type=int, default=5)
    sub.add_parser("claims")
    n = sub.add_parser("new")
    n.add_argument("--who", required=True)
    n.add_argument("--task", required=True)
    n.add_argument("--title", required=True)
    n.add_argument("--when")
    n.add_argument("--commits", default="")
    args = ap.parse_args()
    root = config.REPO_ROOT
    if args.cmd == "recent":
        print(recent(root, args.n))
    elif args.cmd == "claims":
        print(claims(root))
    else:
        print(new_entry(root, args.who, args.task, args.title, args.when, args.commits))


if __name__ == "__main__":
    main()
