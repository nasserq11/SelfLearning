"""SelfLearning trainer: LoRA training, conversion, the smoke test and the capacity bench.

Runs inside the trainer image (Unsloth or plain PEFT/TRL on CUDA) and, in the cloud, on
CPU with the `trainer` dependency group (`uv sync --group trainer`). Run it as
`python -m trainer <command>` from the repo root, or with the repo root on PYTHONPATH.

Module-level imports are stdlib only. torch, transformers, peft and trl are imported
inside the functions that need them, so the steps that only talk to llama-server (for
example `python -m trainer smoke --phase check`) run on a host without torch.
"""

# The smoke-test sentinel (shared contract): after 20 LoRA steps the completion must
# appear at adapter scale 1.0 and must not appear at scale 0.0.
SENTINEL_PROMPT = "ping"
SENTINEL_COMPLETION = "pong-7f3a"
SMOKE_STEPS = 20

REPORT_SCHEMA = 1
