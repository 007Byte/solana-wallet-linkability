"""Stage 2b of H1, specificity (task W2-22, decision D27; definition in docs/EVAL_SPEC.md 8.1a). DEVELOPMENT WINDOW ONLY; EXPLORATORY.

Does a group of recurrers follow KOL-a but not KOL-e? For each KOL anchor a (T = 20+ tokens, MIN_ANCHOR_EVENTS = 15 by default, D28) split a's events by time into halves.
G_a(m) = candidates before a on at least m first-half events. Measured on SECOND-HALF events only (selection does not feed the measurement):
the group's pooled before-share (before / (before + after), ties dropped, over events where the member also bought) on
  own = a's second-half events;  other = the second-half events of the other KOL anchors;  placebo = those of a's matched placebo anchors
(placebos matched on tokens decile x events decile x entry-rank quintile, as in the sweep). Specificity = own minus other (and own minus placebo),
averaged over anchors with a bootstrap 95% interval. Also the Jaccard overlap of G sets for KOL-KOL pairs against KOL-placebo pairs.

Reading: own > other KOLs and placebos = the group follows that KOL; own ~ other KOLs > placebo = a general early-buyer group shared across KOLs;
all about equal = no group effect. Every cell is logged to results/exploration_log.csv (explog); counts and pseudonymous statistics only.

    python scripts/specificity_2b.py [--placebos 4] [--boot 2000]
"""
import argparse
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, matching, splits
from wallet_linking.seeds import registry

M_GRID = [4, 5, 6]   # declared grid (D28); applied to first-half events
T_MIN, MIN_SPENT, WINDOW = 20, 1.0, "dev"
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--placebos", type=int, default=4)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--e", type=int, default=15, help="MIN_ANCHOR_EVENTS (primary 15 by the D28 rule)")
    ap.add_argument("--no-log", action="store_true", help="deterministic replay for scripts/verify_*: do not append to the exploration log (use --out to avoid overwriting the results file)")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "specificity_2b.md")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else explog.log_test
    D = config.REPO_ROOT / "data" / "derived"
    ids = registry.load(config.REPO_ROOT / "private")
    EVENTS_MIN = args.e
    a, b = splits.bounds(WINDOW)

    con = duckdb.connect()
    con.execute(f"set memory_limit='10GB'; set temp_directory='{(config.REPO_ROOT / 'data' / 'tmp').as_posix()}'; set threads=4; set preserve_insertion_order=false")
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.execute(f"create table deny as select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')")
    con.register("kol_df", pd.DataFrame({"wallet": list(ids)}))
    con.execute("create table kol as select * from kol_df")
    con.execute(f"""create table cw as select wallet, mint, first_buy_key ak, entry_rank, sol_spent from pnl
                    where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""")
    anchors = con.execute(f"""select wallet, count(*) tokens, median(entry_rank) med_rank,
                              count(*) filter (where entry_rank >= 2 and sol_spent >= {MIN_SPENT} and ak is not null) events
                              from cw group by wallet having count(*) >= {T_MIN}""").df()
    anchors = anchors[anchors["events"] >= EVENTS_MIN].sort_values("wallet").reset_index(drop=True)
    is_kol = anchors["wallet"].isin(ids)
    denied = set(con.execute("select wallet from deny").df()["wallet"])
    anchors = anchors[is_kol | ~anchors["wallet"].isin(denied)].reset_index(drop=True)
    # eligibility needs at least one earlier buyer (crowd > 0; pre-run rule 1), applied to KOL and pool anchors before the bins are built
    con.register("el_df", anchors[["wallet"]])
    con.execute("""create table ev0 as select c.wallet aw, c.mint, c.ak from cw c join el_df using (wallet) where c.entry_rank >= 2 and c.sol_spent >= 1 and c.ak is not null""")
    con.execute("""create table pc0 as select p.mint, p.first_buy_key bk from pnl p where p.first_buy_key is not null and not p.is_dev
                   and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol) and p.mint in (select distinct mint from ev0)""")
    nb = con.execute("select e.aw wallet, count(*) n from ev0 e join pc0 p on p.mint = e.mint and p.bk < e.ak group by 1").df().set_index("wallet")["n"]
    anchors["crowd"] = (nb.reindex(anchors["wallet"]).fillna(0).to_numpy() / anchors["events"].to_numpy())
    n0 = len(anchors)
    anchors = anchors[anchors["crowd"] > 0].reset_index(drop=True)
    log(f"dropped {n0 - len(anchors)} anchors with no earlier buyer")
    is_kol = anchors["wallet"].isin(ids)
    kols = anchors[is_kol].reset_index(drop=True)
    pool = anchors[~is_kol].reset_index(drop=True)
    for col, q, key in (("tokens", 10, "tbin"), ("events", 10, "ebin"), ("med_rank", 5, "rbin")):
        pool[key] = matching.rank_bins(pool[col].to_numpy(), q)
        kols[key] = [matching.bin_of(pool[col].to_numpy(), pool[key].to_numpy(), q, v) for v in kols[col]]
    used: set[str] = set()
    plc_of: dict[str, list[str]] = {}
    for _, k in kols.iterrows():
        m = ((pool["tbin"] == k["tbin"]) & (pool["ebin"] == k["ebin"]) & (pool["rbin"] == k["rbin"])).to_numpy()
        cand = pool[m & ~pool["wallet"].isin(used)]
        pick = (cand.sample(n=min(len(cand), args.placebos), random_state=matching.cell_seed("placebo2b", EVENTS_MIN, k["wallet"]) % (2**31))["wallet"].tolist()
                if len(cand) else [])
        used.update(pick)
        plc_of[k["wallet"]] = pick
    kol_w = kols["wallet"].tolist()
    plc_w = sorted(used)
    log(f"{len(kol_w)} KOL anchors, {len(plc_w)} placebo anchors")

    con.register("anch_df", pd.DataFrame({"wallet": kol_w + plc_w}))
    con.execute(f"""create table ev as select aw, mint, ak, case when rn <= n / 2.0 then 1 else 2 end half from (
                      select c.wallet aw, c.mint, c.ak, row_number() over (partition by c.wallet order by c.ak) rn, count(*) over (partition by c.wallet) n
                      from cw c join anch_df a using (wallet) where c.entry_rank >= 2 and c.sol_spent >= {MIN_SPENT} and c.ak is not null)""")
    con.execute("""create table pc as select p.mint, p.wallet, p.first_buy_key bk from pnl p
                   where p.first_buy_key is not null and not p.is_dev and p.mint in (select distinct mint from ev)
                     and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)""")
    g1 = con.execute(f"""select e.aw, p.wallet, count(*) k from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak
                         where e.half = 1 group by 1, 2 having count(*) >= {min(M_GRID)}""").df()
    log(f"first-half recurrer pairs: {len(g1):,}")
    members = set(g1[g1["aw"].isin(kol_w)]["wallet"])
    con.register("mem_df", pd.DataFrame({"wallet": sorted(members)}))
    rel = con.execute("""select e.aw, p.wallet, sum((p.bk < e.ak)::int) b, sum((p.bk > e.ak)::int) a from ev e
                         join pc p on p.mint = e.mint and p.wallet <> e.aw where e.half = 2 and p.wallet in (select wallet from mem_df) group by 1, 2""").df()
    log(f"second-half rows for group members: {len(rel):,}")
    plc_df = pd.DataFrame([(k_, p_) for k_, ps_ in plc_of.items() for p_ in ps_], columns=["kol", "placebo"])
    for name, df_ in (("verify_2b_g1", g1), ("verify_2b_rel", rel), ("verify_2b_plc", plc_df), ("verify_2b_pool", anchors)):   # intermediates for scripts/verify_specificity_2b.py (git-ignored)
        con.register("tmp_df", df_)
        con.execute(f"copy tmp_df to '{(D / f'{name}.parquet').as_posix()}' (format parquet)")
        con.unregister("tmp_df")
    rel_by = {aw: sub.set_index("wallet")[["b", "a"]] for aw, sub in rel.groupby("aw")}

    def share(anchor_list: list[str], grp: set) -> float:
        bs = as_ = 0
        for x in anchor_list:
            r = rel_by.get(x)
            if r is None:
                continue
            r = r[r.index.isin(grp)]
            bs += r["b"].sum()
            as_ += r["a"].sum()
        return bs / (bs + as_) if bs + as_ else float("nan")

    lines = ["# Stage 2b specificity (development window; EXPLORATORY)", "",
             "Generated by `scripts/specificity_2b.py`. **Development window only; validation and the locked test were not touched.** Counts and pseudonymous statistics only. "
             "Definition: `docs/EVAL_SPEC.md` 8.1a and the script header (task W2-22, D27).", "",
             f"{len(kol_w)} KOL anchors (T >= {T_MIN} tokens, {EVENTS_MIN}+ events), {len(plc_w)} event-matched placebo anchors. Group G_a(m) comes from a's first-half events; "
             "everything below is measured on second-half events. Before-share = before / (before + after) for the group's members on the events where they also bought, ties dropped. "
             "0.5 would be no tendency to be early.", "",
             "| min events m | anchors with a group | median group size | own before-share (mean) | other KOLs | placebos | own - other KOLs (95% CI) | own - placebos (95% CI) | Jaccard KOL-KOL | Jaccard KOL-placebo |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for m in M_GRID:
        grp = {x: set(g1[(g1["aw"] == x) & (g1["k"] >= m)]["wallet"]) for x in kol_w + plc_w}
        own, oth, pla, sizes = [], [], [], []
        for x in kol_w:
            G = grp[x]
            if len(G) < 5:
                continue
            o = share([x], G)
            ot = share([y for y in kol_w if y != x], G)
            pl = share(plc_of[x], G)
            if np.isnan([o, ot, pl]).any():
                continue
            own.append(o)
            oth.append(ot)
            pla.append(pl)
            sizes.append(len(G))
        jk = [jaccard(grp[x], grp[y]) for i, x in enumerate(kol_w) for y in kol_w[i + 1:] if grp[x] and grp[y]]
        jp = [jaccard(grp[x], grp[p]) for x in kol_w for p in plc_of[x] if grp[x] and grp[p]]
        own, oth, pla = map(np.array, (own, oth, pla))
        if len(own) == 0:
            lines.append(f"| {m} | 0 | | | | | | | | |")
            continue
        seed1, seed2 = matching.cell_seed("2b", "own_minus_other", EVENTS_MIN, m), matching.cell_seed("2b", "own_minus_placebo", EVENTS_MIN, m)
        d1, l1, h1 = matching.boot_ci(own - oth, args.boot, seed1)
        d2, l2, h2 = matching.boot_ci(own - pla, args.boot, seed2)
        res = {"anchors": len(own), "median_group": float(np.median(sizes)), "own": round(float(own.mean()), 4), "other_kol": round(float(oth.mean()), 4),
               "placebo": round(float(pla.mean()), 4), "own_minus_other": [round(d1, 4), round(l1, 4), round(h1, 4)], "own_minus_placebo": [round(d2, 4), round(l2, 4), round(h2, 4)],
               "seeds": [seed1, seed2], "jaccard_kol_kol": round(float(np.mean(jk)), 5), "jaccard_kol_placebo": round(float(np.mean(jp)), 5)}
        record("specificity_2b.py", WINDOW, "stage2b_specificity", {"m": m, "T_min": T_MIN, "e": EVENTS_MIN}, res)
        lines.append(f"| {m} | {len(own)} | {np.median(sizes):.0f} | {own.mean():.3f} | {oth.mean():.3f} | {pla.mean():.3f} | {d1:+.3f} ({l1:+.3f}, {h1:+.3f}) | "
                     f"{d2:+.3f} ({l2:+.3f}, {h2:+.3f}) | {np.mean(jk):.4f} | {np.mean(jp):.4f} |")
        log(f"m = {m} done")
    lines += ["", f"**Exploration log:** `results/exploration_log.csv` now holds {explog.count()} tests in total (the correction family for any exploratory finding on the development window).", "",
              "## How to read this", "",
              "- Own > other KOLs and > placebos: the group follows its KOL (specific). Own ~ other KOLs and both > placebos: a general early-buyer group shared across KOLs. All about equal: no group effect.",
              "- The group is selected for being early on the first half, so its own second-half share falls back toward its typical level; that is why the halves are separate. Other-KOL and placebo shares are unselected.",
              "- Anchors share tokens, so rows are not independent; intervals are percentile bootstrap over anchors (seeds recorded in the log) and optimistic. Not corrected for the number of cells. Exploratory only."]
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
