"""RQ-a locked-test PREPARATION (experiment E-033; docs/RQA_LOCKED_TEST_PROTOCOL.md sections 4, 5, 9). LABELS AND COUNTS ONLY.

For the locked-test window this builds the pair sets by the same code as development and validation (eval/pairsets.py, floor 5, deny-list applied, template filter off = the primary variant of E-028) and reports:
  * eligible wallets, positives per signal before and after the 10,000 cap, negatives at 10:1 and 100:1 (and any shortfall of the negative pool), the size of the co-trader negative pool;
  * the co-trading positives (positives with a shared token whose first buys are less than 30 s apart: the positives of the restricted evaluation), counted by a plain SQL join on the wallet-token rows;
  * the small-cell rule of the protocol applied mechanically (fewer than 1,000 positives in the full evaluation or fewer than 500 in the restricted one: the signal leaves the Holm family);
  * the same counts for the eight declared sensitivity variants (activity floor 1 / 3 / 5 / 10 x template filter off / on);
  * sha256 checksums of the inputs, so the run's population is fixed before the protocol is tagged.
NO model is fitted, NO feature is computed, NO baseline or B2 score exists after this script: nothing in it is an outcome. The window is opened by the preparation token only (eval/pairsets.py); the guarded run has its own go string.

    python scripts/rqa_test_prep.py [--no-log] [--out FILE]
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog
from wallet_linking.eval.pairsets import SIGNALS, TEST_PREP_TOKEN, PairSets

MIN_POS_FULL, MIN_POS_RESTRICTED = 1000, 500     # fixed in docs/RQA_LOCKED_TEST_PROTOCOL.md section 5, before any test pair existed
VARIANTS = [(f, t) for f in (1, 3, 5, 10) for t in (False, True)]
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def sha(path) -> str:
    """sha256 of the file. Text files are hashed on their LINE-ENDING
    NORMALISED content (W2-52), so a value computed on Windows reproduces on
    macOS and Linux; binary files are hashed on raw bytes."""
    data = Path(path).read_bytes()
    if Path(path).suffix.lower() in {".md", ".csv", ".txt", ".json", ".py",
                                      ".yml", ".yaml", ".cfg", ".toml"}:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(data).hexdigest()


def restricted_count(con, pairs: np.ndarray) -> int:
    """positives that also co-trade: a shared token whose first buys are less than 30 s apart (spec section 6.1; the qualifying-token rule of eval/pairfeatures.py, NEAR_SECONDS = 30)"""
    con.register("rp", pd.DataFrame({"ia": pairs[:, 0], "ib": pairs[:, 1]}))
    n = con.execute("""select count(*) from rp p where exists (select 1 from wt a join wt b on b.mint = a.mint
                       where a.wid = p.ia and b.wid = p.ib and abs(a.ts - b.ts) < 30)""").fetchone()[0]
    con.unregister("rp")
    return int(n)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "rqa_test_prep.md")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=explog.RQA_TEST_PREP_LOG_PATH))
    D = config.REPO_ROOT / "data" / "derived"
    ps = PairSets("test", log, test_token=TEST_PREP_TOKEN)
    rows, primary = [], None
    for floor, tpl in VARIANTS:
        v = ps.variant(floor, tpl)
        name = f"floor {floor}, template {'on' if tpl else 'off'}"
        for s in SIGNALS:
            p, n_all = v.pos[s]
            neg10, short10 = ps.sample_negatives(v, s, 10)
            neg100, short100 = ps.sample_negatives(v, s, 100)
            n_res = restricted_count(ps.con, p)
            r = {"variant": name, "primary": floor == 5 and not tpl, "signal": s, "eligible_wallets": int(v.n_el), "positives_available": int(n_all), "positives_used": int(len(p)),
                 "restricted_positives": n_res, "negatives_10to1": int(len(neg10)), "short_10to1": int(short10), "negatives_100to1": int(len(neg100)), "short_100to1": int(short100),
                 "negative_pool": int(len(v.pool))}
            rows.append(r)
            record("rqa_test_prep.py", "test", "pair_counts", {"variant": name, "signal": s}, {k: val for k, val in r.items() if k not in ("variant", "signal")})
            log(f"{name} {s}: {n_all:,} positives available, {len(p):,} used, {n_res:,} co-trading, {len(neg10):,} negatives at 10:1")
        if floor == 5 and not tpl:
            primary = v
    # git-ignored intermediates for the independent verification: the primary variant's positives and 10:1 negatives, and the window's wallet dictionary
    parts = []
    for s in SIGNALS:
        p, _ = primary.pos[s]
        neg, _ = ps.sample_negatives(primary, s, 10)
        parts += [pd.DataFrame({"signal": s, "label": 1, "ia": p[:, 0], "ib": p[:, 1]}), pd.DataFrame({"signal": s, "label": 0, "ia": neg[:, 0], "ib": neg[:, 1]})]
    ps.con.register("pp_df", pd.concat(parts, ignore_index=True))
    ps.con.execute(f"copy (select * from pp_df) to '{(D / 'verify_rqa_test_prep_pairs.parquet').as_posix()}' (format parquet)")
    union = " union all ".join(f"select '{sg}' signal, ia, ib from ee_{sg}" for sg in SIGNALS)
    ps.con.execute(f"copy ({union}) to '{(D / 'verify_rqa_test_prep_edges.parquet').as_posix()}' (format parquet)")   # every window edge with both wallets seen in the window's token rows (the exclusion set of the negatives)
    ps.con.execute(f"copy (select wid, wallet from wd) to '{(D / 'verify_rqa_test_prep_wallets.parquet').as_posix()}' (format parquet)")
    df = pd.DataFrame(rows)
    prim = df[df["primary"]].set_index("signal")
    rule = {s: bool(prim.loc[s, "positives_used"] >= MIN_POS_FULL and prim.loc[s, "restricted_positives"] >= MIN_POS_RESTRICTED) for s in ("funder", "transfer", "bundle")}
    n_fam = 3 * sum(rule.values())
    record("rqa_test_prep.py", "test", "small_cell_rule", {"min_full": MIN_POS_FULL, "min_restricted": MIN_POS_RESTRICTED}, {"in_family": rule, "family_size": n_fam})
    # input checksums
    inputs = [D / "wallet_token_pnl_pre.parquet", D / "denylist_test.parquet", D / "templates_test.parquet"] + [D / f"edges_{s}.parquet" for s in SIGNALS] + [config.REPO_ROOT / "results" / "model_val_read.md"]
    sums = {p.name: sha(p) for p in inputs}
    record("rqa_test_prep.py", "test", "input_checksums", {}, sums)

    L = ["# RQ-a locked-test preparation (E-033; labels and counts only)", "",
         "Generated by `scripts/rqa_test_prep.py` (`docs/RQA_LOCKED_TEST_PROTOCOL.md`, decision D53). **Locked-test window; pair sets and counts only. No model was fitted, no feature was computed, no baseline or B2 score exists.** "
         "Pair sets are built by the same code as for development and validation (`eval/pairsets.py`; floor 5, deny-list applied, template filter off is the primary variant; positives capped at 10,000 per signal; hard co-trader negatives at 30 s buckets, offsets 0 and 15, stratified by the activity decile of the less active wallet). "
         "Verified by `scripts/verify_rqa_test_prep.py`.", "",
         "## 1. Primary variant (floor 5, template filter off)", "",
         f"Eligible wallets: {int(prim['eligible_wallets'].iloc[0]):,}; co-trader negative pool: {int(prim['negative_pool'].iloc[0]):,} pairs.", "",
         "| signal | positives available | positives used (cap 10,000) | co-trading positives (restricted) | negatives 10:1 | shortfall 10:1 | negatives 100:1 | shortfall 100:1 |", "|---|---|---|---|---|---|---|---|"]
    for s in SIGNALS:
        r = prim.loc[s]
        L.append(f"| {s}{' (labelled case, X-27)' if s == 'swap' else ''} | {int(r['positives_available']):,} | {int(r['positives_used']):,} | {int(r['restricted_positives']):,} | {int(r['negatives_10to1']):,} | {int(r['short_10to1']):,} | {int(r['negatives_100to1']):,} | {int(r['short_100to1']):,} |")
    L += ["", "## 2. Small-cell rule (protocol section 5; thresholds fixed before any test pair existed)", "",
          f"A signal with fewer than {MIN_POS_FULL:,} positives in the full evaluation or fewer than {MIN_POS_RESTRICTED:,} co-trading positives in the restricted evaluation leaves the Holm family and is reported descriptively.", "",
          "| signal | positives used | co-trading positives | in the Holm family |", "|---|---|---|---|"]
    for s in ("funder", "transfer", "bundle"):
        L.append(f"| {s} | {int(prim.loc[s, 'positives_used']):,} | {int(prim.loc[s, 'restricted_positives']):,} | {'yes' if rule[s] else '**no (descriptive only)**'} |")
    L += ["", f"**Family size: {n_fam} of 9 cells** (a signal contributes its three configurations A, B, C). Swap is never in the family.", "",
          "## 3. Declared sensitivity variants (counts only)", "",
          "| variant | signal | eligible wallets | positives available | positives used | co-trading positives | negatives 10:1 | shortfall 10:1 |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['variant']} | {r['signal']} | {r['eligible_wallets']:,} | {r['positives_available']:,} | {r['positives_used']:,} | {r['restricted_positives']:,} | {r['negatives_10to1']:,} | {r['short_10to1']:,} |")
    L += ["", "## 4. Input checksums (sha256)", "", "| file | sha256 |", "|---|---|"] + [f"| `{k}` | {v} |" for k, v in sums.items()]
    L += ["", "## 5. What this does not show", "",
          "Nothing about B2, the baselines or H2: no score exists. The counts fix the population and the Holm family before the protocol is tagged. The wallet-token table is shared with the H1 locked-test run (D37); "
          "no pair, label or score from this window existed before this preparation."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    log(f"wrote {args.out}; family size {n_fam} of 9")


if __name__ == "__main__":
    main()
