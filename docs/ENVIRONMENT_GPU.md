# GPU environment (Explorer) for the H4 stretch work

Written 25 Oct 2026 after the first working session. Nothing here affects any
confirmatory result; it exists so the environment can be rebuilt without
repeating the three failures in section 4.

## 1. Access and hardware

Northeastern Explorer HPC, classroom allocation for CS6983.202710 (Ninad,
`rao.nin`). Login node `explorer-01`; work runs on the `courses-gpu` partition.

Partition inventory on 25 Oct (`sinfo -p courses-gpu`): eight P100 nodes (3 or 4
GPUs each), two V100-SXM2 nodes (4 GPUs each) and four CPU-only nodes.

Session used for this write-up: job `11363339`, node `d1004`, one
`Tesla V100-SXM2-32GB`, driver `545.23.08`, CUDA `12.3`.

```
torch.cuda.get_device_capability(0)  ->  (7, 0)
```

**Compute capability 7.0 (Volta) is the governing fact.** It rules out 4-bit
quantisation (bitsandbytes has required 7.5 or higher) and bfloat16 (Ampere or
later). See deviation X-40: LoRA in fp16 replaces the QLoRA named in the
proposal.

## 2. The version chain

Each link is forced by the one above it. A bare `pip install -r requirements`
reproduces none of it and installs a torch the driver cannot run.

| Link | Value | Forced by |
|---|---|---|
| Driver | CUDA 12.3 | the cluster; not changeable by us |
| torch | 2.5.1+cu121 | newer torch wheels need CUDA 12.4 or later |
| transformers | 4.57.6 | transformers 5.x requires torch >= 2.6 |
| tokenizers | 0.22.2 | pinned by transformers 4.57 |
| huggingface_hub | 0.36.2 | pinned by transformers 4.57 |
| datasets | 3.6.0 | datasets 5.x requires huggingface_hub >= 1.31 |
| Python | 3.13.5 | the only `python` module on Explorer |

Exact pins: `envs/walletlm_requirements.txt` (from `pip freeze`, 25 Oct).

Not yet exercised: `peft` 0.13.2 and `trl` 0.12.1 were installed during an
earlier pinning attempt and are roughly a year older than transformers 4.57. If
the first LoRA run fails inside peft or trl, relax them to `"peft<1"` and
`"trl<0.14"` rather than pinning exact versions.

## 3. Rebuild

```bash
srun --partition=courses-gpu --gres=gpu:v100-sxm2:1 --cpus-per-task=4 \
     --mem=32G --time=4:00:00 --pty /bin/bash

module load python/3.13.5
python -m venv $HOME/envs/walletlm
source $HOME/envs/walletlm/bin/activate
pip install --upgrade pip

# torch FIRST, from the cu121 index; the default index gives a build the
# cluster driver rejects at .cuda()
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install "transformers<5" "datasets<4" peft trl accelerate

export HF_HOME=$HOME/hf_cache        # also in ~/.bashrc; add it to any sbatch script
```

Check:

```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), \
torch.cuda.get_device_capability(0))"
# expect: 2.5.1+cu121 True (7, 0)
```

## 4. Failures hit on the way, and the fix

1. **`conda create` was `Killed` on the login node.** Login nodes cap memory and
   conda's solver exceeds it. Build environments inside a job. We use `venv`
   rather than conda; nothing here needs conda.
2. **`RuntimeError: The NVIDIA driver on your system is too old (found version
   12030)`** at `.cuda()`. The default pip index served a torch built for a newer
   CUDA than the driver. Fixed by installing torch from the cu121 index.
3. **`AutoModelForCausalLM requires the PyTorch library but it was not found`,**
   preceded by `Disabling PyTorch because PyTorch >= 2.6 is required but found
   2.5.1+cu121`. transformers 5.x silently disables the torch backend rather than
   failing at import. Fixed with `pip install "transformers<5"`. An attempt to pin
   `transformers==4.46.3` was rejected (no Python 3.13 wheel for the `tokenizers`
   version it requires) and left 5.20.2 in place; the upper-bound form is what
   works.

## 5. Measured memory, fp16, weights only

| Model | `torch.cuda.memory_allocated()` |
|---|---|
| Qwen/Qwen2.5-1.5B | 3.09 GB |
| Qwen/Qwen2.5-7B | 15.28 GB |

On the 32 GB V100 the 7B leaves about 17 GB for adapters, activations,
optimiser state and batch. A 7B base model is therefore feasible for H4
without quantisation.

**Not yet confirmed:** whether Qwen2.5's training-data cut-off precedes
1 Dec 2024. Until it does, a gain over B2 cannot be distinguished from
memorised chain data. This is a gate on H4, not on the environment.

## 6. Storage

`/home/rao.nin` quota is 75 GB; usage after this session 26 GB (18 GB of model
weights in `$HOME/hf_cache`, about 8 GB of venv including bundled CUDA
libraries). `pip cache purge` recovered 4.6 GB.

Each further 7B-class model costs about 15 GB, so at most two more fit. Decide
in the H4 protocol which models are to be compared rather than downloading
opportunistically.

Write training checkpoints to `/scratch/rao.nin`, not `/home`. **`/scratch` is
purged every 28 days**, so copy any adapter that is to survive back to `/home`
or the repository before the M10 freeze (20 Nov).