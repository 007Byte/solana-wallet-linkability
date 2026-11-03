"""H4 throughput check (protocol section 6 step 2; feeds decision 8).

Zero-shot scoring of 200 DEVELOPMENT transfer pairs on one GPU, to measure
seconds and tokens per pair and decide whether the full validation transfer
cell (110,000 pairs) is affordable.

Never touches validation or the locked test. Nothing here is logged: this is a
rehearsal, and the protocol says rehearsals are never logged (decision 9).

Run on Explorer, inside a GPU job, with the walletlm environment active:
    python h4_throughput.py --data /path/to/h4_dev_transfer.parquet
"""

import argparse
import hashlib
import json
import re
import time

import pandas as pd
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "Qwen/Qwen2.5-7B"
REVISION = "d149729398750b98c0af14eb82c78cfe92750796"
FEATURES = [f"P{i:02d}" for i in range(1, 31)]
TARGET_PAIRS = 110_000  # validation transfer cell
SEED = 20261103

# G3 of the protocol: nothing that looks like a Solana address may appear in a
# serialised input. Base58 excludes 0, O, I and l.
ADDRESS_RE = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")


def serialise(row: pd.Series) -> str:
    """One fixed template per pair, fixed precision, missing values as n/a."""
    lines = []
    for f in FEATURES:
        v = row[f]
        lines.append(f"{f}={'n/a' if pd.isna(v) else format(float(v), '.4f')}")
    return (
        "Two cryptocurrency wallets are described by 30 numeric behaviour features.\n"
        + "\n".join(lines)
        + "\nAre these two wallets controlled by the same operator? Answer Yes or No.\nAnswer:"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--batch", type=int, default=8)
    args = ap.parse_args()

    df = pd.read_parquet(args.data)
    assert set(df["signal"].unique()) == {"transfer"}, "expected the transfer cell only"
    sample = df.sample(n=args.n, random_state=SEED).reset_index(drop=True)

    prompts = [serialise(r) for _, r in sample.iterrows()]

    # G3: no address-like string in any prompt
    hits = [p for p in prompts if ADDRESS_RE.search(p)]
    assert not hits, f"address-like string in {len(hits)} prompt(s)"

    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    lens = [len(tok(p).input_ids) for p in prompts]
    print(f"prompt tokens: min {min(lens)}, median {sorted(lens)[len(lens)//2]}, max {max(lens)}")
    assert max(lens) <= 512, "prompt exceeds the 512-token limit of the protocol"

    t0 = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, revision=REVISION, dtype=torch.float16, attn_implementation="sdpa"
    ).cuda()
    model.eval()
    load_s = time.perf_counter() - t0
    print(f"model load: {load_s:.1f} s, {torch.cuda.memory_allocated()/1e9:.2f} GB")

    yes_id = tok(" Yes").input_ids[-1]
    no_id = tok(" No").input_ids[-1]

    scores, t_start = [], time.perf_counter()
    with torch.no_grad():
        for i in range(0, len(prompts), args.batch):
            chunk = prompts[i : i + args.batch]
            enc = tok(chunk, return_tensors="pt", padding=True).to("cuda")
            logits = model(**enc).logits[:, -1, :].float()
            lp = torch.log_softmax(logits, dim=-1)
            # score = log P(Yes) - log P(No); rank-only, no threshold needed
            scores.extend((lp[:, yes_id] - lp[:, no_id]).cpu().tolist())
    elapsed = time.perf_counter() - t_start

    # determinism (G4): rescore the first batch and compare
    with torch.no_grad():
        enc = tok(prompts[: args.batch], return_tensors="pt", padding=True).to("cuda")
        lp = torch.log_softmax(model(**enc).logits[:, -1, :].float(), dim=-1)
        again = (lp[:, yes_id] - lp[:, no_id]).cpu().tolist()
    deterministic = all(abs(a - b) < 1e-6 for a, b in zip(scores[: args.batch], again))

    per_pair = elapsed / len(prompts)
    total_tokens = sum(lens)
    out = {
        "model": MODEL,
        "revision": REVISION,
        "gpu": torch.cuda.get_device_name(0),
        "n_pairs": len(prompts),
        "batch": args.batch,
        "seconds_total": round(elapsed, 2),
        "seconds_per_pair": round(per_pair, 4),
        "tokens_per_pair": round(total_tokens / len(prompts), 1),
        "pairs_per_hour": round(3600 / per_pair),
        "projected_hours_for_110k": round(TARGET_PAIRS * per_pair / 3600, 2),
        "deterministic_rescore": deterministic,
        "score_min": round(min(scores), 3),
        "score_max": round(max(scores), 3),
        "prompt_sha256": hashlib.sha256(prompts[0].encode()).hexdigest()[:16],
    }
    print(json.dumps(out, indent=2))
    print("\n--- template of the first prompt (archive this, W2-32) ---")
    print(prompts[0])


if __name__ == "__main__":
    main()
