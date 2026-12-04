"""Where brainctl runs the trainer and llama-server: on this machine or in the pinned images.

LocalRunner: the cloud container (or a shell inside an image). `python -m trainer ...`
runs with this Python, llama-server comes from a local build directory.

DockerRunner: the brain VM. The images are the ones infra/versions.lock [local_images]
names (built by docker/build.sh):

  train    trainer (Unsloth) or trainer_peft (the plain PEFT/TRL fallback), --gpus all,
           no network; the image's ENTRYPOINT is `python -m trainer`
  convert  llama_cpp_cpu, which holds the pinned converters in /opt/llama.cpp; the repo's
           trainer/ is mounted read-only and run with the image's Python
  servers  llama_cpp_cuda (GPU) or llama_cpp_cpu, the port published on 127.0.0.1 only
  checks   this machine's Python (stdlib only), against the published port

Mounts use the same path inside and outside the container, so the paths in reports and
in GET /lora-adapters are identical everywhere. Containers run as the invoking user, so
what they write belongs to that user. The models are mounted read-only. No container
gets docker.sock.
"""

from __future__ import annotations

import importlib
import os
import shlex
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType
from typing import Any

CODE_IN_IMAGE = "/opt/selflearning"


def import_trainer_llama(repo: Path) -> ModuleType:
    """trainer.llama (stdlib only) from the repo checkout."""
    root = str(repo)
    if root not in sys.path:
        sys.path.insert(0, root)
    return importlib.import_module("trainer.llama")


@dataclass(frozen=True)
class Mount:
    """A host path mounted at the same path inside a container."""

    path: Path
    read_only: bool = True

    def volume(self) -> str:
        p = str(self.path)
        return f"{p}:{p}:ro" if self.read_only else f"{p}:{p}"


@dataclass(frozen=True)
class Images:
    trainer: str
    trainer_peft: str
    llama_cuda: str
    llama_cpu: str

    @classmethod
    def from_lock(cls, lock: dict[str, Any], **overrides: str | None) -> Images:
        local = lock.get("local_images", {})
        values = {
            "trainer": overrides.get("trainer") or local.get("trainer"),
            "trainer_peft": overrides.get("trainer_peft") or local.get("trainer_peft"),
            "llama_cuda": overrides.get("llama_cuda") or local.get("llama_cpp_cuda"),
            "llama_cpu": overrides.get("llama_cpu") or local.get("llama_cpp_cpu"),
        }
        missing = [k for k, v in values.items() if not v]
        if missing:
            raise ValueError(
                f"no image for {missing}: infra/versions.lock [local_images] lacks them; pass "
                "--trainer-image / --trainer-peft-image / --llama-image / --llama-cpu-image"
            )
        return cls(**{k: str(v) for k, v in values.items()})


class ServerHandle(ABC):
    url: str
    start_s: float

    @abstractmethod
    def stop(self) -> float:
        """Stop the server; returns the seconds it took."""


class _LocalHandle(ServerHandle):
    def __init__(self, server: Any, start_s: float) -> None:
        self.server, self.url, self.start_s = server, server.url, start_s

    def stop(self) -> float:
        t0 = time.monotonic()
        self.server.stop()
        return time.monotonic() - t0


class _DryHandle(ServerHandle):
    def __init__(self, url: str) -> None:
        self.url, self.start_s = url, 0.0

    def stop(self) -> float:
        return 0.0


class Runner(ABC):
    kind = "abstract"

    def __init__(
        self, repo: Path, *, dry_run: bool = False, out: Callable[[str], None] = print
    ) -> None:
        self.repo = repo
        self.dry_run = dry_run
        self.out = out
        self.llama = import_trainer_llama(repo)

    # --- this machine (checks, bench clients) ---
    def host_command(self, args: Sequence[str]) -> list[str]:
        return [sys.executable, "-m", "trainer", *map(str, args)]

    def host_env(self) -> dict[str, str]:
        env = dict(os.environ)
        old = env.get("PYTHONPATH")
        env["PYTHONPATH"] = str(self.repo) + (os.pathsep + old if old else "")
        return env

    def run_host(self, args: Sequence[str]) -> int:
        return self._exec(self.host_command(args), env=self.host_env())

    # --- jobs: "train" (torch) and "convert" (the pinned converters) ---
    @abstractmethod
    def job_command(
        self,
        job: str,
        args: Sequence[str],
        *,
        mounts: Sequence[Mount],
        workdir: Path,
        flavor: str = "unsloth",
    ) -> list[str]: ...

    def job_env(self) -> dict[str, str] | None:
        return None

    def run_job(
        self,
        job: str,
        args: Sequence[str],
        *,
        mounts: Sequence[Mount],
        workdir: Path,
        flavor: str = "unsloth",
    ) -> int:
        cmd = self.job_command(job, args, mounts=mounts, workdir=workdir, flavor=flavor)
        return self._exec(cmd, env=self.job_env())

    # --- llama-server ---
    @abstractmethod
    def server_command(
        self, spec: Any, *, gpu: bool, mounts: Sequence[Mount], name: str
    ) -> list[str]: ...

    @abstractmethod
    def start_server(
        self,
        spec: Any,
        *,
        gpu: bool,
        mounts: Sequence[Mount],
        name: str,
        log_path: Path,
        timeout_s: float = 600.0,
    ) -> ServerHandle: ...

    @abstractmethod
    def llama_version(self, *, gpu: bool) -> dict[str, Any]:
        """`llama-server --version` of the server this runner starts ({'raw', 'commit'})."""

    def _exec(self, cmd: Sequence[str], env: dict[str, str] | None = None) -> int:
        self.out("$ " + shlex.join(cmd))
        if self.dry_run:
            return 0
        return subprocess.run(list(cmd), env=env, check=False).returncode


class LocalRunner(Runner):
    """Everything on this machine."""

    kind = "local"

    def __init__(
        self,
        repo: Path,
        *,
        python: str | None = None,
        convert_python: str | None = None,
        llama_bin_dir: Path | None = None,
        dry_run: bool = False,
        out: Callable[[str], None] = print,
    ) -> None:
        super().__init__(repo, dry_run=dry_run, out=out)
        self.python = python or sys.executable
        # The converters may run in another environment, as on the box, where they live in
        # the llama-cpp image with llama.cpp's own pins (infra/versions.lock [python.convert]).
        self.convert_python = convert_python or self.python
        self.llama_bin_dir = llama_bin_dir

    def job_command(
        self,
        job: str,
        args: Sequence[str],
        *,
        mounts: Sequence[Mount],
        workdir: Path,
        flavor: str = "unsloth",
    ) -> list[str]:
        if job not in ("train", "convert"):
            raise ValueError(f"unknown job {job!r}")
        python = self.python if job == "train" else self.convert_python
        return [python, "-m", "trainer", *map(str, args)]

    def job_env(self) -> dict[str, str]:
        return self.host_env()

    def server_binary(self) -> str:
        return str(self.llama_bin_dir / "llama-server") if self.llama_bin_dir else "llama-server"

    def server_command(
        self, spec: Any, *, gpu: bool, mounts: Sequence[Mount], name: str
    ) -> list[str]:
        return [self.server_binary(), *self.llama.server_args(spec)]

    def start_server(
        self,
        spec: Any,
        *,
        gpu: bool,
        mounts: Sequence[Mount],
        name: str,
        log_path: Path,
        timeout_s: float = 600.0,
    ) -> ServerHandle:
        self.out("$ " + shlex.join(self.server_command(spec, gpu=gpu, mounts=mounts, name=name)))
        if self.dry_run:
            return _DryHandle(f"http://{spec.host}:{spec.port}")
        server = self.llama.LocalServer(self.server_binary(), spec, log_path)
        start_s = server.start(timeout_s)
        return _LocalHandle(server, start_s)

    def llama_version(self, *, gpu: bool) -> dict[str, Any]:
        return dict(self.llama.server_version(self.server_binary()))


class _DockerHandle(ServerHandle):
    def __init__(self, docker: str, name: str, url: str, start_s: float, log_path: Path) -> None:
        self.docker, self.name, self.url, self.start_s, self.log_path = (
            docker,
            name,
            url,
            start_s,
            log_path,
        )

    def stop(self) -> float:
        t0 = time.monotonic()
        subprocess.run(
            [self.docker, "stop", "-t", "30", self.name], capture_output=True, check=False
        )
        seconds = time.monotonic() - t0
        _save_logs(self.docker, self.name, self.log_path)
        subprocess.run([self.docker, "rm", "-f", self.name], capture_output=True, check=False)
        return seconds


def _save_logs(docker: str, name: str, log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log:
        subprocess.run([docker, "logs", name], stdout=log, stderr=subprocess.STDOUT, check=False)


class DockerRunner(Runner):
    """The pinned images on the brain VM."""

    kind = "docker"

    def __init__(
        self,
        repo: Path,
        *,
        images: Images,
        user: str | None = None,
        docker: str = "docker",
        mount_code: bool = True,
        shm_size: str = "2g",
        dry_run: bool = False,
        out: Callable[[str], None] = print,
    ) -> None:
        super().__init__(repo, dry_run=dry_run, out=out)
        self.images = images
        self.user = user or f"{os.getuid()}:{os.getgid()}"
        self.docker = docker
        self.mount_code = mount_code
        self.shm_size = shm_size

    def _volumes(self, mounts: Sequence[Mount]) -> list[str]:
        flags: list[str] = []
        for mount in mounts:
            if not mount.path.is_absolute():
                raise ValueError(f"mounts must be absolute paths: {mount.path}")
            flags += ["-v", mount.volume()]
        return flags

    def _code_volume(self) -> list[str]:
        return ["-v", f"{self.repo / 'trainer'}:{CODE_IN_IMAGE}/trainer:ro"]

    def job_command(
        self,
        job: str,
        args: Sequence[str],
        *,
        mounts: Sequence[Mount],
        workdir: Path,
        flavor: str = "unsloth",
    ) -> list[str]:
        # HOME=/tmp: the images' home directories belong to uid 10001, not the invoking
        # user; the images already send every cache to /tmp/cache.
        base = [
            self.docker,
            "run",
            "--rm",
            "--network",
            "none",
            "--user",
            self.user,
            "-e",
            "HOME=/tmp",
        ]
        if job == "train":
            if flavor not in ("unsloth", "peft"):
                raise ValueError(f"unknown trainer flavor {flavor!r}")
            image = self.images.trainer if flavor == "unsloth" else self.images.trainer_peft
            cmd = [*base, "--gpus", "all", "--shm-size", self.shm_size]
            if self.mount_code:
                cmd += self._code_volume()
            # The trainer image's ENTRYPOINT is `python -m trainer`.
            return [*cmd, *self._volumes(mounts), "-w", str(workdir), image, *map(str, args)]
        if job == "convert":
            # The llama-cpp image has no ENTRYPOINT and no trainer/: mount it and name python3.
            cmd = [
                *base,
                "-e",
                f"PYTHONPATH={CODE_IN_IMAGE}:/opt/llama.cpp/gguf-py",
                *self._code_volume(),
            ]
            return [
                *cmd, *self._volumes(mounts), "-w", str(workdir), self.images.llama_cpu,
                "python3", "-m", "trainer", *map(str, args),
            ]  # fmt: skip
        raise ValueError(f"unknown job {job!r}")

    def server_command(
        self, spec: Any, *, gpu: bool, mounts: Sequence[Mount], name: str
    ) -> list[str]:
        inner = replace(spec, host="0.0.0.0")  # inside the container; published on 127.0.0.1
        cmd = [self.docker, "run", "-d", "--name", name, "--user", self.user]
        cmd += ["-p", f"127.0.0.1:{spec.port}:{spec.port}"]
        if gpu:
            cmd += ["--gpus", "all"]
        image = self.images.llama_cuda if gpu else self.images.llama_cpu
        return [*cmd, *self._volumes(mounts), image, "llama-server", *self.llama.server_args(inner)]

    def start_server(
        self,
        spec: Any,
        *,
        gpu: bool,
        mounts: Sequence[Mount],
        name: str,
        log_path: Path,
        timeout_s: float = 600.0,
    ) -> ServerHandle:
        cmd = self.server_command(spec, gpu=gpu, mounts=mounts, name=name)
        url = f"http://127.0.0.1:{spec.port}"
        self.out("$ " + shlex.join(cmd))
        if self.dry_run:
            return _DryHandle(url)
        launched = time.monotonic()
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise self.llama.ServerError(f"docker run failed: {proc.stderr.strip()}")
        client = self.llama.ServerClient(url, api_key=None)
        while client.health() != 200:
            state = subprocess.run(
                [self.docker, "inspect", "-f", "{{.State.Running}}", name],
                capture_output=True, text=True, check=False,
            )  # fmt: skip
            if state.stdout.strip() != "true" or time.monotonic() - launched > timeout_s:
                _save_logs(self.docker, name, log_path)
                subprocess.run([self.docker, "rm", "-f", name], capture_output=True, check=False)
                raise self.llama.ServerError(
                    f"llama-server container {name} did not become healthy; log: {log_path}\n"
                    f"{self.llama.tail(log_path)}"
                )
            time.sleep(0.5)
        return _DockerHandle(self.docker, name, url, time.monotonic() - launched, log_path)

    def llama_version(self, *, gpu: bool) -> dict[str, Any]:
        image = self.images.llama_cuda if gpu else self.images.llama_cpu
        proc = subprocess.run(
            [self.docker, "run", "--rm", "--network", "none", image, "llama-server", "--version"],
            capture_output=True, text=True, check=False, timeout=120,
        )  # fmt: skip
        text = proc.stdout + proc.stderr
        match = self.llama._COMMIT_RE.search(text)
        return {
            "raw": text.strip().splitlines()[0] if text.strip() else None,
            "commit": match.group(1) if match else None,
        }
