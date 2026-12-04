# trainer/

LoRA training tools that run inside the trainer image (and, in the cloud, on CPU with the
`trainer` dependency group). Run them as `python -m trainer <command>`; on the brain VM you
normally go through `brainctl`, which picks the right image for each step.

| Command | What it does |
|---|---|
| `smoke` | The LoRA compatibility smoke test: 20 steps on `ping -> pong-7f3a`, convert, serve, check |
| `bench` | One phase of the capacity bench (`brainctl bench` runs them all and writes `config/capacity.yaml`) |
| `tiny` | Builds the tiny random Llama with a locally trained SentencePiece tokenizer (cloud tests) |
| `convert-base` | HF dir to GGUF with the pinned `convert_hf_to_gguf.py` |

## The smoke test

Every candidate base must pass it before use (docs/PLAN.md, section 4):

1. **train** (trainer image): load the base from its local HF dir with an explicit dtype
   (`load_in_4bit`/`load_in_16bit` set on a GPU), add the LoRA genome to every linear layer
   found by inspecting the model (Gated-DeltaNet projections included; vision towers, MTP
   heads and `lm_head` left out), train 20 steps with the loss on the completion only.
2. **convert** (llama-cpp image): `convert_lora_to_gguf.py --base <HF dir> --outtype f16`;
   the base too, unless its served GGUF already exists.
3. **check** (this machine): llama-server with `--lora <adapter> --lora-init-without-apply`
   and a random API key in a 0600 file; re-read `GET /lora-adapters`, map the id by path,
   send greedy completions with the complete lora list at scale 1.0 and 0.0.

It passes only if `pong-7f3a` appears at 1.0 and not at 0.0. Everything goes into
`<workdir>/report.json`: timings, versions, the target modules, the outputs and the verdict.

```bash
# on the brain VM (pinned images from infra/versions.lock [local_images]); bootstrap-brain.sh
# installs /usr/local/bin/brainctl, and sudo is needed for docker and /srv/selflearning/run
sudo brainctl smoke-test --model qwen3.5-2b
sudo brainctl smoke-test --model qwen3.5-4b
# a card older than RTX 30 (no bf16): the tier file says fp16; if the Unsloth image fails,
# brainctl repeats the test in the plain PEFT/TRL image by itself

# in the cloud (tiny model on CPU)
uv sync --group trainer
uv run pytest -m slow -s tests/integration
```

The smoke-test learning rate is a flag (`--lr`, default 1e-3; nightly training uses 2e-4 /
1e-4 / 5e-5) and is recorded in the report. The tiny cloud model needs 5e-3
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
llm-main flags, peak VRAM (`torch.cuda.max_memory_allocated`) and optimizer-step time at
sequence 1024 and 2048, adapter conversion time and server restart time; then the CPU
night-responder candidates; then the GPU power limit (with `--apply-power-limit`, as root,
the temperature at 85% of the default limit). `--cpu-tiny` runs the same steps on the tiny
model in the cloud and writes a file marked `real: false`, never `config/capacity.yaml`.
