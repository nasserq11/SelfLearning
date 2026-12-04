"""llama-server helpers shared by the smoke test, the bench and brainctl (stdlib only).

The serving rules (docs/PLAN.md, section 4, and the shared contract):

- every instance gets an API key; here always --api-key-file, so the key never shows up
  in `ps` or in a report;
- adapters are loaded with --lora and --lora-init-without-apply;
- adapter ids are positional (load order), so a client re-reads GET /lora-adapters after
  every server start and maps ids by path;
- every request carries a complete lora list. Base-only means every id at scale 0,
  because an empty list falls back to the server's global scales (checked in the pinned
  llama.cpp: server-context.cpp get_task_lora / construct_lora_list);
- on the pinned build --lora-init-without-apply only skips applying adapters when the
  context is created: the global scale of `--lora <path>` stays 1.0, so a request without
  a lora list gets every adapter at full scale (measured by the smoke test). Starting with
  `--lora-scaled <path>:0` instead (ServerSpec.lora_global_scale=0.0) makes a missing list
  fall back to base-only (verified on the pinned build);
- chat models run with --jinja and thinking off (--reasoning off on the pinned build;
  `--chat-template-kwargs '{"enable_thinking":false}'` is deprecated there).
"""

from __future__ import annotations

import json
import math
import os
import re
import secrets
import socket
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------------------
# Adapter lists


@dataclass(frozen=True)
class LoadedAdapter:
    """One entry of GET /lora-adapters."""

    id: int
    path: str
    scale: float


def parse_lora_adapters(payload: Any) -> list[LoadedAdapter]:
    """Parse the GET /lora-adapters response and check that ids are 0..n-1."""
    if not isinstance(payload, list):
        raise ValueError(f"GET /lora-adapters returned {type(payload).__name__}, expected a list")
    adapters = [
        LoadedAdapter(id=int(e["id"]), path=str(e["path"]), scale=float(e.get("scale", 0.0)))
        for e in payload
    ]
    ids = sorted(a.id for a in adapters)
    if ids != list(range(len(adapters))):
        raise ValueError(f"adapter ids are not 0..{len(adapters) - 1}: {ids}")
    return sorted(adapters, key=lambda a: a.id)


def _path_key(path: str | os.PathLike[str]) -> str:
    # The server reports the path exactly as it was given on its command line, so compare
    # normalised strings and never resolve symlinks (the server may run in a container).
    return os.path.normpath(os.fspath(path))


def map_ids_by_path(
    adapters: Sequence[LoadedAdapter], paths: Iterable[str | os.PathLike[str]]
) -> dict[str, int]:
    """Map each wanted adapter path to the id the running server gave it."""
    by_path: dict[str, int] = {}
    for adapter in adapters:
        key = _path_key(adapter.path)
        if key in by_path:
            raise ValueError(f"two loaded adapters share the path {adapter.path}")
        by_path[key] = adapter.id
    mapping: dict[str, int] = {}
    for path in paths:
        key = _path_key(path)
        if key not in by_path:
            loaded = ", ".join(sorted(by_path)) or "none"
            raise KeyError(f"adapter {os.fspath(path)} is not loaded (loaded: {loaded})")
        mapping[os.fspath(path)] = by_path[key]
    return mapping


def lora_list(
    adapters: Sequence[LoadedAdapter], scales_by_path: Mapping[str, float]
) -> list[dict[str, float | int]]:
    """A complete per-request lora list: every loaded id, the named paths at their scale.

    Ids not named in scales_by_path get scale 0.0. Never returns a partial list.
    """
    for path, scale in scales_by_path.items():
        if not math.isfinite(float(scale)):
            raise ValueError(f"scale for {path} is not finite: {scale}")
    ids = map_ids_by_path(adapters, scales_by_path.keys())
    scale_by_id = {ids[os.fspath(p)]: float(s) for p, s in scales_by_path.items()}
    return [{"id": a.id, "scale": scale_by_id.get(a.id, 0.0)} for a in adapters]


def base_only(adapters: Sequence[LoadedAdapter]) -> list[dict[str, float | int]]:
    """Base-only request: every loaded id at scale 0 (an empty list would fall back to the
    global scales)."""
    return [{"id": a.id, "scale": 0.0} for a in adapters]


# ---------------------------------------------------------------------------------------
# Server command lines


@dataclass
class ServerSpec:
    """Everything needed to start one llama-server instance."""

    model: str
    api_key_file: str
    loras: Sequence[str] = ()
    # None: `--lora <path>` (global scale 1.0); a number: `--lora-scaled <path>:<scale>`.
    lora_global_scale: float | None = None
    host: str = "127.0.0.1"
    port: int = 8080
    ctx: int | None = None
    parallel: int | None = None
    threads: int | None = None
    gpu_layers: int | None = None
    flash_attn: str | None = None
    cache_type_k: str | None = None
    cache_type_v: str | None = None
    cache_ram_mib: int | None = None
    jinja: bool = True
    reasoning_off: bool = True
    metrics: bool = False
    webui: bool = False
    seed: int | None = None
    extra: Sequence[str] = field(default_factory=tuple)


def server_args(spec: ServerSpec) -> list[str]:
    """llama-server arguments (without the binary) for a spec."""
    if not spec.api_key_file:
        raise ValueError("every llama-server instance needs an API key file")
    args = [
        "-m", spec.model,
        "--host", spec.host,
        "--port", str(spec.port),
        "--api-key-file", spec.api_key_file,
    ]  # fmt: skip
    for path in spec.loras:
        if "," in path:
            raise ValueError(f"adapter paths must not contain commas: {path}")
        if spec.lora_global_scale is None:
            args += ["--lora", path]
        else:
            if ":" in path:
                raise ValueError(f"--lora-scaled cannot take a path with ':': {path}")
            args += ["--lora-scaled", f"{path}:{spec.lora_global_scale:g}"]
    if spec.loras:
        args.append("--lora-init-without-apply")
    if spec.ctx is not None:
        args += ["-c", str(spec.ctx)]
    if spec.parallel is not None:
        args += ["-np", str(spec.parallel)]
    if spec.threads is not None:
        args += ["-t", str(spec.threads)]
    if spec.gpu_layers is not None:
        args += ["-ngl", str(spec.gpu_layers)]
    if spec.flash_attn is not None:
        args += ["--flash-attn", spec.flash_attn]
    if spec.cache_type_k is not None:
        args += ["--cache-type-k", spec.cache_type_k]
    if spec.cache_type_v is not None:
        args += ["--cache-type-v", spec.cache_type_v]
    if spec.cache_ram_mib is not None:
        args += ["--cache-ram", str(spec.cache_ram_mib)]
    if spec.jinja:
        args.append("--jinja")
    if spec.reasoning_off:
        args += ["--reasoning", "off"]
    if spec.metrics:
        args.append("--metrics")
    if not spec.webui:
        args.append("--no-webui")
    if spec.seed is not None:
        args += ["--seed", str(spec.seed)]
    args += list(spec.extra)
    return args


# ---------------------------------------------------------------------------------------
# API keys, ports, versions


def write_api_key(path: str | os.PathLike[str]) -> None:
    """Write a fresh random API key to `path` with mode 0600 (the key is never logged)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(secrets.token_urlsafe(32) + "\n")
    os.chmod(path, 0o600)


def read_api_key(path: str | os.PathLike[str]) -> str:
    """First non-empty, non-comment line, as llama-server reads --api-key-file."""
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            return line
    raise ValueError(f"{path} holds no API key")


def free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


_COMMIT_RE = re.compile(r"commit ([0-9a-f]{7,40})")


def server_version(binary: str | os.PathLike[str]) -> dict[str, str | None]:
    """`llama-server --version`: e.g. 'version: 1.1.0-dev (build 1, commit 59b7165)'."""
    try:
        proc = subprocess.run(
            [os.fspath(binary), "--version"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except OSError as exc:
        return {"raw": None, "commit": None, "error": str(exc)}
    text = (proc.stdout + proc.stderr).strip()
    match = _COMMIT_RE.search(text)
    line = next((ln for ln in text.splitlines() if ln.startswith("version:")), text[:200])
    return {"raw": line, "commit": match.group(1) if match else None}


# ---------------------------------------------------------------------------------------
# HTTP client


class ServerError(RuntimeError):
    pass


class ServerClient:
    """Minimal llama-server client. Proxies are bypassed: servers are always local or on an
    internal network."""

    def __init__(self, base_url: str, api_key: str | None, timeout: float = 300.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _request(
        self, method: str, path: str, body: Any | None = None, timeout: float | None = None
    ) -> tuple[int, Any]:
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.base_url + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with self._opener.open(req, timeout=timeout or self.timeout) as resp:
                raw = resp.read()
                status = resp.status
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            status = exc.code
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            payload = raw.decode("utf-8", errors="replace")
        return status, payload

    def health(self) -> int:
        try:
            status, _ = self._request("GET", "/health", timeout=5)
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            return 0
        return status

    def wait_healthy(self, timeout_s: float, proc: subprocess.Popen[bytes] | None = None) -> float:
        """Poll /health until 200; returns the seconds waited."""
        start = time.monotonic()
        while True:
            if self.health() == 200:
                return time.monotonic() - start
            if proc is not None and proc.poll() is not None:
                raise ServerError(f"llama-server exited with code {proc.returncode} while loading")
            if time.monotonic() - start > timeout_s:
                raise ServerError(f"llama-server not healthy after {timeout_s:.0f} s")
            time.sleep(0.2)

    def _ok(self, method: str, path: str, body: Any | None = None) -> Any:
        status, payload = self._request(method, path, body)
        if status != 200:
            raise ServerError(f"{method} {path} returned {status}: {payload}")
        return payload

    def lora_adapters(self) -> list[LoadedAdapter]:
        return parse_lora_adapters(self._ok("GET", "/lora-adapters"))

    def tokenize(self, content: str, *, add_special: bool = True) -> list[int]:
        payload = self._ok(
            "POST",
            "/tokenize",
            {"content": content, "add_special": add_special, "parse_special": True},
        )
        return [int(t) for t in payload["tokens"]]

    def completion(
        self,
        prompt: str | list[int],
        *,
        lora: list[dict[str, float | int]],
        n_predict: int,
        seed: int = 0,
        ignore_eos: bool = False,
        n_probs: int = 0,
        logit_bias: Sequence[tuple[int, float | bool]] | None = None,
    ) -> dict[str, Any]:
        """Greedy completion (temperature 0) with an explicit, complete lora list.

        n_probs > 0 adds completion_probabilities: per generated token the top n_probs
        tokens with their log-probabilities from the raw logits (post_sampling_probs off; a
        logit_bias changes the sampled token, not these). The pinned server leaves a token
        out of them while it ends in an incomplete UTF-8 sequence (a lone byte token).
        """
        body: dict[str, Any] = {
            "prompt": prompt,
            "n_predict": n_predict,
            "temperature": 0.0,
            "top_k": 1,
            "seed": seed,
            "cache_prompt": False,
            "ignore_eos": ignore_eos,
            "lora": lora,
        }
        if n_probs > 0:
            body.update(n_probs=n_probs, post_sampling_probs=False)
        if logit_bias:
            body["logit_bias"] = [[int(token), bias] for token, bias in logit_bias]
        return self._ok("POST", "/completion", body)

    def stream_completion(
        self,
        prompt: str | list[int],
        *,
        lora: list[dict[str, float | int]],
        n_predict: int,
        seed: int = 0,
    ) -> dict[str, Any]:
        """Streamed greedy completion; measures the time to the first generated token."""
        body = {
            "prompt": prompt,
            "n_predict": n_predict,
            "temperature": 0.0,
            "top_k": 1,
            "seed": seed,
            "cache_prompt": False,
            "stream": True,
            "lora": lora,
        }
        req = urllib.request.Request(
            self.base_url + "/completion", data=json.dumps(body).encode("utf-8"), method="POST"
        )
        req.add_header("Content-Type", "application/json")
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        start = time.perf_counter()
        first_token_s: float | None = None
        content: list[str] = []
        timings: dict[str, Any] = {}
        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8").strip()
                    if not line.startswith("data:"):
                        continue
                    chunk = json.loads(line[len("data:") :].strip())
                    if first_token_s is None and (chunk.get("content") or chunk.get("tokens")):
                        first_token_s = time.perf_counter() - start
                    content.append(chunk.get("content", ""))
                    if chunk.get("stop"):
                        timings = chunk.get("timings", {}) or {}
                        break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise ServerError(f"POST /completion (stream) returned {exc.code}: {detail}") from exc
        total_s = time.perf_counter() - start
        return {
            "first_token_ms": None if first_token_s is None else first_token_s * 1000.0,
            "total_ms": total_s * 1000.0,
            "content": "".join(content),
            "timings": timings,
        }


# ---------------------------------------------------------------------------------------
# A local llama-server process


class LocalServer:
    """Start a llama-server binary on this machine and stop it again."""

    def __init__(
        self,
        binary: str | os.PathLike[str],
        spec: ServerSpec,
        log_path: str | os.PathLike[str],
        env: Mapping[str, str] | None = None,
    ) -> None:
        self.binary = os.fspath(binary)
        self.spec = spec
        self.log_path = Path(log_path)
        self.env = dict(env) if env is not None else None
        self.proc: subprocess.Popen[bytes] | None = None

    @property
    def url(self) -> str:
        return f"http://{self.spec.host}:{self.spec.port}"

    @property
    def command(self) -> list[str]:
        return [self.binary, *server_args(self.spec)]

    def start(self, timeout_s: float = 300.0) -> float:
        """Start the server and wait for /health; returns seconds from launch to healthy."""
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        log = self.log_path.open("ab")
        launched = time.monotonic()
        try:
            self.proc = subprocess.Popen(
                self.command, stdout=log, stderr=subprocess.STDOUT, env=self.env
            )
        finally:
            log.close()
        client = ServerClient(self.url, api_key=None)
        try:
            client.wait_healthy(timeout_s, proc=self.proc)
        except ServerError as exc:
            self.stop()
            raise ServerError(f"{exc}; log tail:\n{tail(self.log_path)}") from exc
        return time.monotonic() - launched

    def stop(self) -> None:
        if self.proc is None:
            return
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=30)
        self.proc = None

    def __enter__(self) -> LocalServer:
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()


def tail(path: str | os.PathLike[str], lines: int = 30) -> str:
    try:
        return "\n".join(
            Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]
        )
    except OSError:
        return "(no log)"
