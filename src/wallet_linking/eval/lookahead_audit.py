"""Lookahead audit: a point-in-time builder must not change its output when data from after the cutoff changes.

`audit` builds twice, once from data without any post-cutoff rows and once with injected future rows, and requires
identical output. It passes for a correct as-of builder and raises LookaheadError for one that peeks. This is the
Phase 1 exit criterion in the plan (G1).
"""
from typing import Callable, Hashable


class LookaheadError(AssertionError):
    pass


def audit(build: Callable[[object, int], set[Hashable]], make_data: Callable[[bool], object], cutoff_ts: int) -> int:
    """build(data, cutoff_ts) -> set of outputs; make_data(with_future) -> data. Returns the size of the clean output."""
    clean = build(make_data(False), cutoff_ts)
    dirty = build(make_data(True), cutoff_ts)
    leaked = dirty ^ clean
    if leaked:
        raise LookaheadError(f"{len(leaked)} outputs depend on data after the cutoff, e.g. {sorted(leaked, key=str)[:3]}")
    return len(clean)
