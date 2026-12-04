# docker/: SelfLearning's images

Every version these images use is pinned in [`infra/versions.lock`](../infra/versions.lock).
Base images are built by digest (`FROM repo:tag@sha256:...`), Python packages are
installed by hash, and llama.cpp is built from a commit the build checks.

| Image (from `[local_images]`) | Dockerfile, target | What it is for |
|---|---|---|
| `selflearning/llama-cpp:b12973-cuda` | `llama-cpp/Dockerfile`, `cuda` | llm-main and llm-eval on the GPU |
| `selflearning/llama-cpp:b12973-cpu` | `llama-cpp/Dockerfile`, `cpu` | llm-night, embed, the judge; GGUF conversion and downloads for `infra/fetch-models.sh` |
| `selflearning/trainer:2026.11.13` | `trainer/Dockerfile`, `trainer` | nightly LoRA training with Unsloth |
| `selflearning/trainer:2026.11.13-peft` | `trainer/Dockerfile`, `trainer-peft` | the same pins without Unsloth: the plain PEFT/TRL fallback |
| `selflearning/distill:trl-1.19.0` | `distill/Dockerfile` | plain TRL 1.19.0 (DistillationTrainer, SDFT, GOLD) |

All of them run as uid 10001, and the training images are offline (`HF_HUB_OFFLINE=1`,
`TRANSFORMERS_OFFLINE=1`, telemetry off) with every cache under `/tmp/cache`.

## Building, on the brain VM

```bash
cd /opt/selflearning                      # root owns this checkout and /srv/selflearning: use sudo
sudo infra/pin-digests.sh                 # once: resolve the base-image tags to digests, writes the lock
sudo docker/build.sh llama-cpp-cpu        # minutes; fetch-models.sh needs it
sudo infra/fetch-models.sh --record       # once: download, convert, hash (see infra/versions.lock)
sudo docker/build.sh llama-cpp-cuda trainer trainer-peft distill
sudo git diff infra/versions.lock         # review, then commit the pins from your laptop
```

The step-by-step order for the whole of M0, with what PASS looks like, is in
[docs/M0-RUNBOOK.md](../docs/M0-RUNBOOK.md).

- `docker/build.sh` needs Docker Engine 23 or newer (BuildKit). It refuses a base image
  whose digest is still empty unless you pass `--allow-unpinned`, and it refuses to build
  if the requirement files no longer match the lock.
- The CUDA build compiles for `75;86;89;120` (Turing, Ampere, Ada, Blackwell consumer
  cards; the Dockerfile explains each). It takes 30-60 minutes on 12-16 vCPUs. To build
  only for your card, run `docker/build.sh --cuda-archs auto llama-cpp-cuda` after
  `inventory.sh --vm` has written `config/tier.yaml` (that image then fails on a different
  card after a GPU upgrade, so rebuild it then). Pascal (`61`) and Volta (`70`) are not in
  the list, and the trainer images do not support them either (below).
- **Disk space.** The images and BuildKit's cache live on the brain's own Docker disk
  (`sl-docker`: 200 GB, 120 GB on the 1 TB profile; infra/proxmox/README.md, step 8).
  `sudo docker system df` shows the use; `sudo docker builder prune` frees the build cache
  (the next `llama-cpp-cuda` build then takes its full 30-60 minutes again).
- `docker/lock-requirements.sh` regenerates the four hash-locked requirement files from the
  lock (uv, PyPI, resolved as of `[python.images].resolved_at`). Run it after changing a
  Python pin; `--check` fails if a file is out of date. It is a maintainer tool and is not
  needed on the brain VM.

## Choices worth knowing

**The trainer is not built FROM `unsloth/unsloth`.** The plan names a digest-pinned
`unsloth/unsloth` image, and the shared pins name torch 2.14.1. Both cannot hold at once.
Checked on 2026-12-04 from the image's own config and the Dockerfile at its source
revision:

- every `unsloth/unsloth` tag (including `core-v0.1.926-beta`, built 2026-11-30 from
  commit `ab27b9b`, version 2026.11.13) installs and asserts `torch==2.11.0+cu128`, with
  vLLM, torchaudio and torchcodec built against it, so installing torch 2.14.1 on top
  breaks them;
- its unsloth and unsloth-zoo come from git `main` rather than the 2026.11.13 release on
  PyPI;
- its `PATH` starts with `/opt/unsloth-nb/bin`, where `pip`, `pip3`, `uv`, `apt`,
  `apt-get`, `dpkg` and `sudo` are shims for notebooks, which a derived build would run
  through.

So, as the plan allows, `trainer/Dockerfile` starts from `nvidia/cuda:12.8.1-runtime-ubuntu24.04`
with Ubuntu's Python 3.12 and installs exactly the pins: torch from the PyTorch CUDA 13.0
index (next paragraph), xformers 0.0.35 (the CUDA 12 build Unsloth's own image uses; Unsloth
falls back to SDPA if it cannot load), everything else by hash. `[images.unsloth]` in the lock pins that
Unsloth image anyway, so you can run Unsloth's own tested stack once as a diagnostic if
the trainer fails on your card.

**torch 2.14.1 runs on CUDA 13.0, so the GPU must be Turing or newer.** The plan names CUDA
12.8.1, but torch 2.14.1 has no CUDA 12.8 build. PyTorch's release matrix at tag v2.14.1
(`.github/scripts/generate_binary_build_matrix.py`, `.ci/manywheel/build_env_setup.py`,
checked) builds CUDA 12.6 (compute capability 5.0-9.0: Maxwell to Hopper, no Blackwell) and
CUDA 13.0 and 13.2 (7.5-12.0: Turing to Blackwell); PyPI's own torch 2.14.1 is the CUDA 13.0
build (kernels for sm_75 sm_80 sm_86 sm_90 sm_100 sm_120, checked). So the images take torch
from `https://download.pytorch.org/whl/cu130`, which needs driver R580+ (the plan requires it
anyway). The base image stays `nvidia/cuda:12.8.1`; torch brings its own CUDA 13 libraries,
and the build's own check derives the expected CUDA version from the index name.

- **Supported cards:** Turing (RTX 20, GTX 16, T4: compute capability 7.5, no bf16, so fp16
  LoRA) and newer. `inventory.sh --vm` stops on anything older. On the box,
  `sudo docker run --rm --gpus all --entrypoint python selflearning/trainer:2026.11.13-peft -c "import torch; print(torch.cuda.get_arch_list())"`
  lists the architectures the image has kernels for.
- **Pascal or Volta:** torch 2.14.1 from the CUDA 12.6 index still has their kernels, but using
  it is a toolchain decision, recorded in `docs/decisions/` first:
  `sudo docker/build.sh --torch-cuda-index https://download.pytorch.org/whl/cu126 trainer-peft`
  (the plain PEFT/TRL image only: Unsloth's Triton kernels need compute capability 7.0, and
  PyTorch refuses Triton below that), plus the card's architecture (`61` or `70`) in
  `[llama_cpp].cuda_architectures`. That CUDA 12.6 build has no Blackwell kernels.
- **xformers:** unsloth 2026.11.13 requires xformers on Linux, so 0.0.35 is installed for
  `pip check`. It is a CUDA 12 build: next to torch's CUDA 13 its extension may not load, and
  Unsloth then prints a notice and uses PyTorch's SDPA (`unsloth/models/_utils.py` catches the
  error).

**The converters use llama.cpp's own Python pins** (transformers 4.57.6, CPU torch 2.11.0,
numpy 2.2.6), the versions llama.cpp tests `convert_hf_to_gguf.py` and
`convert_lora_to_gguf.py` with, not the trainer's. The cloud check converted a PEFT 0.22
adapter made with transformers 5.17 without trouble. If the real Qwen3.5 tokenizer ever
fails to load under 4.57.6, set `[python.convert].transformers` to `5.17.0`, run
`docker/lock-requirements.sh` and rebuild.

**No web UI, no HTTPS in llama-server.** The build turns off the embedded chat UI (and its
download from Hugging Face during the build) and OpenSSL, so a server cannot fetch a model
by itself; models come only from the hash-checked read-only mounts.

**`llama-export-lora` is not in the images.** At the pinned commit it is built only when
the CPU backends are linked in directly (`GGML_BACKEND_DL=OFF`), which rules out the
run-time selection of the best CPU variant the images use. The plan needs it only for
consolidation and growth spurts; a small static side build can add it then.

## What was and was not checked in the cloud

Checked: hadolint on all three Dockerfiles; the hash-locked requirement files install with
`pip install --no-deps --require-hashes` on Python 3.12 and pass `pip check` (with PyPI's
torch, since the PyTorch index is blocked there); Unsloth 2026.11.13 imports with that
stack; the CPU build stage run outside Docker with the same clone, commit check, CMake
flags, targets, copy and RUNPATH and library checks; `infra/fetch-models.sh` end to end
against a fake hub, including a real f16 conversion, Q8_0 and Q4_K_M quantization, a
rebuild that reproduced the recorded hashes, and a converted LoRA served by llama-server
with per-request scales.

Not checked (no Docker daemon, no GPU): `docker build` itself, the CUDA build, the cu130
torch wheels from download.pytorch.org (blocked here; the checks used PyPI's torch 2.14.1,
which is the CUDA 13.0 variant), xformers and Unsloth on a GPU, and the real Hugging Face and
Kiwix downloads.
