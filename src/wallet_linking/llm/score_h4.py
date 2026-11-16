"""H4: score the validation transfer pairs and compare against B2.

Protocol: docs/H4_LLM_PROTOCOL.md decisions 6, 7, 8, 9 and sections 3 and 5.

Comparators on the same pairs:
  ft    the fine-tuned adapter
  zs    the same base model, zero-shot, no adapter (decision 6)
  sp    the same base model with a structured prompt, no adapter (decision 6)
  b2    B2 recomputed on these pairs (gate G1)
  base  the best label-free baseline of A0, S0, AS0 on these pairs

Primary: AUPRC(ft) - AUPRC(b2), paired component bootstrap with 1,000
resamples, the same `boot` shape as rqa_locked_test_run.py. H4 is supported
if the one-sided 95% lower bound is above zero.

Guarded like M8 and M9 (decision 9): go string, clean tree, HEAD at the tag,
result written once. A rehearsal uses --go REHEARSE and writes nothing.

    python score_h4.py --pairs h4_val_transfer.parquet --adapter $HOME/h4_adapter \
        --out results/h4_llm_run.json --go RUN-H4-LLM-ONCE
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score, roc_auc_score
from transformers import AutoModelForCausalLM, AutoTokenizer

from serialise import ANSWER_NO, ANSWER_YES, FEATURES, check_no_address, serialise

GO = "RUN-H4-LLM-ONCE"
TAG = "h4-llm-protocol"
REPS = 1000
SEED = 20261103
BASE = "Qwen/Qwen2.5-7B"
REVISION = "d149729398750b98c0af14eb82c78cfe92750796"

STRUCTURED_PREFIX = (
    "You are comparing two cryptocurrency wallets. Each number below measures how similar "
    "the two wallets are on one dimension of trading behaviour: activity, trade size, holding "
    "style, shared tokens, entry timing, lead and lag, block slots, early entry and hour of day. "
    "Large similarity on many dimensions suggests one operator running both wallets.\n"
)


def git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()


def components(pos_pairs: np.ndarray) -> np.ndarray:
    """Component label per positive pair: positives sharing a wallet are one unit."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    wid = np.unique(pos_pairs.ravel())
    pos = pd.Series(np.arange(len(wid)), index=wid)
    ia, ib = pos.loc[pos_pairs[:, 0]].to_numpy(), pos.loc[pos_pairs[:, 1]].to_numpy()
    g = coo_matrix((np.ones(len(ia)), (ia, ib)), shape=(len(wid), len(wid)))
    _, lab = connected_components(g, directed=False)
    return lab[ia]


def boot(y, sa, sb, pos_comp, seed, reps):
    """Paired bootstrap of AUPRC(a) - AUPRC(b): positive components resampled,
    negatives resampled independently. Same shape as rqa_locked_test_run.boot."""
    rng = np.random.default_rng(seed)
    pi, ni = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    groups = pd.Series(np.arange(len(pi))).groupby(pos_comp).apply(np.asarray).tolist()
    d_pr, d_auc = np.empty(reps), np.empty(reps)
    for r in range(reps):
        p = pi[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        n = ni[rng.integers(0, len(ni), len(ni))]
        idx = np.r_[p, n]
        yy = y[idx]
        d_pr[r] = average_precision_score(yy, sa[idx]) - average_precision_score(yy, sb[idx])
        d_auc[r] = roc_auc_score(yy, sa[idx]) - roc_auc_score(yy, sb[idx])
    return d_pr, d_auc


@torch.no_grad()
def score_model(model, tok, prompts, batch: int) -> np.ndarray:
    """log P(Yes) - log P(No) at the final position. Rank only; no threshold."""
    yes = tok(ANSWER_YES, add_special_tokens=False).input_ids[-1]
    no = tok(ANSWER_NO, add_special_tokens=False).input_ids[-1]
    out = []
    for i in range(0, len(prompts), batch):
        enc = tok(prompts[i:i + batch], return_tensors="pt", padding=True,
                  add_special_tokens=False).to("cuda")
        lp = torch.log_softmax(model(**enc).logits[:, -1, :].float(), dim=-1)
        out.extend((lp[:, yes] - lp[:, no]).cpu().tolist())
        if i and i % (batch * 200) == 0:
            print(f"  {i:,}/{len(prompts):,}", flush=True)
    return np.asarray(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True, help="validation transfer pairs with P01..P30 and label")
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--b2-scores", help="parquet with a b2 column aligned to --pairs (gate G1)")
    ap.add_argument("--base-scores", help="parquet with a column per label-free baseline")
    ap.add_argument("--out", required=True)
    ap.add_argument("--go", required=True)
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()

    logged = args.go == GO
    if logged:
        if git("status", "--porcelain"):
            raise SystemExit("working tree is not clean")
        if git("rev-parse", "HEAD") != git("rev-parse", f"{TAG}^{{}}"):
            raise SystemExit(f"HEAD is not the commit tagged {TAG}")
        if Path(args.out).exists():
            raise SystemExit(f"{args.out} already exists; the run is single-use")
    else:
        print(f"rehearsal (go={args.go!r}): nothing will be written")

    df = pd.read_parquet(args.pairs)
    assert set(df["signal"].unique()) == {"transfer"}, "expected the transfer cell only"
    y = df["label"].to_numpy().astype(int)
    print(f"{len(df):,} pairs, {y.sum():,} positives")

    tok = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    prompts = [serialise(r) for _, r in df.iterrows()]
    check_no_address(prompts)                                     # G3
    lens = [len(tok(p, add_special_tokens=False).input_ids) for p in prompts[:2000]]
    assert max(lens) <= 512, f"prompt of {max(lens)} tokens exceeds the limit"
    print(f"G3 passed; prompt tokens max {max(lens)} on a 2,000-row sample")

    model = AutoModelForCausalLM.from_pretrained(
        BASE, revision=REVISION, dtype=torch.float16, attn_implementation="sdpa").cuda()
    model.config.pad_token_id = tok.pad_token_id
    model.eval()

    t0 = time.perf_counter()
    print("scoring zero-shot")
    s_zs = score_model(model, tok, prompts, args.batch)
    print("scoring structured prompt")
    s_sp = score_model(model, tok, [STRUCTURED_PREFIX + p for p in prompts], args.batch)

    from peft import PeftModel
    model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()
    print("scoring fine-tuned")
    s_ft = score_model(model, tok, prompts, args.batch)
    gpu_seconds = time.perf_counter() - t0

    # G4: determinism on the first batch
    again = score_model(model, tok, prompts[:args.batch], args.batch)
    g4 = bool(np.allclose(s_ft[:args.batch], again, atol=1e-5))
    print(f"G4 determinism: {g4}")

    scores = {"ft": s_ft, "zs": s_zs, "sp": s_sp}
    if args.b2_scores:
        scores["b2"] = pd.read_parquet(args.b2_scores)["b2"].to_numpy()
        assert len(scores["b2"]) == len(df), "B2 scores not aligned to the pairs"
    if args.base_scores:
        b = pd.read_parquet(args.base_scores)
        best = max(b.columns, key=lambda c: average_precision_score(y, b[c].to_numpy()))
        scores["base"] = b[best].to_numpy()
        print(f"best label-free baseline on these pairs: {best}")

    rows = [{"model": k, "auprc": round(float(average_precision_score(y, v)), 5),
             "auc": round(float(roc_auc_score(y, v)), 5)} for k, v in scores.items()]
    for r in rows:
        print(f"  {r['model']:5s} AUPRC {r['auprc']:.4f}  AUC {r['auc']:.4f}")

    result = {
        "pairs": len(df), "positives": int(y.sum()),
        "base_model": BASE, "revision": REVISION,
        "adapter_sha256": hashlib.sha256(
            b"".join(sorted(f.read_bytes() for f in Path(args.adapter).rglob("*") if f.is_file()))
        ).hexdigest(),
        "gpu": torch.cuda.get_device_name(0),
        "gpu_seconds_total": round(gpu_seconds, 1),
        "gpu_seconds_per_pair": round(gpu_seconds / (3 * len(df)), 5),
        "g3_no_address": True, "g4_deterministic": g4,
        "metrics": rows, "head": git("rev-parse", "HEAD"), "go": args.go,
    }

    if "b2" in scores:
        pc = components(df.loc[df["label"] == 1, ["ia", "ib"]].to_numpy())
        d_pr, d_auc = boot(y, s_ft, scores["b2"], pc, SEED, REPS)
        lo = float(np.quantile(d_pr, 0.05))                       # one-sided 95% lower bound
        result["primary"] = {
            "auprc_difference": round(float(np.mean(d_pr)), 5),
            "ci95_two_sided": [round(float(np.quantile(d_pr, 0.025)), 5),
                               round(float(np.quantile(d_pr, 0.975)), 5)],
            "one_sided_95_lower": round(lo, 5),
            "auc_difference": round(float(np.mean(d_auc)), 5),
            "reps": REPS, "seed": SEED,
            "verdict": "supported" if lo > 0 else "not better than B2",
        }
        print(json.dumps(result["primary"], indent=2))
    else:
        print("no B2 scores given: primary comparison not computed (gate G1 not met)")

    if logged:
        Path(args.out).write_text(json.dumps(result, indent=2))
        pd.DataFrame({**{k: v for k, v in scores.items()},
                      "label": y, "ia": df["ia"], "ib": df["ib"]}).to_parquet(
            Path(args.out).with_suffix(".scores.parquet"), index=False)
        print(f"written {args.out}")
    else:
        print("rehearsal: not written")


if __name__ == "__main__":
    main()
