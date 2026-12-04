# The test rental: measure the real models on rented GPUs, then choose the hardware

The plan is paused until you choose between buying a two-GPU server (option A: two 48 GB
RTX 6000 Ada cards, or two 32 GB RTX PRO 4500 Blackwell cards) and a hybrid that rents an
H200 for an hour or two each night to train (option B). This test replaces guesses with
numbers. You rent a GPU for a few hours, run one command, and send back one small file.
[docs/PLAN.md, section 1](PLAN.md#1-hardware-being-chosen-after-a-test-rental) says what
each option costs and means.

What the command measures, on Qwen3.5-2B, 4B and 9B (public models, downloaded by the
rented machine):

- **Does LoRA training work end to end?** The same smoke test the box will run: train 20
  steps, convert the adapter with the pinned llama.cpp, load it in llama-server, check
  that it answers `pong-7f3a` with the adapter on and not with it off.
- **How much memory and time does training take?** bf16 LoRA at 1,024, 2,048, 4,096 and
  8,192 tokens, with Unsloth and with plain PEFT, with Qwen3.5's fast linear-attention
  kernels and without them (a length that does not fit is recorded, not an error). On a
  GPU with 80 GB or more (the H200) also a faster setup that only a big card can afford:
  4 rows per micro-batch and no gradient checkpointing.
- **How fast does it answer?** Tokens per second and time to the first token with 4
  slots, and how many exam questions per second the nightly gate gets through with 4 and
  with 16 slots.
- **How long would a 9B learning night take, and what would option B cost?** Worked out
  from the measured rates. For option B the cost per night adds what this run measured
  for setting up a fresh machine (installing the trainer, downloading the model, loading
  it), since a GPU rented each night starts from nothing; the training alone is shown too,
  as a lower bound.

It records the machine (GPU, driver, CUDA, CPU, the RAM and CPUs the container may really
use, disk), the provider and price you type in, and how long each step took.

## 1. What to rent

| | Why |
|---|---|
| **GPU**: an RTX 6000 Ada (48 GB) for option A; an H200 (141 GB) for option B; optionally a 32 GB card for option A2 | One GPU per test. For A2, take an RTX PRO 4500 Blackwell if a provider lists one; otherwise an RTX 5090 (also 32 GB, also Blackwell) shows whether things fit, but it trains faster than a PRO 4500 would |
| **Disk: at least 150 GB**, 200 GB is safer | The three models, their converted copies, two Python environments and a llama.cpp build |
| **A CUDA "devel" template, CUDA 12.8 or newer (13 is best), and never newer than the machine's CUDA** | "devel" means the CUDA compiler (nvcc) is included, which builds llama.cpp. Without it the script installs NVIDIA's toolkit itself (a few GB, a few minutes, and about 15 GB free on the container disk while it installs). A template whose CUDA is newer than the CUDA the machine's driver supports may not start at all (`unsatisfied condition: cuda>=...`) |
| **Driver 580 or newer if you can** | That runs the same PyTorch build (CUDA 13.0) as the box's images. An older driver works for the Ada and the H200 (the script then uses PyTorch's CUDA 12.6 build), but **an RTX 5090 or other Blackwell card needs 580+**. Providers show this as "CUDA 13.0" or higher in their filters |
| **SSH access**, a normal x86-64 Linux machine (container or VM) | The script runs over SSH. ARM machines (GH200) are not supported |
| 64 GB RAM or more, 16 or more CPU threads | 32 GB of RAM is the minimum for the 9B. More CPU threads make the builds faster. A container may be limited to less than the machine shows; the script reads the container's own limits |

One GPU is measured. If the machine has more, the script measures GPU 0 and says so.

## 2. Providers and templates

Labels in providers' web pages change often; the ones below are from their documentation
and search results in December 2026, not from clicking through the sites, so treat the
exact wording as a guide.

**Before anything, add your SSH public key to the provider's account.** Both RunPod and
Vast.ai put it into the machine when it starts; without it, logging in and copying files
fail with `Permission denied (publickey)`. If you have no key yet, make one on your laptop
with `ssh-keygen -t ed25519` and use the contents of `~/.ssh/id_ed25519.pub` (the whole
line, starting with `ssh-ed25519`).

**RunPod** (Pods, not Serverless):
1. Settings, SSH Public Keys: paste your public key.
2. Deploy a Pod, pick the GPU (RTX 6000 Ada, H200 SXM or H200 NVL, RTX 5090).
3. Use the filter for the CUDA version and choose 13.0 or newer (12.8 is fine for Ada or
   H200). RunPod's API calls it the allowed CUDA versions.
4. Template: one of RunPod's PyTorch templates (their images are named like
   `runpod/pytorch:...-devel-...`, the devel ones include nvcc) or an `nvidia/cuda:*-devel-*`
   image whose CUDA is not newer than the version you filtered for. The PyTorch already in
   the template is not used; the script installs its own.
5. Edit the template: container disk 50 GB and **volume disk 200 GB** (mounted at
   `/workspace`; the script works there).
6. Start it, then on the Connect tab use **SSH over exposed TCP** (an IP address and a
   port). The basic `ssh.runpod.io` proxy logs you in but cannot copy files.

**Vast.ai**:
1. The console's Keys page (its SSH Keys section): add your public key. It goes only into
   instances created afterwards.
2. In the search, filter for the GPU, **disk space 200 GB**, and the CUDA version: choose
   13.0 or more (the filter is the highest CUDA version the machine's driver supports, so
   13.0 means driver 580+). "Verified" machines are more reliable.
3. Template: NVIDIA CUDA or a PyTorch template, with the SSH launch mode and a direct
   connection. Pick a "devel" tag of CUDA 12.8 or 13.x **that is not newer than the CUDA
   version the machine's listing shows**: a 13.2 image on a machine that shows 13.0 may
   refuse to start.
4. Rent, then copy the SSH command from the Connect button (an IP address and a port).

**Lambda** (on-demand instances): Ubuntu with the NVIDIA driver and CUDA preinstalled
(Lambda Stack), and you log in as `ubuntu` with sudo (add your SSH key when you launch the
instance). If the CUDA compiler is missing, the script installs NVIDIA's toolkit package
with sudo. There is no `/workspace` there, so the work directory is `~/selflearning-test`.
Check the instance's disk is at least 150 GB.

## 3. Rough time and cost (an estimate)

The setup (downloads, two Python environments, building llama.cpp and causal-conv1d) takes
about 30-60 minutes on any GPU. The measurements then take longer on slower cards. These are
estimates from the plan's rough numbers, not measurements; this test exists to measure them.

| GPU | Price per hour (Dec 2026, varies) | Expected time | Expected cost |
|---|---|---|---|
| RTX 6000 Ada 48 GB | about $0.65-1.10 | 2.5-4 h | about $2-4 |
| H200 141 GB | about $3.50-5.30 | 2-3 h | about $7-16 |
| RTX 5090 32 GB | about $0.70-1.00 | 2.5-3.5 h | about $2-4 |

On the H200 the extra training setup (4 rows per micro-batch, no gradient checkpointing)
adds roughly 10 minutes; `--compare-batch 0` leaves it out, but it is what makes option B's
cost a range instead of only its slow end. `--skip-torch-compare` saves time, perhaps half
an hour (it skips the runs that measure how slow training is without the fast kernels; the
Ada run measures that).

Billing, per the providers' documentation (December 2026): RunPod and Vast.ai bill a running
machine per second, Lambda in one-minute increments with no minimum. Storage can keep
billing while an instance is stopped: delete it at the end (step 9).

## 4. Get the repo onto the rented machine

First, on the rented machine, install git and tmux. Container images often have neither,
and their package lists are empty until `apt-get update`:

```bash
apt-get update && apt-get install -y git tmux            # RunPod, Vast.ai (you are root)
sudo apt-get update && sudo apt-get install -y git tmux  # Lambda (you are ubuntu)
```

The repo is private. Use one of these; never leave a GitHub token on the rental.

**A. A git bundle (recommended: no token at all).** On your laptop, in your checkout, on
the branch that has `infra/rental/` (today `claude/selflearning`):

```bash
git fetch origin && git switch claude/selflearning && git pull --ff-only
git bundle create selflearning.bundle claude/selflearning
scp -P <port> selflearning.bundle root@<address>:/workspace/
```

(On Lambda: `scp selflearning.bundle ubuntu@<address>:~/`.) Then on the rented machine:

```bash
cd /workspace                        # on Lambda: cd ~
git clone --branch claude/selflearning selflearning.bundle selflearning
```

**B. A fine-grained GitHub token, used once.** On GitHub: Settings, Developer settings,
Personal access tokens, Fine-grained tokens, Generate new token: repository access "Only
select repositories" with nasserq11/selflearning, permission **Contents: Read-only**,
expiry 1 day. Then on the rented machine:

```bash
cd /workspace                        # on Lambda: cd ~
env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 git -c credential.helper= \
    clone --branch claude/selflearning https://github.com/nasserq11/selflearning.git
```

Git asks for a user name (yours, `nasserq11`) and a password: paste the token there. It is
not shown, not saved in the shell history and not stored (`credential.helper=` switches off
any helper the machine's image may have set up). Delete the token on GitHub when you are
done.

## 5. Run it

Run it inside `tmux`, so a dropped SSH connection does not stop the test:

```bash
tmux new -s test                     # RunPod and Lambda; on Vast.ai skip this line (below)
cd /workspace/selflearning           # on Lambda: cd ~/selflearning
infra/rental/run-test.sh --provider RunPod --price 0.74
```

Put in your provider and the hourly price you pay (if you leave them out it asks). It runs
for a few hours. If the connection drops, log in again and `tmux attach -t test`.

**On Vast.ai you are in tmux already**: every SSH login starts inside a tmux session
(Vast's own, which a copy of its login script names `ssh_tmux`), and logging in again after a
dropped connection puts you back in it. Do not start another tmux there; just run the
command.

If tmux is not an option, add `--background`: the test then runs detached from your SSH
session and the script follows its log; Ctrl-C stops only the following, and
`tail -f <work directory>/logs/run-test.log` follows it again. Started outside tmux, screen
and `--background`, the script warns and asks before it starts.

If the script stops for any reason, fix what it says and **run the same command again**:
every finished step is skipped, so it carries on where it stopped (a step whose options you
changed runs again). If a build is killed for lack of memory (the log shows `Killed`), run it
again with `--jobs 4` (for causal-conv1d, which the test can do without, add
`--redo fast-path`; the script prints the exact command).

Useful options (`--help` lists them all): `--only qwen3.5-9b` (repeatable) measures only
some models; `--skip-torch-compare` saves time; `--dry-run` prints every step and command
without changing anything; `--pack-only` packs what exists so far.

**One work directory, one machine.** The work directory remembers the machine it measured.
If you reuse it on another instance (a RunPod network volume moved from the Ada to the
H200, say), the script stops and says so, because the old machine's builds and numbers are
not this one's. Then run it with `--pack-only` first if you still need the old machine's
results, and with `--new-machine` to start over on the new one: the old run moves to
`previous/` in the work directory, and only the downloaded models are kept.

## 6. What it prints when it passes

Each step starts with `==` and ends with `done in ... min`. The three smoke tests end with

```text
brainctl smoke-test qwen3.5-9b: PASSED: sentinel at scale 1.0 and not at scale 0.0
```

and each bench with `wrote /workspace/selflearning-test/capacity/qwen3.5-9b.yaml` (its "not
measured yet" note lists the other models: each model is benched on its own, and the files
are merged at the end). At the end it prints the summary: a table per model, the night
estimate and, with the price you entered, option B's cost: the training alone (a lower
bound), the start-up of a fresh machine as this run measured it, the cost per night and per
year with that start-up, and what a prepared image would save. Then

```text
[run-test 12:41:12] results: /workspace/selflearning-test/results/runpod-h200-20261205t101502z.tar.gz (1.1M)
...
[run-test 12:41:12] == DONE: every phase passed ==
```

Other endings: `== DONE with failures: smoke:qwen3.5-9b ...` means a test failed but
everything is packed: send it anyway, the failure is a result. `UNSUPPORTED: ...` (exit
status 4) means this machine cannot run the test (it says why: for example an RTX 5090
on a driver older than 580); delete it and rent another. `FAIL: <step>` or `ERROR:` during
setup means a step failed; the lines after it (from `logs/<step>.log` in the work
directory) say why. Fix it and run the same command again, or send what exists with
`--pack-only`.

## 7. Download the results and send them back

On your laptop, with the address and port from step 2 (the script prints the exact
command, with the right user and path):

```bash
scp -P <port> root@<address>:/workspace/selflearning-test/results/<name>.tar.gz .
scp ubuntu@<address>:selflearning-test/results/<name>.tar.gz .      # Lambda
```

On RunPod you can also run `runpodctl send <the .tar.gz>` on the Pod and
`runpodctl receive <code>` on your laptop.

Then either put it in the repo, which is easiest for Claude to read:

```bash
cd selflearning                     # your checkout on the laptop
mkdir -p docs/results/rental
tar -xzf ~/Downloads/<name>.tar.gz -C docs/results/rental
git add docs/results/rental/<name>
git commit -m "Test rental: <GPU> at <provider>"
git push
```

or paste the contents of `summary.md` (it is printed at the end of the run too) into the
chat. The folder holds only text: `summary.md`, `capacity.yaml` with every number, each
step's JSON report, the logs, a description of the machine (with the GPU's serial number
removed) and the model versions it downloaded. No model files, no keys.

## 8. What this test cannot check

- **Proxmox GPU passthrough.** Rented machines come with the GPU already attached, so the
  passthrough and the Blackwell reset problem (option A2) can only be checked on the box
  you buy, within its return window.
- **Noise, heat and power use in your room**, and how a workstation behaves after weeks.
  The GPU's own temperature is recorded, but a data-center machine is cooled differently.
- **Two GPUs side by side.** It measures one card; the two-GPU plan (one serves, one trains)
  follows from one card's numbers.
- **The night responder on your CPU.** The small model that answers on the CPU while the
  brain sleeps is not measured: the rental's CPU is not the one you will buy.
- **A real option-B night.** Its cost is worked out from this run's rates and set-up
  times, not measured: the machine's boot time and copying the night's data are not in it,
  and a prepared image or a persistent volume would shorten the start-up (the summary shows
  both).
- **Learning quality.** It measures speed and memory, not whether nightly learning helps.

## 9. Privacy, and stop the machine afterwards

- Only public models (Qwen3.5 from Hugging Face) and synthetic test data (the
  `ping -> pong-7f3a` sentinel, random tokens for training speed, a fixed filler text for
  serving) are used. Nothing personal goes to the rental: there are no memories,
  conversations or training data yet, and the repo never holds them. The repo itself
  (code, plan and research) is copied there, so delete the instance when you are done.
- **Stop or delete the instance as soon as you have the tarball.** A running GPU costs
  money every hour, and a stopped one can still bill for its disk: on RunPod terminate the
  Pod (and delete its volume), on Vast.ai destroy the instance, on Lambda terminate it.
- If you used a GitHub token, delete it on GitHub.

## For the curious: what the command does

`infra/rental/run-test.sh` keeps everything in one work directory
(`/workspace/selflearning-test`): checks the machine (including the CPU and memory limits of
the container it runs in, which size the builds), installs uv (pinned, checked by hash) and
Python 3.12 (and a pinned cmake if the machine's is older than 3.18), chooses PyTorch's CUDA
build from the driver (CUDA 13.0 with driver 580 or newer, else 12.6; torch 2.14.1 has no
12.8 build), installs the trainer image's exact package versions by hash plus Qwen3.5's fast
linear-attention kernels (fla-core, and causal-conv1d built on the spot), builds the pinned
llama.cpp for this GPU, downloads the three models at pinned commits (checking every file
against Hugging Face's own hashes), converts them to GGUF, and then runs
`brainctl smoke-test` and `brainctl bench` on each. `infra/rental/README.md` lists the
files; the bench's numbers are explained in
[trainer/README.md](../trainer/README.md#the-bench).
