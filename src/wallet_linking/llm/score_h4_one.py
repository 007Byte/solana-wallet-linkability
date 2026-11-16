"""Score ONE comparator over the pairs and save its scores (protocol decisions 6, 8, 9).

Split out of score_h4.py because the courses-gpu partition stopped a 7-hour job at
4 hours with no recorded reason (job 11774821). Each pass here takes about 2.3
hours on a V100, so it fits under that ceiling and a lost job costs one pass
rather than three.

    python score_h4_one.py --pairs h4_val_transfer.parquet --only ft \
        --adapter $HOME/h4_adapter_rehearsal --out $HOME/h4_scores_ft.parquet

--only ft  the fine-tuned adapter (needs --adapter)
--only zs  the base model, zero-shot
--only sp  the base model with the structured prompt

Writes a parquet with one score column plus signal, ia, ib and label, in the row
order of --pairs, so combine_h4.py can check alignment rather than assume it.
Scoring alone is not a logged run: the go string is checked in combine_h4.py,
which produces the result file.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from serialise import ANSWER_NO, ANSWER_YES, check_no_address, serialise

BASE = "Qwen/Qwen2.5-7B"
REVISION = "d149729398750b98c0af14eb82c78cfe92750796"

STRUCTURED_PREFIX = (
    "You are comparing two cryptocurrency wallets. Each number below measures how similar "
    "the two wallets are on one dimension of trading behaviour: activity, trade size, holding "
    "style, shared tokens, entry timing, lead and lag, block slots, early entry and hour of day. "
    "Large similarity on many dimensions suggests one operator running both wallets.\n"
)


@torch.no_grad()
def score(model, tok, prompts, batch: int) -> np.ndarray:
    yes = tok(ANSWER_YES, add_special_tokens=False).input_ids[-1]
    no = tok(ANSWER_NO, add_special_tokens=False).input_ids[-1]
    out: list[float] = []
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
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--only", required=True, choices=["ft", "zs", "sp"])
    ap.add_argument("--adapter")
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()

    if args.only == "ft" and not args.adapter:
        raise SystemExit("--only ft needs --adapter")
    if Path(args.out).exists():
        raise SystemExit(f"{args.out} already exists; delete it to rescore")

    df = pd.read_parquet(args.pairs)
    assert set(df["signal"].unique()) == {"transfer"}, "expected the transfer cell only"
    print(f"{len(df):,} pairs, {int(df['label'].sum()):,} positives", flush=True)

    tok = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    prompts = [serialise(r) for _, r in df.iterrows()]
    if args.only == "sp":
        prompts = [STRUCTURED_PREFIX + p for p in prompts]
    check_no_address(prompts)                                        # G3
    lens = [len(tok(p, add_special_tokens=False).input_ids) for p in prompts[:2000]]
    assert max(lens) <= 512, f"prompt of {max(lens)} tokens exceeds the limit"
    print(f"G3 passed; prompt tokens max {max(lens)} on a 2,000-row sample", flush=True)

    model = AutoModelForCausalLM.from_pretrained(
        BASE, revision=REVISION, dtype=torch.float16, attn_implementation="sdpa").cuda()
    model.config.pad_token_id = tok.pad_token_id
    if args.only == "ft":
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    t0 = time.perf_counter()
    s = score(model, tok, prompts, args.batch)
    secs = time.perf_counter() - t0

    # G4: the first batch rescored must match
    again = score(model, tok, prompts[:args.batch], args.batch)
    g4 = bool(np.allclose(s[:args.batch], again, atol=1e-5))
    print(f"G4 determinism: {g4}", flush=True)

    pd.DataFrame({"signal": df["signal"], "ia": df["ia"], "ib": df["ib"],
                  "label": df["label"], args.only: s}).to_parquet(args.out, index=False)

    meta = {
        "comparator": args.only, "pairs": len(df), "base_model": BASE, "revision": REVISION,
        "adapter": args.adapter if args.only == "ft" else None, "gpu": torch.cuda.get_device_name(0),
        "gpu_seconds": round(secs, 1), "gpu_seconds_per_pair": round(secs / len(df), 5),
        "g3_no_address": True, "g4_deterministic": g4,
        "score_min": round(float(s.min()), 4), "score_max": round(float(s.max()), 4),
    }
    Path(str(args.out) + ".meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
