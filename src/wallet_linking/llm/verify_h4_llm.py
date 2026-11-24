"""Independent verifier for the H4 language-model run (protocol section 3).

Deliberately does NOT import the producing scripts. The serialisation, the
metrics and the bootstrap are re-implemented here from the protocol text, so a
mistake in one place does not cancel itself out in the other.

Checks:
  1. the serialised input rebuilt from the saved features equals what the run
     would have produced (sample), and contains no address-like string (G3)
  2. re-scoring a sample from the saved adapter reproduces the saved scores (G4)
  3. AUPRC and AUC recomputed with sklearn from the saved scores equal the
     logged metrics
  4. the bootstrap is re-implemented and the primary interval recomputed
  5. no evaluation pair appears in the training file (G2)
  6. the adapter sha256 equals the logged one

    python verify_h4_llm.py --result results/h4_llm_run.json --adapter $HOME/h4_adapter \
        --train h4_dev_transfer.parquet
    python verify_h4_llm.py --selftest          # G5: the checks catch corruptions
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

FAILS: list[str] = []
ADDR = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")
FPR_POINTS = (1e-2, 1e-3)
PRECISION_POINTS = (0.90, 0.95)
K_POINTS = (100, 1000)
PAUC_MAX_FPR = 0.01


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def rebuild_prompt(row) -> str:
    """Re-implementation of the protocol's template, written from section 3 rather
    than imported, so this is an independent reading of the same specification."""
    body = "\n".join(
        f"P{i:02d}=" + ("n/a" if pd.isna(row[f"P{i:02d}"]) else f"{float(row[f'P{i:02d}']):.4f}")
        for i in range(1, 31)
    )
    return ("Two cryptocurrency wallets are described by 30 numeric behaviour features.\n"
            + body
            + "\nAre these two wallets controlled by the same operator? Answer Yes or No.\nAnswer:")


def adapter_sha(path: Path) -> str:
    return hashlib.sha256(
        b"".join(sorted(f.read_bytes() for f in path.rglob("*") if f.is_file()))
    ).hexdigest()


def comp_labels(pos_pairs: np.ndarray) -> np.ndarray:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    wid = np.unique(pos_pairs.ravel())
    pos = pd.Series(np.arange(len(wid)), index=wid)
    ia, ib = pos.loc[pos_pairs[:, 0]].to_numpy(), pos.loc[pos_pairs[:, 1]].to_numpy()
    _, lab = connected_components(
        coo_matrix((np.ones(len(ia)), (ia, ib)), shape=(len(wid), len(wid))), directed=False)
    return lab[ia]


def redo_boot(y, sa, sb, pos_comp, seed, reps):
    rng = np.random.default_rng(seed)
    pi, ni = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    groups = pd.Series(np.arange(len(pi))).groupby(pos_comp).apply(np.asarray).tolist()
    d = np.empty(reps)
    for r in range(reps):
        p = pi[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        n = ni[rng.integers(0, len(ni), len(ni))]
        idx = np.r_[p, n]
        d[r] = (average_precision_score(y[idx], sa[idx])
                - average_precision_score(y[idx], sb[idx]))
    return d


def redo_operating_points(y: np.ndarray, s: np.ndarray) -> dict:
    """Operating-point metrics by cumulative counting over the sorted scores."""
    y = np.asarray(y).astype(int)
    s = np.asarray(s, float)
    P, N = int(y.sum()), int((1 - y).sum())

    order = np.argsort(-s, kind="stable")
    ys, ss = y[order], s[order]
    tp = np.cumsum(ys)
    fp = np.cumsum(1 - ys)

    # a threshold may only fall at the end of a run of equal scores
    ends = np.nonzero(np.r_[ss[:-1] != ss[1:], True])[0]
    tp_e, fp_e = tp[ends], fp[ends]
    fpr_e, tpr_e = fp_e / N, tp_e / P
    k_e = tp_e + fp_e

    out: dict = {}

    # partial AUC over the low-FPR region, normalised by its width
    m = fpr_e <= PAUC_MAX_FPR
    if m.sum() >= 1:
        f = np.r_[0.0, fpr_e[m]]
        t = np.r_[0.0, tpr_e[m]]
        if f[-1] < PAUC_MAX_FPR:
            f = np.r_[f, PAUC_MAX_FPR]
            t = np.r_[t, np.interp(PAUC_MAX_FPR, np.r_[0.0, fpr_e], np.r_[0.0, tpr_e])]
        out[f"pauc_fpr{PAUC_MAX_FPR:g}"] = float(np.trapezoid(t, f) / PAUC_MAX_FPR)
    else:
        out[f"pauc_fpr{PAUC_MAX_FPR:g}"] = None

    for target in FPR_POINTS:
        ok = np.nonzero(fpr_e <= target)[0]
        if ok.size == 0 or k_e[ok[-1]] == 0:
            out[f"precision_at_fpr{target:g}"] = None
        else:
            i = ok[-1]
            out[f"precision_at_fpr{target:g}"] = float(tp_e[i] / k_e[i])

    for k in K_POINTS:
        if k > len(ys):
            out[f"precision_at_{k}"] = None
            continue
        j = int(np.searchsorted(k_e, k, side="left"))
        if j >= len(k_e):
            out[f"precision_at_{k}"] = None
        elif k_e[j] == k or j == 0:
            out[f"precision_at_{k}"] = float(tp_e[j] / k)
        else:
            span = k_e[j] - k_e[j - 1]
            frac = (k - k_e[j - 1]) / span if span > 0 else 0.0
            out[f"precision_at_{k}"] = float((tp_e[j - 1] + frac * (tp_e[j] - tp_e[j - 1])) / k)

    prec_e = tp_e / k_e
    for target in PRECISION_POINTS:
        ok = prec_e >= target
        out[f"recall_at_precision{target:g}"] = float(tpr_e[ok].max()) if ok.any() else 0.0

    return out


def check_operating_points(res: dict, sc, check) -> None:
    """Recompute every logged operating-point metric and compare.

    `res` is the parsed result file, `sc` the saved score table, `check` the
    verifier's own PASS/FAIL helper.
    """
    y = sc["label"].to_numpy().astype(int)
    bad = []
    for row in res.get("metrics", []):
        m = row["model"]
        if m not in sc.columns:
            bad.append(f"{m}: no scores")
            continue
        got = redo_operating_points(y, sc[m].to_numpy())
        for k, v in got.items():
            if k not in row:
                continue
            logged = row[k]
            if (logged is None) != (v is None):
                bad.append(f"{m}.{k}: defined/undefined disagree")
            elif logged is not None and abs(float(logged) - v) > 1e-4:
                bad.append(f"{m}.{k}: logged {logged} vs {v:.5f}")
        if "distinct_scores" in row:
            if int(np.unique(sc[m].to_numpy()).size) != row["distinct_scores"]:
                bad.append(f"{m}.distinct_scores")
    check(not bad, "operating-point metrics recomputed independently equal the logged values"
                   + (f"; mismatches: {bad[:6]}" if bad else ""))


def verify(result_path: Path, adapter: Path | None, train: Path | None,
           pairs: Path | None, rescore: int) -> None:
    res = json.loads(result_path.read_text())
    sc = pd.read_parquet(result_path.with_suffix(".scores.parquet"))
    y = sc["label"].to_numpy().astype(int)

    check(len(sc) == res["pairs"], f"the score table has the logged number of pairs ({res['pairs']:,})")
    check(int(y.sum()) == res["positives"], f"positives match the logged count ({res['positives']:,})")

    # 3. metrics recomputed from the saved scores
    bad = []
    for row in res["metrics"]:
        m = row["model"]
        if m not in sc.columns:
            bad.append(f"{m} missing")
            continue
        v = sc[m].to_numpy()
        if abs(average_precision_score(y, v) - row["auprc"]) > 1e-4:
            bad.append(f"{m} AUPRC")
        if abs(roc_auc_score(y, v) - row["auc"]) > 1e-4:
            bad.append(f"{m} AUC")
    check(not bad, f"AUPRC and AUC recomputed with sklearn equal the logged metrics ({len(res['metrics'])} rows)"
                   + (f"; mismatches: {bad}" if bad else ""))
    check_operating_points(res, sc, check)

    # 4. bootstrap re-implemented
    if "primary" in res and "b2" in sc.columns:
        p = res["primary"]
        mean_key = "difference" if "difference" in p else "auprc_difference"
        pc = comp_labels(sc.loc[sc["label"] == 1, ["ia", "ib"]].to_numpy())
        d = redo_boot(y, sc["ft"].to_numpy(), sc["b2"].to_numpy(), pc, p["seed"], p["reps"])
        lo = float(np.quantile(d, 0.05))
        check(abs(float(np.mean(d)) - p[mean_key]) < 2e-3,
              "the bootstrap mean difference is reproduced")
        check(abs(lo - p["one_sided_95_lower"]) < 2e-3,
              "the one-sided 95% lower bound is reproduced")
        check((lo > 0) == (p["verdict"] == "supported"),
              f"the verdict follows the rule ({p['verdict']})")

    # 1. serialisation rebuilt, and G3
    if pairs is not None:
        df = pd.read_parquet(pairs)
        s = df.head(rescore)
        prompts = [rebuild_prompt(r) for _, r in s.iterrows()]
        check(not any(ADDR.search(p) for p in prompts),
              f"G3: no address-like string in {len(prompts)} rebuilt inputs")
        check(all(len(p.splitlines()) == 33 for p in prompts),
              "every rebuilt input has the fixed template shape")

        # 2. re-score a sample from the saved adapter
        if adapter is not None and rescore:
            import torch
            from peft import PeftModel
            from transformers import AutoModelForCausalLM, AutoTokenizer
            tok = AutoTokenizer.from_pretrained(res["base_model"], revision=res["revision"])
            tok.padding_side = "left"
            if tok.pad_token is None:
                tok.pad_token = tok.eos_token
            m = AutoModelForCausalLM.from_pretrained(
                res["base_model"], revision=res["revision"],
                dtype=torch.float16, attn_implementation="sdpa").cuda()
            m.config.pad_token_id = tok.pad_token_id
            m = PeftModel.from_pretrained(m, adapter).eval()
            yes = tok(" Yes", add_special_tokens=False).input_ids[-1]
            no = tok(" No", add_special_tokens=False).input_ids[-1]
            got = []
            with torch.no_grad():
                for i in range(0, len(prompts), 16):
                    enc = tok(prompts[i:i + 16], return_tensors="pt", padding=True,
                              add_special_tokens=False).to("cuda")
                    lp = torch.log_softmax(m(**enc).logits[:, -1, :].float(), dim=-1)
                    got.extend((lp[:, yes] - lp[:, no]).cpu().tolist())
            check(np.allclose(got, sc["ft"].to_numpy()[:len(got)], atol=1e-4),
                  f"G4: re-scoring {len(got)} pairs from the saved adapter reproduces the saved scores")

    # 5. G2 leak check
    if train is not None and pairs is not None:
        t, e = pd.read_parquet(train), pd.read_parquet(pairs)
        k = lambda d: set(zip(d["signal"], d["ia"].astype(int), d["ib"].astype(int)))
        check(not (k(t) & k(e)), "G2: no evaluation pair appears in the training file")

    # 6. adapter identity
    if adapter is not None:
        check(adapter_sha(adapter) == res["adapter_sha256"],
              "the adapter sha256 equals the logged one")


def selftest() -> None:
    """G5: corrupt each thing the verifier checks and confirm it is caught."""
    rng = np.random.default_rng(0)
    n = 2000
    y = (rng.random(n) < 0.0909).astype(int)
    ft = rng.normal(y * 0.8, 1.0)
    b2 = rng.normal(y * 0.6, 1.0)
    ia = rng.integers(0, 500, n)
    ib = ia + rng.integers(1, 50, n)
    sc = pd.DataFrame({"ft": ft, "b2": b2, "label": y, "ia": ia, "ib": ib})
    pc = comp_labels(sc.loc[sc["label"] == 1, ["ia", "ib"]].to_numpy())
    d = redo_boot(y, ft, b2, pc, 1, 100)
    res = {
        "pairs": n, "positives": int(y.sum()), "base_model": "x", "revision": "x",
        "metrics": [{"model": "ft", "auprc": round(float(average_precision_score(y, ft)), 5),
                     "auc": round(float(roc_auc_score(y, ft)), 5)}],
        "primary": {"auprc_difference": round(float(np.mean(d)), 5),
                    "one_sided_95_lower": round(float(np.quantile(d, 0.05)), 5),
                    "reps": 100, "seed": 1,
                    "verdict": "supported" if float(np.quantile(d, 0.05)) > 0 else "not better than B2"},
        "adapter_sha256": "deadbeef",
    }
    tmp = Path("/tmp/h4_selftest.json")
    tmp.write_text(json.dumps(res))
    sc.to_parquet(tmp.with_suffix(".scores.parquet"), index=False)

    cases = {
        "clean": lambda r: r,
        "metric tampered": lambda r: {**r, "metrics": [{**r["metrics"][0], "auprc": r["metrics"][0]["auprc"] + 0.05}]},
        "positives tampered": lambda r: {**r, "positives": r["positives"] + 7},
        "bound tampered": lambda r: {**r, "primary": {**r["primary"], "one_sided_95_lower": r["primary"]["one_sided_95_lower"] + 0.2}},
        "verdict tampered": lambda r: {**r, "primary": {**r["primary"], "verdict": "supported" if r["primary"]["verdict"] != "supported" else "not better than B2"}},
	"operating point tampered": lambda r: {**r, "metrics": [{**r["metrics"][0], "precision_at_100": 0.99}] + r["metrics"][1:]},
    }
    ok = True
    for name, f in cases.items():
        FAILS.clear()
        tmp.write_text(json.dumps(f(json.loads(json.dumps(res)))))
        print(f"\n--- {name} ---")
        verify(tmp, None, None, None, 0)
        caught = bool(FAILS)
        expected = name != "clean"
        print(f"  -> {'caught' if caught else 'not caught'} (expected {'caught' if expected else 'clean'})")
        ok &= caught == expected
    print("\nG5 SELFTEST " + ("PASSED" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--result")
    ap.add_argument("--adapter")
    ap.add_argument("--train")
    ap.add_argument("--pairs")
    ap.add_argument("--rescore", type=int, default=64)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    if not a.result:
        ap.error("--result is required unless --selftest is given")
    verify(Path(a.result), Path(a.adapter) if a.adapter else None,
           Path(a.train) if a.train else None,
           Path(a.pairs) if a.pairs else None, a.rescore)
    print("\n" + (f"{len(FAILS)} CHECK(S) FAILED" if FAILS else "ALL CHECKS PASSED"))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
