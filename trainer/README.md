# trainer/

LoRA training tools that run inside the trainer image (and, in the cloud, on CPU with the
`trainer` dependency group). Run them as `python -m trainer <command>`; on the brain VM you
normally go through `brainctl`, which picks the right image for each step.

| Command | What it does |
|---|---|
| `smoke` | The LoRA compatibility smoke test: 20 steps on `ping -> pong-7f3a`, convert, serve, check |
| `bench` | One phase of the capacity bench (`brainctl bench` runs them all and writes `config/capacity.yaml`) |
| `tiny` | Builds a tiny random test model with a locally trained SentencePiece tokenizer: `--arch llama` (default) or `--arch qwen3.5` (cloud tests) |
| `convert-base` | HF dir to GGUF with the pinned `convert_hf_to_gguf.py` (`--spm-vocab`: tiny test models only) |
| `convert-adapter` | PEFT adapter to an f16 GGUF that the served base GGUF accepts: the nightly conversion |

## Adapter conversion: convert, then fit to the served base

`convert_lora_to_gguf.py --base <HF dir> --outtype f16` alone is not enough for Qwen3.5. At
the pinned llama.cpp (b12973; upstream master was the same on 2026-12-04) the base converter
fuses two pairs of Gated-DeltaNet input projections in every linear-attention layer:
`attn_qkv_gate = [in_proj_qkv ; in_proj_z]` and `ssm_beta_alpha = [in_proj_b ; in_proj_a]`.
The LoRA converter deliberately leaves LoRA tensors unfused, and llama.cpp's adapter loader
matches tensors by exact name, so llama-server refuses such an adapter ("LoRA tensor
'blk.0.attn_gate.weight' does not exist in base model").

So every adapter conversion (`convert.convert_adapter`, used by the smoke test, the bench and
`convert-adapter`) runs the pinned converter and then `lora_fuse.fit_to_base` against the
served base GGUF: split pairs whose base tensor is fused are fused exactly (A stacked,
B block-diagonal with each block x 2, because llama.cpp scales a LoRA by alpha / rank and the
fused rank is 2r), and every pair is checked by name and shape against the base, so an
adapter that a server would refuse fails at conversion time. On an unfused base, or a Llama,
nothing is rewritten. The genome is unchanged: LoRA on every Gated-DeltaNet projection.
`tests/integration/test_qwen35_lora.py` proves it on a tiny Qwen3.5: llama-server's
log-probabilities equal HF + PEFT's at scales 1.0, 0.5 and 0.0. Re-run it on every
llama.cpp bump.

## The smoke test

Every candidate base must pass it before use (docs/PLAN.md, section 4):

1. **train** (trainer image): load the base from its local HF dir with an explicit dtype
   (`load_in_4bit`/`load_in_16bit` set on a GPU), add the LoRA genome to every linear layer
   found by inspecting the model (Gated-DeltaNet projections included; vision towers, MTP
   heads and `lm_head` left out), seed the LoRA initialisation with `--seed`, train 20 steps
   with the loss on the completion only.
2. **convert** (llama-cpp image): the base GGUF (the served one, else an f16 conversion), then
   the adapter, converted and fitted to that base as above.
3. **check** (this machine): llama-server with `--lora <adapter> --lora-init-without-apply`
   and a random API key in a 0600 file; re-read `GET /lora-adapters`, map the id by path,
   send greedy completions with the complete lora list at scale 1.0 and 0.0.
4. **pin**: the converters' commit and `llama-server --version` of the binary or image that
   served the test must both be the pinned commit; otherwise the run fails (an unreadable
   commit is a loud warning).

It passes only if `pong-7f3a` appears at 1.0 and not at 0.0. Everything goes into
`<workdir>/report.json`: timings, versions, the target modules, the fit summary, the outputs
and the verdict.

```bash
# on the brain VM (pinned images from infra/versions.lock [local_images]); bootstrap-brain.sh
# installs /usr/local/bin/brainctl, and sudo is needed for docker and /srv/selflearning/run
sudo brainctl smoke-test --model qwen3.5-2b
sudo brainctl smoke-test --model qwen3.5-4b
# a card older than RTX 30 (no bf16): the tier file says fp16; if the Unsloth image fails,
# brainctl repeats the test in the plain PEFT/TRL image by itself

# in the cloud: the M0 proof (tiny Llama and tiny Qwen3.5 on CPU). SL_REQUIRE_TOOLCHAIN=1
# turns a missing toolchain into a failure instead of a skip, so the exit code means something.
uv sync --group trainer
SL_REQUIRE_TOOLCHAIN=1 uv run pytest -m slow -s tests/integration
```

The smoke-test learning rate is a flag (`--lr`, default 1e-3; nightly training uses 2e-4 /
1e-4 / 5e-5) and is recorded in the report. The tiny cloud models need 5e-3
(`trainer/tiny.py` explains why); the step count is always 20.

## Two llama-server facts the smoke test measured on the pinned build (b12973)

- `--lora-init-without-apply` does not zero the global adapter scale: `GET /lora-adapters`
  reports 1.0, and a request whose lora list is empty gets every adapter at full scale.
  So every request must carry the complete list (base-only = every id at 0). Starting with
  `--lora-scaled <path>:0` instead makes a missing list fall back to base-only.
- Thinking off is `--jinja --reasoning off`; `--chat-template-kwargs '{"enable_thinking":false}'`
  still sets the template flag but logs a deprecation warning on this build.

## The bench

`brainctl bench` measures, per base model, serving speed and first-token latency with the
llm-main flags; peak VRAM and optimizer-step time at sequence 1024 and 2048; adapter
conversion time (convert and fit, as a night runs it) and server restart time; then the CPU
night-responder candidates; then the GPU power limit.

- **peak_vram_mib** is the device-level peak: what the card had in use (total - free from
  `cudaMemGetInfo`, sampled after every optimizer step), so it includes the CUDA context,
  library workspaces and the caching allocator's reserve. `peak_allocated_mib` (live tensors
  only) and `peak_reserved_mib` are kept beside it, with `memory_total_mib` and
  `headroom_mib`; brainctl also records nvidia-smi's `memory.used` maximum as a cross-check. A
  length whose device peak is above 95% of the card is `ok: false`.
- **Same training as the nights**: the bench switches gradient checkpointing on exactly as
  the nightly Trainer does (PEFT: transformers' non-reentrant checkpointing; Unsloth: its own
  mode from `get_peft_model`, which the Trainer is told not to re-enable), and records the
  backend and the checkpoint functions actually bound (the nightly report records the same,
  so the two can be compared on the box). With `--backend auto` a train phase that fails in
  the Unsloth image is repeated in the PEFT/TRL image, and the file says so.
- **Temperature**: with `--apply-power-limit` (root) the limit is 85% of the default while
  training; the last model then keeps training for `--soak-minutes` (default 10) at its
  longest length that fitted, and `temp_c_at_85pct_power` is the maximum of that soak's last
  minute. Short runs alone never fill it.

`--cpu-tiny` runs the same steps on the tiny Llama in the cloud and writes a file marked
`real: false`, never `config/capacity.yaml`.
