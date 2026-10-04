"""Evaluation windows (UTC event time): development, validation and the locked test.

Boundaries (half-open [start, end)):
  dev   2024-12-01 .. 2025-01-15   MELT starts 9 Dec. Counted by token launch date, 15 Jan gives dev and validation about
                                   the same number of pre-migration trades (13.25M each; 18,625 vs 22,630 tokens). Counts by
                                   event time inside each window differ somewhat; recompute them if the split sizes matter.
  val   2025-01-15 .. 2025-02-14
  test  2025-02-14 .. 2025-03-02   starts at the $LIBRA collapse (14 Feb 2025), so the locked test is a regime-shift
                                   stress test; 4,354 tokens, 4.3M trades. Run it once.

Windows are on EVENT time, not token launch time: a token launched late in one window keeps trading in the next, and
those later events belong to the later window. Use `as_builder_args` so every edge builder and feature sees only events
inside the window (point-in-time). Report the right-censoring caveat: tokens launched late in the test window had less time
to migrate before MELT's data ended.
"""
import datetime as dt


def _ts(day: str) -> int:
    return int(dt.datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())


WINDOWS = {
    "dev": (_ts("2024-12-01"), _ts("2025-01-15")),
    "val": (_ts("2025-01-15"), _ts("2025-02-14")),
    "test": (_ts("2025-02-14"), _ts("2025-03-02")),
}


def bounds(name: str) -> tuple[int, int]:
    """(start, end) with start inclusive and end exclusive."""
    return WINDOWS[name]


def split_of(timestamp: int) -> str | None:
    for name, (start, end) in WINDOWS.items():
        if start <= timestamp < end:
            return name
    return None


def as_builder_args(name: str) -> dict[str, int]:
    """after_ts / until_ts for the point-in-time edge builders (they use after_ts < timestamp <= until_ts)."""
    start, end = WINDOWS[name]
    return {"after_ts": start - 1, "until_ts": end - 1}
