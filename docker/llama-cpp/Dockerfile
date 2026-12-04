# syntax=docker/dockerfile:1
#
# docker/llama-cpp/Dockerfile: the one pinned llama.cpp (infra/versions.lock [llama_cpp]),
# built from the same verified source checkout into two images:
#
#   --target cuda   CUDA backend (plus CPU fallback): llm-main, llm-eval
#   --target cpu    CPU only: llm-night, embed, the advisory judge, GGUF conversion
#
# Both ship llama-server, llama-cli, llama-perplexity, llama-quantize and llama-imatrix,
# plus convert_hf_to_gguf.py, convert_lora_to_gguf.py, conversion/ and gguf-py from the
# same commit, with the converters' Python packages installed by hash into
# /opt/llama.cpp/venv. Both run as the non-root user llama (uid 10001). No web UI is
# compiled in, and the build downloads nothing but the pinned source, the base images, apt
# packages, the CPU torch wheel and the hash-locked Python packages.
#
# Build it with docker/build.sh, which passes the digest-pinned base images (FROM
# repo:tag@sha256:...) and every pin from infra/versions.lock. By hand, unpinned:
#   docker build -f docker/llama-cpp/Dockerfile --target cpu \
#       -t selflearning/llama-cpp:b12973-cpu docker/llama-cpp
#
# Run: there is no ENTRYPOINT; name the program, for example
#   docker run --rm selflearning/llama-cpp:b12973-cpu llama-server --version
#   docker run --rm --network none -v /srv/selflearning/models:/models:ro ... \
#       python3 /opt/llama.cpp/convert_lora_to_gguf.py --base /models/hf/qwen3.5-2b --outtype f16 ...

# Base images: docker/build.sh replaces these defaults with repo:tag@digest.
ARG CUDA_DEVEL_IMAGE=docker.io/nvidia/cuda:12.8.1-devel-ubuntu24.04
ARG CUDA_RUNTIME_IMAGE=docker.io/nvidia/cuda:12.8.1-runtime-ubuntu24.04
ARG UBUNTU_IMAGE=docker.io/library/ubuntu:noble-20261120.1

# -----------------------------------------------------------------------------------------
# source: clone the pinned tag and refuse to go on unless HEAD is exactly the pinned commit
# (a moved or forged tag stops the build here).
FROM ${UBUNTU_IMAGE} AS source
ARG LLAMA_CPP_REPO=https://github.com/ggml-org/llama.cpp
ARG LLAMA_CPP_TAG=b12973
ARG LLAMA_CPP_COMMIT=59b716523f1ba73be12a9f0f51eb4c072b7fa523
# Distro packages follow the digest-pinned base image's archive, so they are not pinned
# one by one (DL3008).
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/* \
    && git clone --depth 1 --branch "${LLAMA_CPP_TAG}" "${LLAMA_CPP_REPO}" /src/llama.cpp \
    && actual="$(git -C /src/llama.cpp rev-parse HEAD)" \
    && if [ "${actual}" != "${LLAMA_CPP_COMMIT}" ]; then \
           echo "llama.cpp ${LLAMA_CPP_TAG} points at ${actual}, expected ${LLAMA_CPP_COMMIT}: refusing to build" >&2; \
           exit 1; \
       fi \
    && printf 'tag=%s\ncommit=%s\nrepo=%s\n' "${LLAMA_CPP_TAG}" "${LLAMA_CPP_COMMIT}" "${LLAMA_CPP_REPO}" \
           > /src/llama.cpp/SELFLEARNING_PIN

# -----------------------------------------------------------------------------------------
# CMake settings shared by both builds:
#   GGML_NATIVE=OFF, GGML_BACKEND_DL=ON, GGML_CPU_ALL_VARIANTS=ON: the CPU backend is built
#     for every x86-64 level and the best one is picked at run time, so the image does not
#     depend on the CPU it was built on (the same choice as upstream's images);
#   LLAMA_BUILD_UI=OFF, LLAMA_USE_PREBUILT_UI=OFF: no web UI, and no UI download from
#     Hugging Face during the build; the brain talks to llama-server over its API only;
#   LLAMA_OPENSSL=OFF: the servers cannot fetch models over HTTPS (-hf); models only come
#     from the hash-checked, read-only mounts;
#   CMAKE_BUILD_WITH_INSTALL_RPATH=ON, CMAKE_INSTALL_RPATH=$ORIGIN: every binary and
#     library has exactly RUNPATH [$ORIGIN], so it finds its libraries next to itself
#     wherever it is copied (the default build RPATH ends in an empty entry, which the
#     loader would read as the current directory; the build checks this);
#   LLAMA_BUILD_NUMBER: the tag's number, so `llama-server --version` reports it (a
#     shallow clone would otherwise report build 1).
# llama-export-lora is not built: at this commit it exists only when GGML_BACKEND_DL is
# off (it links the CPU backend directly). The plan needs it only for consolidation and
# growth spurts; a static side build can add it then.

# -----------------------------------------------------------------------------------------
# build-cpu: CPU-only binaries, with Ubuntu 24.04's default compiler (GCC 13).
FROM ${UBUNTU_IMAGE} AS build-cpu
ARG LLAMA_CPP_TAG=b12973
# Empty means one job per CPU.
ARG BUILD_JOBS=""
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential cmake git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=source /src/llama.cpp /src/llama.cpp
WORKDIR /src/llama.cpp
RUN cmake -S . -B build \
        -DCMAKE_BUILD_TYPE=Release \
        -DGGML_NATIVE=OFF -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON \
        -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
        -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_OPENSSL=OFF \
        -DLLAMA_BUILD_NUMBER="${LLAMA_CPP_TAG#b}" \
        -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON -DCMAKE_INSTALL_RPATH="\$ORIGIN" \
    && cmake --build build --config Release -j"${BUILD_JOBS:-$(nproc)}" \
        --target llama-server llama-cli llama-perplexity llama-quantize llama-imatrix \
    && mkdir -p /opt/llama.cpp/bin \
    && cp -P build/bin/llama-server build/bin/llama-cli build/bin/llama-perplexity \
             build/bin/llama-quantize build/bin/llama-imatrix \
             build/bin/*.so* /opt/llama.cpp/bin/ \
    && cp -r convert_hf_to_gguf.py convert_lora_to_gguf.py conversion gguf-py requirements \
             LICENSE licenses SELFLEARNING_PIN /opt/llama.cpp/ \
    && for f in /opt/llama.cpp/bin/llama-* /opt/llama.cpp/bin/*.so; do \
           readelf -d "$f" | grep -F "Library runpath: [\$ORIGIN]" >/dev/null \
               || { echo "unexpected RUNPATH in $f" >&2; exit 1; }; \
       done

# -----------------------------------------------------------------------------------------
# build-cuda: the same binaries with the CUDA backend.
#
# CUDA_ARCHITECTURES "75;86;89;120" covers the consumer cards the plan can meet, from
# Turing to Blackwell. A plain number builds both native code (SASS) and PTX for it:
#   75   Turing: RTX 20xx, GTX 16xx, T4, Quadro RTX (the oldest likely 12-16 GB card here;
#        no bf16, so the tier file switches LoRA to fp16)
#   86   Ampere: RTX 30xx, RTX A2000-A6000 (its SASS also runs on 8.7 and 8.9)
#   89   Ada: RTX 40xx, L4 (native code for Ada's own instructions)
#   120  Blackwell: RTX 50xx (ggml rewrites it to 120a for the FP4 tensor-core path;
#        CUDA 12.8 is the first toolkit that knows it)
# The PTX of 75 lets newer non-consumer cards (for example an A100, 8.0) run after a JIT
# compile on first start. Pascal (61) and Volta (70) cards are not covered, and neither
# are they by the trainer images (torch 2.14.1 for CUDA 13.0 starts at 7.5), so
# inventory.sh --vm stops on them; adding 61 or 70 here (CUDA 12.8 still supports both)
# is part of the recorded toolchain decision docs/M0-RUNBOOK.md step 12 describes. Fewer
# architectures build faster; the build is heavy (allow 30-60 min on 12-16 vCPUs, and
# about 3 GB of RAM per job: docker/build.sh sets BUILD_JOBS from free memory).
# GCC 14 as host compiler matches upstream's own CUDA image at this commit.
# Flash attention: the default GGML_CUDA_FA_QUANTS already includes q8_0-q8_0, the
# KV-cache type llm-main uses.
FROM ${CUDA_DEVEL_IMAGE} AS build-cuda
ARG LLAMA_CPP_TAG=b12973
ARG CUDA_ARCHITECTURES="75;86;89;120"
ARG BUILD_JOBS=""
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential gcc-14 g++-14 cmake git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ENV CC=gcc-14 CXX=g++-14 CUDAHOSTCXX=g++-14
COPY --from=source /src/llama.cpp /src/llama.cpp
WORKDIR /src/llama.cpp
# The CUDA driver library is not present at build time (only its stub), hence
# --allow-shlib-undefined, as upstream does.
RUN cmake -S . -B build \
        -DCMAKE_BUILD_TYPE=Release \
        -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="${CUDA_ARCHITECTURES}" \
        -DGGML_NATIVE=OFF -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON \
        -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
        -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_OPENSSL=OFF \
        -DLLAMA_BUILD_NUMBER="${LLAMA_CPP_TAG#b}" \
        -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON -DCMAKE_INSTALL_RPATH="\$ORIGIN" \
        -DCMAKE_EXE_LINKER_FLAGS=-Wl,--allow-shlib-undefined \
    && cmake --build build --config Release -j"${BUILD_JOBS:-$(nproc)}" \
        --target llama-server llama-cli llama-perplexity llama-quantize llama-imatrix \
    && mkdir -p /opt/llama.cpp/bin \
    && cp -P build/bin/llama-server build/bin/llama-cli build/bin/llama-perplexity \
             build/bin/llama-quantize build/bin/llama-imatrix \
             build/bin/*.so* /opt/llama.cpp/bin/ \
    && cp -r convert_hf_to_gguf.py convert_lora_to_gguf.py conversion gguf-py requirements \
             LICENSE licenses SELFLEARNING_PIN /opt/llama.cpp/ \
    && test -e /opt/llama.cpp/bin/libggml-cuda.so \
    && for f in /opt/llama.cpp/bin/llama-* /opt/llama.cpp/bin/*.so; do \
           readelf -d "$f" | grep -F "Library runpath: [\$ORIGIN]" >/dev/null \
               || { echo "unexpected RUNPATH in $f" >&2; exit 1; }; \
       done

# -----------------------------------------------------------------------------------------
# converters: the Python venv for convert_hf_to_gguf.py and convert_lora_to_gguf.py, built
# once and copied into both images. torch is llama.cpp's own pin, CPU build, from the
# PyTorch CPU index; everything else is installed by hash from requirements-convert.txt
# (generated by docker/lock-requirements.sh). Wheels only, nothing is compiled.
FROM ${UBUNTU_IMAGE} AS converters
ARG PIP_VERSION=26.3
ARG CONVERT_TORCH_VERSION=2.11.0
ARG TORCH_CPU_INDEX=https://download.pytorch.org/whl/cpu
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-convert.txt /tmp/requirements-convert.txt
RUN python3 -m venv /opt/llama.cpp/venv \
    && /opt/llama.cpp/venv/bin/pip install --no-cache-dir --disable-pip-version-check "pip==${PIP_VERSION}" \
    && /opt/llama.cpp/venv/bin/pip install --no-cache-dir --disable-pip-version-check --only-binary=:all: \
           --index-url "${TORCH_CPU_INDEX}" "torch==${CONVERT_TORCH_VERSION}" \
    && /opt/llama.cpp/venv/bin/pip install --no-cache-dir --disable-pip-version-check --only-binary=:all: \
           --no-deps --require-hashes -r /tmp/requirements-convert.txt \
    && /opt/llama.cpp/venv/bin/pip check \
    && /opt/llama.cpp/venv/bin/python -c "import torch, transformers, sentencepiece, safetensors, numpy, huggingface_hub; assert torch.__version__.split('+')[0] == '${CONVERT_TORCH_VERSION}', torch.__version__" \
    && rm /tmp/requirements-convert.txt

# -----------------------------------------------------------------------------------------
# cpu: the CPU image.
FROM ${UBUNTU_IMAGE} AS cpu
ARG LLAMA_CPP_TAG=b12973
ARG LLAMA_CPP_COMMIT=59b716523f1ba73be12a9f0f51eb4c072b7fa523
LABEL org.opencontainers.image.title="selflearning llama.cpp (CPU)" \
      org.opencontainers.image.description="Pinned llama.cpp: llama-server, tools and GGUF converters, CPU build" \
      org.opencontainers.image.version="${LLAMA_CPP_TAG}" \
      org.opencontainers.image.revision="${LLAMA_CPP_COMMIT}" \
      org.opencontainers.image.source="https://github.com/ggml-org/llama.cpp" \
      org.opencontainers.image.licenses="MIT"
# libgomp1: OpenMP for the CPU backend. python3: the converters' interpreter (the venv
# from the converters stage points at /usr/bin/python3).
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 python3 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 llama \
    && useradd --system --no-log-init --uid 10001 --gid llama --home-dir /home/llama \
           --create-home --shell /usr/sbin/nologin llama
COPY --from=build-cpu /opt/llama.cpp /opt/llama.cpp
COPY --from=converters /opt/llama.cpp/venv /opt/llama.cpp/venv
# Offline unless a caller says otherwise (fetch-models.sh does, for its download step).
ENV PATH=/opt/llama.cpp/venv/bin:/opt/llama.cpp/bin:/opt/llama.cpp:${PATH} \
    PYTHONPATH=/opt/llama.cpp/gguf-py \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    DO_NOT_TRACK=1
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
# Every binary and library resolves its libraries, the server starts far enough to print
# its version, and both converters import their whole stack.
RUN for f in /opt/llama.cpp/bin/llama-* /opt/llama.cpp/bin/*.so; do \
        missing="$(ldd "$f" | grep 'not found' || true)"; \
        if [ -n "${missing}" ]; then echo "unresolved libraries in $f:" >&2; echo "${missing}" >&2; exit 1; fi; \
    done \
    && llama-server --version \
    && python3 /opt/llama.cpp/convert_hf_to_gguf.py --help >/dev/null \
    && python3 /opt/llama.cpp/convert_lora_to_gguf.py --help >/dev/null
WORKDIR /home/llama
USER 10001:10001
CMD ["llama-server", "--version"]

# -----------------------------------------------------------------------------------------
# cuda: the CUDA image (the default target). Needs the NVIDIA driver (R580+) and the NVIDIA
# Container Toolkit on the host; the CUDA libraries come from the runtime base image.
FROM ${CUDA_RUNTIME_IMAGE} AS cuda
ARG LLAMA_CPP_TAG=b12973
ARG LLAMA_CPP_COMMIT=59b716523f1ba73be12a9f0f51eb4c072b7fa523
LABEL org.opencontainers.image.title="selflearning llama.cpp (CUDA)" \
      org.opencontainers.image.description="Pinned llama.cpp: llama-server, tools and GGUF converters, CUDA build" \
      org.opencontainers.image.version="${LLAMA_CPP_TAG}" \
      org.opencontainers.image.revision="${LLAMA_CPP_COMMIT}" \
      org.opencontainers.image.source="https://github.com/ggml-org/llama.cpp" \
      org.opencontainers.image.licenses="MIT"
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 python3 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 llama \
    && useradd --system --no-log-init --uid 10001 --gid llama --home-dir /home/llama \
           --create-home --shell /usr/sbin/nologin llama
COPY --from=build-cuda /opt/llama.cpp /opt/llama.cpp
COPY --from=converters /opt/llama.cpp/venv /opt/llama.cpp/venv
ENV PATH=/opt/llama.cpp/venv/bin:/opt/llama.cpp/bin:/opt/llama.cpp:${PATH} \
    PYTHONPATH=/opt/llama.cpp/gguf-py \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    DO_NOT_TRACK=1
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
# There is no GPU or driver at build time, so libcuda.so.1 (which the NVIDIA Container
# Toolkit mounts from the host driver at run time) is the only library allowed to be
# missing; the CUDA runtime and cuBLAS must resolve from the base image.
RUN for f in /opt/llama.cpp/bin/llama-* /opt/llama.cpp/bin/*.so; do \
        missing="$(ldd "$f" | grep 'not found' | grep -v 'libcuda\.so\.1' || true)"; \
        if [ -n "${missing}" ]; then echo "unresolved libraries in $f:" >&2; echo "${missing}" >&2; exit 1; fi; \
    done \
    && llama-server --version \
    && python3 /opt/llama.cpp/convert_hf_to_gguf.py --help >/dev/null \
    && python3 /opt/llama.cpp/convert_lora_to_gguf.py --help >/dev/null
WORKDIR /home/llama
USER 10001:10001
CMD ["llama-server", "--version"]
