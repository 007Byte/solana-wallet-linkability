"""RQ-c evasion simulation (experiment E-042; docs/RQC_SIMULATION_PROTOCOL.md, decisions D62, D63). VALIDATION WINDOW; a pre-specified simulation that is exploratory because the window is already exposed (X-28).

What does the frozen model lose when the operator of a linked pair changes how ONE of its two wallets behaves? Four practices are replayed on the trade records of that wallet (the evader; chosen by a seeded coin flip per
pair; the partner and every negative stay untouched), the pair features are recomputed by the same code path as the control (eval/pairfeatures.py), the pairs are re-scored by the models of E-034 (B2, configuration C, trained
on development with the configuration chosen on validation; nothing is re-fitted) and the drop in AUPRC against the unperturbed control is measured with a paired component bootstrap.
  size_jitter    multiplicative log-normal noise (sigma) on the wallet-token totals of SOL spent
  delayed_entry  an independent delay (uniform on [0, D] s) of the evader's trades in each token; its entry rank in the token is recomputed against the unchanged keys of the others
  rotation       blocks of k consecutive tokens (by first buy) become separate addresses; the pair is scored by the MEAN over the evader's addresses (D64; the maximum, an upward-biased best-of-several, is a labelled sensitivity)
  fresh_wallet   only the tokens first bought after a cut at fraction q of the window's time span are kept
Every perturbation is made on a COPY of the evader's rows (one synthetic wallet per pair), so a wallet that is an evader in one pair and a partner in another is never changed twice.

    python scripts/rqc_simulation.py --go RUN-RQC-SIMULATION-ONCE                         # the single logged run (clean tree at the tag `rqc-simulation-protocol`, Walker's go)
    python scripts/rqc_simulation.py --go REHEARSE-RQC-ON-VALIDATION [--smoke]            # rehearsal: never logged, never the result file
    python scripts/rqc_simulation.py --go RUN-RQC-SIMULATION-ONCE --no-log --out FILE     # replay
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).parent))
import rqa_locked_test_run as rr  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.baselines import b2  # noqa: E402
from wallet_linking.eval import explog, heldout, matching, splits  # noqa: E402
from wallet_linking.eval import pairfeatures as pf  # noqa: E402
from wallet_linking.eval.pairsets import auc_rank, components  # noqa: E402

GO, REHEARSAL_GO, TAG = "RUN-RQC-SIMULATION-ONCE", "REHEARSE-RQC-ON-VALIDATION", "rqc-simulation-protocol"
OUT_DEFAULT = config.REPO_ROOT / "results" / "rqc_simulation.md"
D = config.REPO_ROOT / "data" / "derived"
SIGNALS = ["transfer", "funder", "bundle"]          # transfer is the primary cell
PRACTICES = {"size_jitter": {"primary": 0.5, "grid": [0.25, 0.5, 1.0], "label": "size jitter (sigma)"},
             "delayed_entry": {"primary": 300, "grid": [30, 300, 3600], "label": "delayed entry (max delay, s)"},
             "rotation": {"primary": 10, "grid": [20, 10, 5], "label": "address rotation (tokens per address)"},
             "fresh_wallet": {"primary": 0.5, "grid": [0.25, 0.5, 0.75], "label": "fresh wallet (cut at fraction of the window)"}}
IDENTITY = {"size_jitter": 0.0, "delayed_entry": 0, "rotation": 10 ** 9}
REPS_FAMILY, REPS_OTHER, ALPHA, SLOT_S, FLOOR_SWAPS = 1000, 300, 0.05, 0.4, 5
SYMMETRIC_SIGNALS = ["transfer"]
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True, cwd=config.REPO_ROOT).stdout.strip()


def refuse(msg: str) -> None:
    sys.exit(f"refusing: this is the RQ-c evasion simulation (docs/RQC_SIMULATION_PROTOCOL.md, E-042); {msg}")


# ------------------------------------------------------------------ perturbation of an evader's rows

_RANKS = {}


def entry_ranks(ps, mints: np.ndarray, newkey: np.ndarray, ev_wid: np.ndarray, fk_orig: np.ndarray) -> np.ndarray:
    """entry rank of the evader in each token after the delay: 1 + the number of OTHER wallets whose first-buy key is earlier (ties by wallet id, as the control ranks them);
    the keys of all other wallets are unchanged. Sorted-array lookup over the whole window's first-buy keys."""
    if not _RANKS:
        kd = ps.con.execute("select w.mint, w.fk, d.wid from wt0 w join wd d on d.wallet = w.wallet").df()
        codes, uniq = pd.factorize(kd["mint"])
        comb = codes.astype(np.int64) * (1 << 46) + kd["fk"].to_numpy(np.int64)
        order = np.argsort(comb, kind="stable")
        _RANKS.update(comb=comb[order], wid=kd["wid"].to_numpy(np.int64)[order], codes=pd.Series(np.arange(len(uniq)), index=uniq))
    comb, wid, cmap = _RANKS["comb"], _RANKS["wid"], _RANKS["codes"]
    mc = cmap.reindex(mints).to_numpy()
    if np.isnan(mc.astype(float)).any():
        raise ValueError("a token of an evader row is missing from the window's first-buy keys")
    mc = mc.astype(np.int64)
    base = np.searchsorted(comb, mc * (1 << 46), side="left")
    lt = np.searchsorted(comb, mc * (1 << 46) + newkey, side="left") - base          # keys strictly earlier (the evader's own original row included if it is earlier)
    own_earlier = (fk_orig < newkey).astype(np.int64)
    eq_lo = np.searchsorted(comb, mc * (1 << 46) + newkey, side="left")
    eq_hi = np.searchsorted(comb, mc * (1 << 46) + newkey, side="right")
    tie = np.zeros(len(mints), np.int64)
    for r in np.nonzero(eq_hi > eq_lo)[0]:                                          # equal keys: the others with a smaller wallet id rank first
        w = wid[eq_lo[r]:eq_hi[r]]
        tie[r] = int(((w < ev_wid[r]) & (w != ev_wid[r])).sum())
    return (1 + lt - own_earlier + tie).astype(np.int64)


def make_instances(M: pd.DataFrame, signal: str, which: str, limit: int = 0) -> pd.DataFrame:
    """one instance per pair of the class (positives or negatives), sorted by key; the evader is chosen by a seeded coin flip"""
    E = M[(M["signal"] == signal) & (M["label"] == (1 if which == "pos" else 0))].drop_duplicates("key").sort_values("key").reset_index(drop=True)
    if limit:
        E = E.iloc[:limit].reset_index(drop=True)
    coin = np.random.default_rng(matching.cell_seed("rqc_evader", signal, which)).integers(0, 2, len(E))
    return pd.DataFrame({"key": E["key"].to_numpy(), "ia": E["ia"].to_numpy(), "ib": E["ib"].to_numpy(),
                         "ev_wid": np.where(coin == 0, E["ia"], E["ib"]).astype(np.int64), "partner_wid": np.where(coin == 0, E["ib"], E["ia"]).astype(np.int64)})


def evader_tables(ps, ev_wids: np.ndarray, window: str):
    """base wallet-token rows (with first-buy key and swap count) and per-token block slots of the evader wallets"""
    con = ps.con
    con.register("evw", pd.DataFrame({"wid": np.unique(ev_wids)}))
    evb = con.execute("""select x.wid, x.mint, x.ts, x.slot, x.ss, x.ls, x.er, x.n, w.fk, w.ns from wtx_base x join wd d on d.wid = x.wid
                         join wt0 w on w.wallet = d.wallet and w.mint = x.mint where x.wid in (select wid from evw)""").df()
    a, b = splits.bounds(window)
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    st = con.execute(f"""select distinct d.wid, t.mint, t.block_slot slot from (select unnest(map_keys(trader_map)) wallet, mint, block_slot from read_parquet('{pre}')
                         where type in ('swap', 'mint&swap') and timestamp >= {a} and timestamp < {b}) t join wd d on d.wallet = t.wallet where d.wid in (select wid from evw)""").df()
    con.unregister("evw")
    return evb, st


def apply_practice(ps, inst: pd.DataFrame, evb: pd.DataFrame, st: pd.DataFrame, practice: str, strength, tag: str, window: str, base_id: int, act_arr: np.ndarray):
    """perturbed copies of the evaders' rows. Returns (rows, slot rows, pair table, activity of the new wallets, draw table for the verification)."""
    inst = inst.reset_index(drop=True).copy()
    inst["iid"] = np.arange(len(inst))
    X = inst[["iid", "ev_wid"]].merge(evb, left_on="ev_wid", right_on="wid").drop(columns=["wid"]).sort_values(["iid", "mint"]).reset_index(drop=True)
    S = inst[["iid", "ev_wid"]].merge(st, left_on="ev_wid", right_on="wid").drop(columns=["wid"])
    rng = np.random.default_rng(matching.cell_seed("rqc", tag, practice, strength))
    X["draw"] = 0.0
    X["block"] = 0
    X["shift"] = 0
    keep_mask = np.ones(len(X), bool)
    n_blocks = None
    if practice == "size_jitter":
        X["draw"] = rng.standard_normal(len(X))
        X["ss"] = X["ss"] * np.exp(float(strength) * X["draw"])
    elif practice == "delayed_entry":
        X["draw"] = np.floor(rng.uniform(0, float(strength), len(X))) if strength else 0.0
        X["shift"] = np.rint(X["draw"] / SLOT_S).astype(np.int64)
        newkey = X["fk"].to_numpy(np.int64) + X["shift"].to_numpy(np.int64) * 100000
        er = entry_ranks(ps, X["mint"].to_numpy(), newkey, X["ev_wid"].to_numpy(np.int64), X["fk"].to_numpy(np.int64))
        X["er"] = er
        X["ts"] = X["ts"] + X["draw"].astype(np.int64)
        X["ls"] = X["ls"] + X["draw"]
    elif practice == "fresh_wallet":
        a, b = splits.bounds(window)
        cut = a + float(strength) * (b - a)
        keep_mask = (X["ts"] >= cut).to_numpy()
    elif practice == "rotation":
        X = X.sort_values(["iid", "ts", "mint"]).reset_index(drop=True)
        X["block"] = (X.groupby("iid").cumcount() // int(strength)).astype(np.int64)
    else:
        raise ValueError(practice)
    Xk = X[keep_mask].copy()
    # new wallet ids: one per (instance, block)
    keys = Xk[["iid", "block"]].drop_duplicates().sort_values(["iid", "block"]).reset_index(drop=True)
    keys["wid_new"] = base_id + np.arange(len(keys))
    Xk = Xk.merge(keys, on=["iid", "block"])
    # block slots
    shifts = Xk[["iid", "mint", "shift", "block"]]
    S = S.merge(shifts, on=["iid", "mint"], how="left")
    if practice == "fresh_wallet":
        S = S[S["block"].notna()].copy()
    S["shift"] = S["shift"].fillna(0).astype(np.int64)
    S["block"] = S["block"].fillna(0).astype(np.int64)             # slots of tokens without a first buy in the window go to the first address (fresh wallet: they are dropped above)
    S["slot"] = S["slot"].astype(np.int64) + S["shift"].astype(np.int64)
    S = S.merge(keys, on=["iid", "block"])
    rows = pd.DataFrame({"wid": Xk["wid_new"].to_numpy(np.int64), "mint": Xk["mint"].to_numpy(), "ts": Xk["ts"].to_numpy(np.int64), "slot": (Xk["slot"].to_numpy(np.int64) + Xk["shift"].to_numpy(np.int64)),
                         "ss": Xk["ss"].to_numpy(float), "ls": Xk["ls"].astype("Float64"), "er": Xk["er"].to_numpy(np.int64), "n": Xk["n"].to_numpy(np.int64)})
    srows = S[["wid_new", "slot"]].rename(columns={"wid_new": "wid"}).drop_duplicates().reset_index(drop=True)
    # activity of the new wallets
    if practice in ("rotation", "fresh_wallet"):
        act_new = Xk.groupby("wid_new")["ns"].sum().astype(float)
    else:
        act_new = pd.Series(act_arr[inst.set_index("iid").loc[keys["iid"], "ev_wid"].to_numpy()], index=keys["wid_new"].to_numpy())
    pairs = keys.merge(inst[["iid", "partner_wid", "key", "ia", "ib"]], on="iid")
    # keep the pair's orientation: the copy takes the evader's slot (a or b), so the order-dependent last bit of features such as P22 equals the control's (found by the identity gate: swapping the order flipped
    # 8 of 10,000 pairs across a tree-split threshold of the model)
    ev_is_a = (pairs["ia"].to_numpy(np.int64) == inst.set_index("iid").loc[pairs["iid"], "ev_wid"].to_numpy(np.int64))
    pairs["pa"] = np.where(ev_is_a, pairs["wid_new"], pairs["partner_wid"]).astype(np.int64)
    pairs["pb"] = np.where(ev_is_a, pairs["partner_wid"], pairs["wid_new"]).astype(np.int64)
    draws = Xk[["iid", "block", "wid_new", "ev_wid", "mint", "ts", "slot", "ss", "ls", "er", "n", "fk", "ns", "draw", "shift"]].copy()
    draws["slot_new"] = draws["slot"].to_numpy(np.int64) + draws["shift"].to_numpy(np.int64)       # the slot of the perturbed row (slot is the base slot)
    return rows, srows, pairs, act_new, draws, inst, len(keys)


def install_and_compute(ps, rows, srows, pairs, act_new, act_arr, sd):
    con = ps.con
    con.register("synth_rows", rows)
    con.execute("create or replace table wtx as select * from wtx_base union all select wid, mint, ts, slot, ss, ls, er, n from synth_rows")
    con.register("synth_slots", srows)
    con.execute("create or replace table slots as select * from slots_base union all select wid, slot from synth_slots")
    ext = np.zeros(int(max(act_new.index.max(), len(act_arr) - 1)) + 1)
    ext[:len(act_arr)] = act_arr
    ext[act_new.index.to_numpy()] = act_new.to_numpy()
    F = pf.compute(con, pairs[["pa", "pb"]].to_numpy(np.int64), ext, sd)
    con.unregister("synth_rows")
    con.unregister("synth_slots")
    con.execute("create or replace table wtx as select * from wtx_base")
    con.execute("create or replace table slots as select * from slots_base")
    return F


# ------------------------------------------------------------------ statistics
def ap(y, s):
    return float(average_precision_score(y, s))


def boot_drop(pos_c, pos_p, neg_c, neg_p, comp, seed, reps):
    """paired bootstrap of AUPRC(control) - AUPRC(perturbed): positive components resampled together, negatives resampled together (the same indices in both arms)"""
    rng = np.random.default_rng(seed)
    groups = pd.Series(np.arange(len(pos_c))).groupby(comp).apply(np.asarray).tolist()
    ny = len(neg_c)
    out = np.empty(reps)
    for r in range(reps):
        p = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        n = rng.integers(0, ny, ny)
        y = np.r_[np.ones(len(p)), np.zeros(len(n))]
        out[r] = ap(y, np.r_[pos_c[p], neg_c[n]]) - ap(y, np.r_[pos_p[p], neg_p[n]])
    return out


def cell_stats(signal, practice, strength, variant, pos_c, pos_p, neg_c, neg_p, pairs_orig, reps, seed_tag):
    keep = ~np.isnan(pos_p)
    pc, pp = pos_c[keep], pos_p[keep]
    if neg_p is None:
        nc, npp = neg_c, neg_c
    else:
        nk = ~np.isnan(neg_p)
        nc, npp = neg_c[nk], neg_p[nk]
    y = np.r_[np.ones(len(pc)), np.zeros(len(nc))]
    apc, app = ap(y, np.r_[pc, nc]), ap(np.r_[np.ones(len(pp)), np.zeros(len(npp))], np.r_[pp, npp])
    aucc, aucp = auc_rank(pc, nc), auc_rank(pp, npp)
    comp = components(pairs_orig[keep])
    seed = matching.cell_seed("rqc_boot", signal, practice, strength, variant)
    d = boot_drop(pc, pp, nc, npp, comp, seed, reps)
    return {"signal": signal, "practice": practice, "strength": strength, "variant": variant, "n_pos": int(keep.sum()), "n_pos_dropped": int((~keep).sum()), "n_neg": int(len(nc)),
            "auprc_control": apc, "auprc_perturbed": app, "drop": apc - app, "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)),
            "p_one_sided": float((1 + (d <= 0).sum()) / (reps + 1)), "auc_control": aucc, "auc_perturbed": aucp, "auc_drop": aucc - aucp, "reps": reps}


def holm(pvals: dict) -> dict:
    order = sorted(pvals, key=lambda k: pvals[k])
    m, adj, run = len(order), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * pvals[k]))
        adj[k] = run
    return adj


def main() -> None:
    ap_ = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap_.add_argument("--go", default="")
    ap_.add_argument("--no-log", action="store_true")
    ap_.add_argument("--out", type=Path, default=OUT_DEFAULT)
    ap_.add_argument("--smoke", action="store_true", help="rehearsal only: a few hundred pairs, few resamples, no logging")
    ap_.add_argument("--signals", default=",".join(SIGNALS))
    args = ap_.parse_args()
    rehearsal = args.go == REHEARSAL_GO
    # ---- guards
    if args.go not in (GO, REHEARSAL_GO):
        refuse("it needs its go string, the protocol approved, committed, pushed and tagged, and a single logged run.")
    if rehearsal:
        args.no_log = True
        if args.out.resolve() == OUT_DEFAULT.resolve():
            refuse("the rehearsal must not write the result file.")
    else:
        if args.smoke:
            refuse("--smoke is for the rehearsal only.")
        if args.no_log:
            if args.out.resolve() == OUT_DEFAULT.resolve():
                refuse("a replay (--no-log) needs a different --out; it must not overwrite the result file.")
        else:
            if explog.RQC_RUN_LOG_PATH.exists() and explog.count(explog.RQC_RUN_LOG_PATH) > 0:
                refuse("a logged run already exists (results/rqc_run_log.csv): the run is made once.")
            if OUT_DEFAULT.exists():
                refuse("results/rqc_simulation.md already exists: the run is made once.")
            if git("status", "--porcelain"):
                refuse("the working tree is not clean; the run is made at the commit tagged " + TAG + ".")
            if not git("rev-list", "-n", "1", TAG) or git("rev-parse", "HEAD") != git("rev-list", "-n", "1", TAG):
                refuse(f"HEAD is not the commit tagged {TAG}.")
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=explog.RQC_RUN_LOG_PATH))
    suf = "_smoke" if args.smoke else ("_reh" if rehearsal else "")
    window = "val"
    limit = 300 if args.smoke else 0
    reps_fam, reps_oth = (60, 40) if args.smoke else (REPS_FAMILY, REPS_OTHER)
    signals = args.signals.split(",")
    # ---- frozen inputs and the validation pairs
    con0 = duckdb.connect()
    rd = lambda n: con0.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Md, sdd = rd("verify_pf_pairs.parquet"), rd("verify_pf_sd.parquet")
    Md["key"] = Md["ia"].to_numpy(np.int64) * 4294967296 + Md["ib"].to_numpy(np.int64)
    choice = rr.frozen_choice()
    sd = (float(sdd["sd_ln_act"][0]), float(sdd["sd_size"][0]))
    Mv, Wv, ps = rr.build_pairs(window, sd)
    log("validation pair table built")
    con = ps.con
    con.execute("create or replace table wtx_base as select * from wtx")
    con.execute("create or replace table slots_base as select * from slots")
    act_arr = np.zeros(ps.max_wid + 1)
    a_ = con.execute("select wid, act from act").fetchnumpy()
    act_arr[a_["wid"]] = a_["act"]
    # ---- models and control scores (configuration C only)
    cells = {c["name"]: c for c in heldout.cells()}
    logged = {}
    lg = pd.read_csv(explog.RQA_VAL_LOG_PATH)
    for p, r in zip(lg[(lg["script"] == "model_val_read.py") & (lg["test"] == "model_cell")]["params"], lg[(lg["script"] == "model_val_read.py") & (lg["test"] == "model_cell")]["result"]):
        q = json.loads(p)
        logged[(q["cell"], q["eval"], q["subset"])] = json.loads(r)
    saved = rd("verify_model_val_scores.parquet").set_index(["cell", "key"])["b2"]
    models, control, evmeta = {}, {}, {}
    for s in signals:
        cell = cells[f"C:{s}"]
        cols = heldout.columns(cell)
        dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        g = choice[cell["name"]]
        m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), b2.GRID[g], matching.cell_seed("b2val", cell["name"], g))
        tp = Mv[Mv["signal"].isin(cell["eval"])].drop_duplicates("key").reset_index(drop=True)
        tp["b2"] = b2.score(m, tp[cols].to_numpy(float))
        models[s], control[s] = (m, cols), tp.set_index("key")
        # gate G1(a): the control reproduces the saved and logged E-028 step 2b numbers
        sv = saved.loc[cell["name"]].reindex(tp["key"]).to_numpy()
        diff = float(np.nanmax(np.abs(sv - tp["b2"].to_numpy())))
        E = tp[tp["signal"] == s]
        yy = E["label"].to_numpy()
        apc = ap(yy, E["b2"].to_numpy())
        lgd = logged[(cell["name"], s, "full")]["auprc_b2"]
        if diff > 1e-6 or abs(apc - lgd) > 6e-5:
            sys.exit(f"gate G1 failed for {cell['name']}: scores differ from E-028 step 2b by {diff:.1e}, AUPRC {apc:.4f} against logged {lgd:.4f}; nothing was written")
        log(f"{cell['name']}: control reproduces E-028 step 2b (scores to {diff:.1e}, AUPRC {apc:.4f} = logged {lgd:.4f})")
    # ---- instances and evader tables
    inst_pos = {s: make_instances(Mv, s, "pos", limit) for s in signals}
    inst_neg = {s: make_instances(Mv, s, "neg", limit * 10 if limit else 0) for s in SYMMETRIC_SIGNALS if s in signals}
    ev_all = np.concatenate([i["ev_wid"].to_numpy() for i in list(inst_pos.values()) + list(inst_neg.values())])
    evb, st = evader_tables(ps, ev_all, window)
    log(f"evader tables: {len(evb):,} wallet-token rows, {len(st):,} slot rows for {len(np.unique(ev_all)):,} wallets")
    base_id = ps.max_wid + 1

    def run_condition(s, which, practice, strength, tag):
        inst = inst_pos[s] if which == "pos" else inst_neg[s]
        rows, srows, pairs, act_new, draws, inst2, nk = apply_practice(ps, inst, evb, st, practice, strength, f"{s}_{which}_{tag}", window, base_id, act_arr)
        F = install_and_compute(ps, rows, srows, pairs, act_new, act_arr, sd)
        m, cols = models[s]
        pairs = pairs.copy()
        pairs["score"] = b2.score(m, F[cols].to_numpy(float))
        return pairs, F, draws, act_new

    results, saves, neg_used = [], {"features": [], "draws": [], "scores": [], "sym": []}, {}
    # ---- gate G1(b): identity through the same code path reproduces the control rows of the evader pairs
    for s in signals[:1] if args.smoke else signals:
        for practice in IDENTITY:
            pairs, F, _, _ = run_condition(s, "pos", practice, IDENTITY[practice], "identity")
            cs = control[s]
            c_scores = cs.loc[pairs["key"], "b2"].to_numpy()
            sd_ = float(np.nanmax(np.abs(pairs["score"].to_numpy() - c_scores)))
            if sd_ > 1e-9:
                sys.exit(f"gate G1 (identity) failed for {s} / {practice}: the unperturbed copies score differently from the control by {sd_:.1e}; nothing was written")
            log(f"identity gate {s} / {practice}: copies score exactly as the control (max difference {sd_:.1e})")
    # ---- the conditions
    for s in signals:
        E1 = inst_pos[s]
        cs = control[s]
        pos_c = cs.loc[E1["key"], "b2"].to_numpy()
        neg_keys = Mv[(Mv["signal"] == s) & (Mv["label"] == 0)].drop_duplicates("key").sort_values("key")["key"].to_numpy()
        if limit:
            neg_keys = inst_neg[s]["key"].to_numpy() if s in inst_neg else neg_keys[:limit * 10]
        neg_used[s] = neg_keys
        neg_c_all = cs.loc[neg_keys, "b2"].to_numpy()
        pairs_orig = E1[["ia", "ib"]].to_numpy()
        for practice, spec in PRACTICES.items():
            for strength in spec["grid"]:
                is_primary = strength == spec["primary"]
                pairs, F, draws, act_new = run_condition(s, "pos", practice, strength, "main")
                n_orig = len(E1)
                if practice == "rotation":
                    agg = pairs.groupby("iid")["score"].agg(["max", "mean"]).reindex(np.arange(n_orig))
                    variants = {"primary": agg["mean"].to_numpy(), **({"max_aggregate": agg["max"].to_numpy()} if is_primary else {})}
                    blocks = pairs.groupby("iid").size().reindex(np.arange(n_orig)).fillna(0)
                    low = float((act_new < FLOOR_SWAPS).mean())
                    cov = {"mean_blocks_per_evader": float(blocks.mean()), "share_addresses_below_floor": low}
                else:
                    sc = pairs.set_index("iid")["score"].reindex(np.arange(n_orig))
                    variants = {"primary": sc.to_numpy()}
                    cov = {}
                feat_nan = float(F[["P17", "P24"]].isna().any(axis=1).mean())
                for vname, pos_p in variants.items():
                    reps = reps_fam if (s == "transfer" and is_primary and vname == "primary") else reps_oth
                    row = cell_stats(s, practice, strength, vname, pos_c, pos_p, neg_c_all, None, pairs_orig, reps, "main")
                    row.update({"primary_strength": bool(is_primary), "share_undefined_timing_or_slot_perturbed": feat_nan, **cov})
                    results.append(row)
                    log(f"{s} / {practice} {strength} [{vname}]: drop {row['drop']:+.4f} [{row['lo']:+.4f}, {row['hi']:+.4f}]  p {row['p_one_sided']:.4f}  ({row['n_pos_dropped']} pairs dropped)")
                saves["scores"].append(pairs[["iid", "wid_new", "partner_wid", "key", "score"]].assign(signal=s, practice=practice, strength=strength))
                if is_primary:
                    saves["features"].append(F.assign(signal=s, practice=practice, strength=strength, key=pairs["key"].to_numpy(), iid=pairs["iid"].to_numpy(), wid_new=pairs["wid_new"].to_numpy(), partner=pairs["partner_wid"].to_numpy()))
                    saves["draws"].append(draws.assign(signal=s, practice=practice, strength=strength))
                    if s in SYMMETRIC_SIGNALS and s in inst_neg:
                        npairs, nF, _, _ = run_condition(s, "neg", practice, strength, "sym")
                        nsc = npairs.set_index("iid")["score"].reindex(np.arange(len(inst_neg[s]))).to_numpy() if practice != "rotation" else npairs.groupby("iid")["score"].mean().reindex(np.arange(len(inst_neg[s]))).to_numpy()
                        saves["sym"].append(pd.DataFrame({"iid": np.arange(len(inst_neg[s])), "key": inst_neg[s]["key"].to_numpy(), "score": nsc}).assign(signal=s, practice=practice, strength=strength))
                        pos_p = variants["primary"]
                        row = cell_stats(s, practice, strength, "symmetric", pos_c, pos_p, neg_c_all, nsc, pairs_orig, reps_oth, "sym")
                        row.update({"primary_strength": True})
                        results.append(row)
                        log(f"{s} / {practice} {strength} [symmetric]: drop {row['drop']:+.4f} [{row['lo']:+.4f}, {row['hi']:+.4f}]")
    R = pd.DataFrame(results)
    # ---- outcome rules (declared in the protocol): the four practices at the primary strength in the transfer cell, Holm at 0.05
    fam = R[(R["signal"] == "transfer") & (R["primary_strength"]) & (R["variant"] == "primary")]
    pv = {r.practice: r.p_one_sided for r in fam.itertuples()}
    adj = holm(pv) if pv else {}
    verdict = {}
    for r in fam.itertuples():
        if r.drop < 0 and r.hi < 0:
            verdict[r.practice] = "reversed"
        elif adj[r.practice] <= ALPHA and r.drop > 0:
            verdict[r.practice] = "supported"
        else:
            verdict[r.practice] = "not supported"
    # ---- outputs
    duck = duckdb.connect()
    for name, df_ in (("features", pd.concat(saves["features"], ignore_index=True) if saves["features"] else pd.DataFrame()), ("draws", pd.concat(saves["draws"], ignore_index=True) if saves["draws"] else pd.DataFrame()),
                      ("scores", pd.concat(saves["scores"], ignore_index=True) if saves["scores"] else pd.DataFrame()), ("sym", pd.concat(saves["sym"], ignore_index=True) if saves["sym"] else pd.DataFrame())):
        if len(df_):
            if "ls" in df_.columns:
                df_["ls"] = df_["ls"].astype(float)
            duck.register("tmp_df", df_)
            duck.execute(f"copy (select * from tmp_df) to '{(D / f'verify_rqc_{name}{suf}.parquet').as_posix()}' (format parquet)")
            duck.unregister("tmp_df")
    ctl = pd.concat([control[s].reset_index()[["key", "signal", "label", "ia", "ib", "b2"]].assign(cell=f"C:{s}", used=lambda d, s=s: np.where(d["label"] == 1, d["key"].isin(inst_pos[s]["key"]), d["key"].isin(neg_used[s]))) for s in signals], ignore_index=True)
    duck.register("ctl", ctl)
    duck.execute(f"copy (select * from ctl) to '{(D / f'verify_rqc_control{suf}.parquet').as_posix()}' (format parquet)")
    (D / f"verify_rqc_results{suf}.json").write_text(json.dumps({"results": results, "holm_adjusted": adj, "verdict": verdict, "meta": {"smoke": bool(args.smoke), "rehearsal": bool(rehearsal), "reps_family": reps_fam, "reps_other": reps_oth, "signals": signals, "window": window}}, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    f3 = lambda x: f"{x:+.3f}"
    L = [f"# RQ-c evasion simulation ({'RUN (E-042; single logged run)' if not rehearsal else 'REHEARSAL on the validation window (not a result; code check only)'}; validation window; EXPLORATORY simulation)", "",
         "Generated by `scripts/rqc_simulation.py` (`docs/RQC_SIMULATION_PROTOCOL.md`, decisions D62, D63). **A simulation of four simple practices on real trade records of the validation window, not a measurement of real evasion; the validation window is already exposed to model choice (X-28); the locked test was not touched; no model was re-fitted.** "
         "One wallet of each positive pair (seeded coin flip) applies the practice; its partner and all negatives stay untouched; the pair features are recomputed by the same code as the control; the frozen models of E-034 (B2, configuration C) re-score the pairs. "
         "The drop is AUPRC(control) minus AUPRC(perturbed) at 10:1 on the same pairs, paired component bootstrap. Scope caveat: one platform, one period, a small bot-heavy linkable subset, proxy labels (`docs/STATUS.md` section 5).", "",
         "**Gates passed:** G1 (the control reproduces the saved scores and the logged AUPRC of E-028 step 2b; the unperturbed copies of the evader pairs score exactly as the control, for jitter, delay and rotation).", "",
         "## 1. Outcome by the rules declared before the run (transfer, configuration C, primary strength, one-sided p, Holm at 0.05 over the four practices)", "",
         "| practice | primary strength | AUPRC control | AUPRC perturbed | drop [95% CI] | AUC drop | p | Holm-adjusted p | outcome |", "|---|---|---|---|---|---|---|---|---|"]
    for r in fam.itertuples():
        L.append(f"| {PRACTICES[r.practice]['label']} | {r.strength} | {r.auprc_control:.3f} | {r.auprc_perturbed:.3f} | {f3(r.drop)} [{f3(r.lo)}, {f3(r.hi)}] | {f3(r.auc_drop)} | {r.p_one_sided:.4f} | {adj[r.practice]:.4f} | **{verdict[r.practice]}** |")
    for sg in signals:
        L += ["", f"## {'2' if sg == 'transfer' else '3' if sg == 'funder' else '4'}. Dose response: {sg}-linked pairs (configuration C; descriptive{'' if sg != 'transfer' else ' beside the primary cell'})", "",
              "| practice | strength | pairs kept | pairs dropped | AUPRC control | AUPRC perturbed | drop [95% CI] | AUC drop |", "|---|---|---|---|---|---|---|---|"]
        for r in R[(R["signal"] == sg) & (R["variant"] == "primary")].itertuples():
            L.append(f"| {r.practice} | {r.strength}{' (primary)' if r.primary_strength else ''} | {r.n_pos:,} | {r.n_pos_dropped:,} | {r.auprc_control:.3f} | {r.auprc_perturbed:.3f} | {f3(r.drop)} [{f3(r.lo)}, {f3(r.hi)}] | {f3(r.auc_drop)} |")
    sym = R[R["variant"] == "symmetric"]
    if len(sym):
        L += ["", "## 5. Sensitivity: the same practice also applied to one wallet of every negative pair (transfer; separates an evasion effect from a generic effect of noise)", "",
              "| practice | strength | drop [95% CI] | primary-design drop |", "|---|---|---|---|"]
        for r in sym.itertuples():
            pr = fam[fam["practice"] == r.practice].iloc[0]["drop"]
            L.append(f"| {r.practice} | {r.strength} | {f3(r.drop)} [{f3(r.lo)}, {f3(r.hi)}] | {f3(pr)} |")
    max_ = R[R["variant"] == "max_aggregate"]
    if len(max_):
        L += ["", "## 6. Sensitivity: rotation scored by the maximum over the evader's addresses (the observer's best case; biased upward by construction, so a negative drop is expected and is not a finding)", "",
              "| signal | drop, mean (primary) [95% CI] | drop, maximum [95% CI] |", "|---|---|---|"]
        for r in max_.itertuples():
            pr = R[(R["signal"] == r.signal) & (R["practice"] == "rotation") & (R["variant"] == "primary") & (R["strength"] == r.strength)].iloc[0]
            L.append(f"| {r.signal} | {f3(pr['drop'])} [{f3(pr['lo'])}, {f3(pr['hi'])}] | {f3(r.drop)} [{f3(r.lo)}, {f3(r.hi)}] |")
    cov = R[(R["variant"] == "primary") & (R["primary_strength"])]
    L += ["", "## 7. Coverage at the primary strength", "", "| signal | practice | pairs dropped | share of perturbed pairs with timing or slot features undefined | rotation: mean addresses per evader | share of addresses below 5 swaps |", "|---|---|---|---|---|---|"]
    for r in cov.itertuples():
        L.append(f"| {r.signal} | {r.practice} | {r.n_pos_dropped:,} | {r.share_undefined_timing_or_slot_perturbed:.1%} | {'' if pd.isna(getattr(r, 'mean_blocks_per_evader', np.nan)) else format(r.mean_blocks_per_evader, '.1f')} | {'' if pd.isna(getattr(r, 'share_addresses_below_floor', np.nan)) else format(r.share_addresses_below_floor, '.1%')} |")
    L += ["", "## What this does not show", "",
          "Nothing about real evasion, adaptive adversaries or adaptive defenders (the model is not re-fitted on perturbed data); nothing about any person. The four practices, their strengths and the evader rule are our assumptions; the dose tables show their influence. "
          "A drop measures how much the frozen model leans on the behaviour a practice changes, not the effort an adversary needs. Positives are signal-linked pairs (a proxy for common control) in a bot-heavy population; configuration C only; one window that is already exposed (X-28), so the result is exploratory by design; funder and bundle are descriptive.", ""]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    if not args.no_log:
        for r in results:
            record("rqc_simulation.py", "val", "cell_result", {k: r[k] for k in ("signal", "practice", "strength", "variant")},
                   {k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items() if k not in ("signal", "practice", "strength", "variant")})
        record("rqc_simulation.py", "val", "verdict", {"alpha": ALPHA, "family": "four practices, transfer, configuration C, primary strength"}, {"holm_adjusted": {k: round(v, 5) for k, v in adj.items()}, "verdict": verdict})
    log(f"wrote {args.out}; outcome {verdict}")


if __name__ == "__main__":
    main()
