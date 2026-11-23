"""H4: LoRA fine-tune on the development pairs of the C:transfer cell.

Protocol: docs/H4_LLM_PROTOCOL.md decisions 1, 2, 5, 10 and section 3.
LoRA in fp16 rather than QLoRA (X-40: the course V100s are compute capability
7.0; 4-bit needs 7.5, and the model fits in fp16 at 15.3 GB of 32 GB).

Training set: the development pairs of the same cell as B2's C:transfer
(transfer-linked positives and hard co-trader negatives at 10:1, same labels).
Early stopping on a WALLET-DISJOINT held-out development fold, so no wallet in
the stopping fold appears in a training pair. Validation and locked-test pairs
are never read here; gate G2 is checked against the validation file.

Loss is computed on the answer token only, so the model learns to rank Yes
against No rather than to reproduce the prompt.

Run on Explorer inside a GPU job:
    python train_h4.py --train h4_dev_transfer.parquet --val-keys h4_val_keys.parquet --out $HOME/h4_adapter
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

from serialise import ANSWER_NO, ANSWER_YES, check_no_address, serialise

# ---------------------------------------------------------------------------
# Declared training configuration (decision 5: written here BEFORE the first
# run; changing any value after the tag is a protocol amendment)
# ---------------------------------------------------------------------------
CONFIG = {
    "base_model": "Qwen/Qwen2.5-7B",
    "revision": "d149729398750b98c0af14eb82c78cfe92750796",
    "lora_r": 16,
    "lora_alpha": 32,
    "lora_dropout": 0.05,
    "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj"],   # attention only (memory, X-40)
    "learning_rate": 1e-4,
    "max_epochs": 2,
    "batch_size": 2,
    "grad_accum": 16,
    "warmup_ratio": 0.03,
    "max_grad_norm": 1.0,
    "early_stopping_patience": 2,      # evaluations without improvement
    "eval_every_steps": 200,
    "stop_fold": 0,                    # which wallet fold is held out for stopping
    "seed": 20261103,
    "dtype": "float16",
    "attn_implementation": "sdpa",
}


class PairDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tok, max_len: int = 512):
        self.rows = df.reset_index(drop=True)
        self.tok = tok
        self.max_len = max_len
        self.yes = tok(ANSWER_YES, add_special_tokens=False).input_ids[-1]
        self.no = tok(ANSWER_NO, add_special_tokens=False).input_ids[-1]

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int):
        r = self.rows.iloc[i]
        ids = self.tok(serialise(r), add_special_tokens=False).input_ids
        if len(ids) >= self.max_len:
            raise AssertionError(f"prompt of row {i} is {len(ids)} tokens, over the {self.max_len} limit")
        answer = self.yes if int(r["label"]) == 1 else self.no
        return {"input_ids": ids + [answer], "answer_pos": len(ids)}


def collate(batch, pad_id: int):
    """Left-pad so the answer token of every example is the last position."""
    n = max(len(b["input_ids"]) for b in batch)
    ids = torch.full((len(batch), n), pad_id, dtype=torch.long)
    mask = torch.zeros((len(batch), n), dtype=torch.long)
    labels = torch.full((len(batch), n), -100, dtype=torch.long)
    for j, b in enumerate(batch):
        L = len(b["input_ids"])
        ids[j, n - L:] = torch.tensor(b["input_ids"])
        mask[j, n - L:] = 1
        labels[j, -1] = b["input_ids"][-1]      # loss on the answer token only
    return {"input_ids": ids, "attention_mask": mask, "labels": labels}


def wallet_disjoint_split(df: pd.DataFrame, stop_fold: int, n_folds: int, seed: int):
    """Hold out one wallet fold for early stopping. Positive-linked wallets share a
    fold (same idea as heldout.wallet_folds); a pair straddling two folds is dropped
    from both sides rather than leaking."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    wid = np.unique(df[["ia", "ib"]].to_numpy().ravel())
    pos = pd.Series(np.arange(len(wid)), index=wid)
    ia, ib = pos.loc[df["ia"]].to_numpy(), pos.loc[df["ib"]].to_numpy()

    rng = np.random.default_rng(seed)
    fold = rng.integers(0, n_folds, len(wid))
    p = df["label"].to_numpy() == 1
    if p.any():
        g = coo_matrix((np.ones(p.sum()), (ia[p], ib[p])), shape=(len(wid), len(wid)))
        _, lab = connected_components(g, directed=False)
        comp_fold = rng.integers(0, n_folds, lab.max() + 1)
        in_pos = np.zeros(len(wid), bool)
        in_pos[np.unique(np.r_[ia[p], ib[p]])] = True
        fold[in_pos] = comp_fold[lab[in_pos]]

    fa, fb = fold[ia], fold[ib]
    same = fa == fb
    train = df[same & (fa != stop_fold)]
    stop = df[same & (fa == stop_fold)]
    return train.reset_index(drop=True), stop.reset_index(drop=True), float(same.mean())


@torch.no_grad()
def stop_loss(model, loader, device) -> float:
    model.eval()
    tot, n = 0.0, 0
    for b in loader:
        b = {k: v.to(device) for k, v in b.items()}
        out = model(**b)
        tot += float(out.loss) * b["input_ids"].size(0)
        n += b["input_ids"].size(0)
    model.train()
    return tot / max(n, 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True, help="development pairs of the C:transfer cell")
    ap.add_argument("--val-keys", required=True, help="validation pair keys, for gate G2 only")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-folds", type=int, default=3)
    args = ap.parse_args()

    from peft import LoraConfig, get_peft_model

    torch.manual_seed(CONFIG["seed"])
    np.random.seed(CONFIG["seed"])

    df = pd.read_parquet(args.train)
    assert set(df["signal"].unique()) == {"transfer"}, "expected the transfer cell only"

    # G2: no evaluation pair may appear in training
    from serialise import check_no_overlap
    check_no_overlap(df, pd.read_parquet(args.val_keys))
    print("G2 passed: no validation pair in the training set")

    train_df, stop_df, coverage = wallet_disjoint_split(df, CONFIG["stop_fold"], args.n_folds, CONFIG["seed"])
    print(f"train {len(train_df):,} pairs, stopping fold {len(stop_df):,} pairs, "
          f"fold coverage {coverage:.1%}, positives {train_df['label'].mean():.3f}")

    tok = AutoTokenizer.from_pretrained(CONFIG["base_model"], revision=CONFIG["revision"])
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    # G3 on a sample of what the model will actually see
    check_no_address([serialise(r) for _, r in train_df.head(500).iterrows()])
    print("G3 passed: no address-like string in a 500-row sample")

    model = AutoModelForCausalLM.from_pretrained(
        CONFIG["base_model"], revision=CONFIG["revision"],
        dtype=torch.float16, attn_implementation=CONFIG["attn_implementation"],
    ).cuda()
    model.config.pad_token_id = tok.pad_token_id
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()

    model = get_peft_model(model, LoraConfig(
        r=CONFIG["lora_r"], lora_alpha=CONFIG["lora_alpha"], lora_dropout=CONFIG["lora_dropout"],
        target_modules=CONFIG["target_modules"], bias="none", task_type="CAUSAL_LM",
    ))
    model.print_trainable_parameters()

    def loader(d, shuffle):
        return DataLoader(PairDataset(d, tok), batch_size=CONFIG["batch_size"], shuffle=shuffle,
                          collate_fn=lambda b: collate(b, tok.pad_token_id))

    tl, sl = loader(train_df, True), loader(stop_df, False)
    steps = (len(tl) // CONFIG["grad_accum"]) * CONFIG["max_epochs"]
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=CONFIG["learning_rate"])
    sched = get_linear_schedule_with_warmup(opt, int(steps * CONFIG["warmup_ratio"]), steps)
    scaler = torch.amp.GradScaler("cuda")

    best, bad, step, t0, history = float("inf"), 0, 0, time.perf_counter(), []
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stop_now = False

    for epoch in range(CONFIG["max_epochs"]):
        for i, b in enumerate(tl):
            b = {k: v.cuda() for k, v in b.items()}
            with torch.autocast("cuda", dtype=torch.float16):
                loss = model(**b).loss / CONFIG["grad_accum"]
            scaler.scale(loss).backward()
            if (i + 1) % CONFIG["grad_accum"] == 0:
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(
                    [p for p in model.parameters() if p.requires_grad], CONFIG["max_grad_norm"])
                scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True); sched.step()
                step += 1
                if step % CONFIG["eval_every_steps"] == 0:
                    sloss = stop_loss(model, sl, "cuda")
                    history.append({"step": step, "stop_loss": round(sloss, 5)})
                    print(f"step {step}: stopping-fold loss {sloss:.5f}")
                    if sloss < best - 1e-4:
                        best, bad = sloss, 0
                        model.save_pretrained(out)
                    else:
                        bad += 1
                        if bad >= CONFIG["early_stopping_patience"]:
                            print(f"early stop at step {step}")
                            stop_now = True
                            break
        if stop_now:
            break

    if not history:                      # fewer steps than one evaluation interval
        model.save_pretrained(out)
        best = stop_loss(model, sl, "cuda")

    sha = hashlib.sha256()
    for f in sorted(out.rglob("*")):
        if f.is_file():
            sha.update(f.read_bytes())

    meta = {
        "config": CONFIG,
        "n_train_pairs": len(train_df),
        "n_stop_pairs": len(stop_df),
        "fold_coverage": round(coverage, 4),
        "steps_taken": step,
        "best_stop_loss": round(float(best), 5),
        "history": history,
        "minutes": round((time.perf_counter() - t0) / 60, 1),
        "adapter_sha256": sha.hexdigest(),       # decision 10: recorded, not committed
        "gpu": torch.cuda.get_device_name(0),
    }
    (out / "train_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({k: v for k, v in meta.items() if k != "history"}, indent=2))


if __name__ == "__main__":
    main()
