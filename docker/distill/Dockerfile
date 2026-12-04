# syntax=docker/dockerfile:1
#
# docker/distill/Dockerfile: plain TRL 1.19.0 (DistillationTrainer, SDFT, GOLD) for
# growth-spurt distillation and the other TRL-only paths; offline at run time. Pins:
# infra/versions.lock [python.distill]. TRL 1.19.0 accepts transformers >= 4.56.2 (its PyPI
# metadata); 5.17.0 is used so this image tokenizes and renders chat templates exactly like
# the trainer image. torch, PEFT, datasets, accelerate, bitsandbytes and sentencepiece are
# the trainer's versions too: requirements.txt (docker/lock-requirements.sh) is resolved
# against the trainer's lock, so only TRL differs. No Unsloth here.
#
# Same layout as docker/trainer: nvidia/cuda 12.8.1 (Ubuntu 24.04) + Python 3.12, torch
# from the PyTorch CUDA 13.0 index (torch 2.14.1 has no CUDA 12.8 build; GPUs from Turing,
# compute capability 7.5, on: see infra/versions.lock [python.images]), everything else from
# PyPI by hash, `pip check`, the repo's trainer/ package (python -m trainer), non-root,
# every cache under /tmp/cache.
#
# Build context is the repo root (Dockerfile.dockerignore keeps it to trainer/ and
# docker/distill/):
#   docker build -f docker/distill/Dockerfile -t selflearning/distill:trl-1.19.0 .

ARG CUDA_RUNTIME_IMAGE=docker.io/nvidia/cuda:12.8.1-runtime-ubuntu24.04

FROM ${CUDA_RUNTIME_IMAGE} AS python
ARG PIP_VERSION=26.3
ARG TORCH_VERSION=2.14.1
ARG TORCH_CUDA_INDEX=https://download.pytorch.org/whl/cu130
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
# gcc, libc6-dev and the Python headers are for Triton's run-time launcher builds.
# Distro packages follow the digest-pinned base image's archive (DL3008).
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
           python3.12 python3.12-venv python3.12-dev gcc libc6-dev ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && python3.12 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --disable-pip-version-check "pip==${PIP_VERSION}" \
    && /opt/venv/bin/pip install --no-cache-dir --disable-pip-version-check --only-binary=:all: \
           --index-url "${TORCH_CUDA_INDEX}" "torch==${TORCH_VERSION}"
ENV PATH=/opt/venv/bin:${PATH} \
    VIRTUAL_ENV=/opt/venv

FROM python AS distill
ARG TORCH_VERSION=2.14.1
ARG TORCH_CUDA_INDEX=https://download.pytorch.org/whl/cu130
ARG TRL_VERSION=1.19.0
LABEL org.opencontainers.image.title="selflearning distill (TRL)" \
      org.opencontainers.image.description="SelfLearning distillation image: plain TRL, offline" \
      org.opencontainers.image.version="trl-${TRL_VERSION}" \
      org.opencontainers.image.source="https://github.com/nasserq11/selflearning"
COPY docker/distill/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --disable-pip-version-check --only-binary=:all: \
           --no-deps --require-hashes -r /tmp/requirements.txt \
    && pip check \
    && rm /tmp/requirements.txt
# DL3064 flags TOKENIZERS_PARALLELISM for the word TOKEN; no secret is set here.
# hadolint ignore=DL3064
ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_DATASETS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    DO_NOT_TRACK=1 \
    TOKENIZERS_PARALLELISM=false \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/selflearning \
    XDG_CACHE_HOME=/tmp/cache \
    HF_HOME=/tmp/cache/huggingface \
    TRITON_CACHE_DIR=/tmp/cache/triton \
    TORCHINDUCTOR_CACHE_DIR=/tmp/cache/torchinductor \
    SELFLEARNING_TRAINER_FLAVOR=distill
# The pinned torch CUDA build and the pinned TRL.
RUN python -c "import os, torch, importlib.metadata as md; v = os.environ['TORCH_VERSION']; tag = os.environ['TORCH_CUDA_INDEX'].rstrip('/').rsplit('/', 1)[-1]; want = f'{int(tag[2:-1])}.{tag[-1]}'; assert torch.__version__.split('+')[0] == v, (torch.__version__, v); assert (torch.version.cuda or '').startswith(want), (torch.version.cuda, want); assert md.version('trl') == os.environ['TRL_VERSION'], md.version('trl'); print('torch', torch.__version__, 'CUDA', torch.version.cuda, 'trl', md.version('trl'), 'transformers', md.version('transformers'))" \
    && groupadd --system --gid 10001 trainer \
    && useradd --system --no-log-init --uid 10001 --gid trainer --home-dir /home/trainer \
           --create-home --shell /usr/sbin/nologin trainer \
    && install -d -o 10001 -g 10001 /work
COPY trainer/ /opt/selflearning/trainer/
WORKDIR /work
USER 10001:10001
ENTRYPOINT ["python", "-m", "trainer"]
CMD ["--help"]
