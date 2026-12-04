# infra/rental/: the test rental kit

One command that measures the real Qwen3.5 models on a rented GPU, so the hardware choice
in [docs/PLAN.md, section 1](../../docs/PLAN.md) rests on numbers. The step-by-step guide
for renting, running and sending the results back is
[docs/TEST-RENTAL.md](../../docs/TEST-RENTAL.md).

| File | What it is |
|---|---|
| `run-test.sh` | The command. Phases with a state file (a re-run carries on where it stopped), `--dry-run`, `--only`, `--skip-*`, `--redo`; `--help` lists them |
| `requirements-fastpath.txt` | fla-core (Qwen3.5's fast Gated-DeltaNet kernels) and ninja, by hash |
| `requirements-causal-conv1d.txt` | causal-conv1d's source, by hash; built on the rental against the installed torch |
| `requirements-cmake.txt` | cmake 3.31.10 from PyPI, by hash; used only where the machine's cmake is missing or older than 3.18 (llama.cpp's CUDA build) |
| `.shellcheckrc` | run-test.sh calls its phases by name, which shellcheck cannot follow (SC2317) |

The Python side is `src/selflearning/cli/rental.py` (`python -m selflearning.cli.rental`:
the torch build for a driver, the model download and pinning, the results packer and
`summary.md`); the measurements themselves are `brainctl smoke-test` and `brainctl bench`
with the local runner (`src/selflearning/cli/`, `trainer/`).

What runs where on the rental: uv 0.11.32 (by hash) and a uv-managed Python 3.12; three
virtual environments under the work directory (brainctl's from `uv.lock`, the converters'
from `docker/llama-cpp/requirements-convert.txt`, the trainer's from
`docker/trainer/requirements-unsloth.txt` with torch 2.14.1 from PyTorch's cu130 or cu126
index); llama.cpp at the pinned tag and commit, built with CUDA for the rented GPU only.
No Docker. Everything stays under the work directory (`/workspace/selflearning-test`).

A work directory belongs to one machine: `state/state.env` records GPU 0's name, memory,
compute capability, driver and a hash of its UUID, and a run on another machine stops
(`--new-machine` moves the old run to `previous/`, keeping the downloads). Each finished
phase records what it ran with (its options and the environments it ran in), and runs again
when that changes. preflight, tools and cuda are checked on every run, since a restarted
container may have lost what apt installed.

Checked in the cloud container (no GPU, and download.pytorch.org, developer.download.nvidia.com
and the providers' docs were not reachable): `bash -n`, shellcheck, the dry run for several
GPU and driver combinations, the phase and state machinery (options that change, a work
directory from another machine, `--new-machine`), the container-limit reading against fake
cgroup v1 and v2 trees (and this container's real v1 memory limit), the tmux prompt in a
pseudo-terminal, `--background` (a separate session), a real run without a GPU (it stops at
preflight with exit status 4), the Python helper's unit tests (`tests/unit/test_rental.py`,
`tests/unit/test_run_test_script.py`, `tests/unit/test_bench_extended.py`), and on CPU for
real (`tests/integration/test_bench_rental_cpu.py`): every new bench option on the tiny model,
the batched no-checkpointing setup, a failure at a long length (recorded, the shorter
lengths kept) and at a contract length (the phase fails), and the linear-attention report of
a tiny Qwen3.5 training run (the torch fallback, with transformers' own warning as
evidence). Not checked: a real run on a GPU, PyTorch's CUDA wheels, the CUDA toolkit
packages, building causal-conv1d, the real downloads, Unsloth (including
`use_gradient_checkpointing=False`) and fla-core on a GPU, and the providers' templates.
