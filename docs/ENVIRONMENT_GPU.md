# GPU environment (Explorer) for the H4 stretch work

Written 25 Oct 2026 after the first working session; updated 1 Dec 2026 after the
H4 rehearsal (13 Nov) and the single logged run (24 Nov, E-047). Nothing here
affects any confirmatory result; it exists so the environment can be rebuilt
without repeating the failures in section 4.

## 1. Access and hardware

Northeastern Explorer HPC, classroom allocation for CS6983.202710 (Ninad,
`rao.nin`). Login node `explorer-01` or `explorer-02`; work runs on the
`courses-gpu` partition.

Partition inventory on 25 Oct (`sinfo -p courses-gpu`): eight P100 nodes (3 or 4
GPUs each), two V100-SXM2 nodes (4 GPUs each) and four CPU-only nodes.

Session used for the original write-up: job `11363339`, node `d1004`, one
`Tesla V100-SXM2-32GB`, driver `545.23.08`, CUDA `12.3`.

```
torch.cuda.get_device_capability(0)  ->  (7, 0)
```

**Compute capability 7.0 (Volta) is the governing fact.** It rules out 4-bit
quantisation (bitsandbytes has required 7.5 or higher) and bfloat16 (Ampere or
later). See deviation X-40: LoRA in fp16 replaces the QLoRA named in the
proposal.

**Queue limits, measured** (added 1 Dec). The partition allows **two concurrent
GPU jobs per user**; a third waits with reason `QOSMaxJobsPerUserLimit`.
`DefaultTime` is 4 hours and the partition cap is 24, so a job needing longer
must say so explicitly. One 12-hour job was nevertheless stopped at 4:01:44 with
no recorded reason (job 11774821), which is why the scoring work was split into
passes of about 2.3 hours each rather than run as one long job.

The P100 nodes are 12 or 16 GB and **cannot hold a 7B model in fp16**. Request
`--gres=gpu:v100-sxm2:1` explicitly for anything 7B-class.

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

**peft 0.13.2 and trl 0.12.1 are now exercised** (updated 1 Dec). They were
installed during an earlier pinning attempt and are roughly a year older than
transformers 4.57, which the original version of this document flagged as a risk.
Both ran the 13 Nov rehearsal and the 24 Nov logged run without trouble, so the
pins stand. If a later change breaks them, relax to `"peft<1"` and `"trl<0.14"`
rather than pinning exact versions.

**Four packages the scripts need that the original install did not include**
(added 1 Dec): `scipy`, `scikit-learn`, `pandas` and `pyarrow`. Each cost a
failed job before it was noticed. Install them with the rest (section 3).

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
pip install scipy scikit-learn pandas pyarrow

export HF_HOME=$HOME/hf_cache        # also in ~/.bashrc; add it to any sbatch script
```

Check, **inside a job, never on a login node** (section 4, failure 6):

```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), \
torch.cuda.get_device_capability(0))"
# expect: 2.5.1+cu121 True (7, 0)
```

### A batch script that works

Every line below earned its place; omitting any one of the first three cost a
job.

```bash
#!/bin/bash
#SBATCH --job-name=h4
#SBATCH --partition=courses-gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=8:00:00
#SBATCH --output=h4_%j.out

module load python/3.13.5                       # batch jobs start clean (failure 4)
source $HOME/envs/walletlm/bin/activate
export HF_HOME=$HOME/hf_cache
export PYTHONUNBUFFERED=1                       # or the log looks frozen (failure 5)
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
python train_h4.py --train ... --out ...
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
4. **`python: error while loading shared libraries: libpython3.13.so.1.0`** in a
   batch job (added 1 Dec). The venv's `python` is a thin wrapper around the
   Python module's shared library, and batch jobs start with a clean environment
   where that module is not loaded. Interactive sessions work because the module
   was loaded by hand. **Put `module load python/3.13.5` in every sbatch script.**
5. **A running job whose log looks frozen for hours** (added 1 Dec). In a batch
   job stdout is block-buffered, so nothing appears until the buffer fills or the
   process exits. A training run showed only the checkpoint loader for four hours
   while `nvidia-smi` reported 100% utilisation. Set `PYTHONUNBUFFERED=1`. To
   check a job that is already running:
   `srun --jobid=<id> --overlap nvidia-smi`.
6. **`Killed` when importing torch on a login node** (added 1 Dec). The same
   memory cap as failure 1. Install packages on the login node if you like, but
   import them only inside a job.
7. **CUDA out of memory at 31.2 GB with the documented configuration** (added
   1 Dec). The memory fixes found during the rehearsal had been applied with
   `sed` on the cluster and never committed, so copying the repository's
   `train_h4.py` over silently restored the pre-rehearsal settings. Two jobs died
   before it was noticed. Recorded as X-57. **Check `trainable params` in the
   first lines of the log**: the correct configuration reports 10,092,544, the
   wrong one 40,370,176.

## 5. Measured memory and throughput, fp16

Weights only, `torch.cuda.memory_allocated()`:

| Model | Memory |
|---|---|
| Qwen/Qwen2.5-1.5B | 3.09 GB |
| Qwen/Qwen2.5-7B | 15.28 GB |

On the 32 GB V100 the 7B leaves about 17 GB for adapters, activations, optimiser
state and batch, so a 7B base model is feasible without quantisation.

**Training, measured** (added 1 Dec). LoRA on Qwen2.5-7B with the decision 5
configuration (rank 16, attention-only targets, micro-batch 2, gradient
accumulation 16, gradient checkpointing with `use_cache=False`) peaks at **22 GB**
and runs 31,433 pairs for 1,400 optimiser steps in **5 h 39 m**. The full module
set at micro-batch 8 reaches 30.9 GB and fails.

**Inference, measured** (added 1 Dec). Scoring 110,000 pairs at about 335 tokens
each takes **0.071 to 0.083 GPU seconds per pair**, so roughly 2.3 hours per pass.
Batch size above 32 does not help; the card is compute-bound.

**The training-data cut-off question is answered** (updated 1 Dec). The original
version of this document flagged it as an open gate on H4. The checkpoint is
`Qwen/Qwen2.5-7B`, revision `d149729398750b98c0af14eb82c78cfe92750796`, released
under Apache 2.0. No cut-off is stated on the model card, but the model was
released in September 2024, so its weights cannot contain data from the MELT
window (9 Dec 2024 to 1 Mar 2025). That is release-date evidence rather than a
vendor claim, and it is recorded in decision 4 of `docs/H4_LLM_PROTOCOL.md`.

## 6. Storage

`/home/rao.nin` quota is 75 GB; usage after the first session 26 GB (18 GB of
model weights in `$HOME/hf_cache`, about 8 GB of venv including bundled CUDA
libraries). `pip cache purge` recovered 4.6 GB.

Each further 7B-class model costs about 15 GB, so at most two more fit. Decide in
the H4 protocol which models are to be compared rather than downloading
opportunistically.

Write training checkpoints to `/scratch/rao.nin`, not `/home`. **`/scratch` is
purged every 28 days**, so copy any adapter that is to survive back to `/home` or
the repository before the freeze.

The adapter from the logged run is at `$HOME/h4_adapter` (40 MB, sha256
`a661c0c82cdc15e4d61e1599736588874a8c0b468c08214c6349d6ccc2703f6d`). It is not
committed, per decision 10 of the H4 protocol, so it exists only on the cluster.

## 7. SSH access changed on 6 November 2026

Explorer now requires SSH keys; passwords no longer work on the login nodes. Open
OnDemand (`https://ood.explorer.northeastern.edu/`) is unaffected and is the
fallback if keys are not yet set up.

Research Computing generates the key pair and places it in `~/.ssh` on the
cluster; download both files through OnDemand (Files, then Home Directory, with
"Show dot files" on), then:

```bash
mv ~/Downloads/rao.nin-* ~/.ssh/
chmod 600 ~/.ssh/rao.nin-<timestamp>
chmod 644 ~/.ssh/rao.nin-<timestamp>.pub

cat >> ~/.ssh/config <<'EOF'

Host explorer
    HostName login.explorer.northeastern.edu
    User rao.nin
    IdentityFile ~/.ssh/rao.nin-<timestamp>
EOF
chmod 600 ~/.ssh/config
```

`scp` does not pick up the identity file unless the host alias is used, so use
`scp file explorer:~/` rather than the full hostname, or pass `-i` explicitly.
When copying several files with a wildcard, quote the remote path so it expands
on the cluster: `scp "explorer:~/h4_scores_*.parquet" .`
