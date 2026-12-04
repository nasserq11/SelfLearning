"""The test rental's helper (src/selflearning/cli/rental.py): the torch build for a driver,
the results name, the model download and pinning (against a fake hub), the lock edit and
the results packer."""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import shlex
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml

from selflearning.cli import rental
from selflearning.cli.rental import (
    Fetcher,
    FetchError,
    FetchOptions,
    Unsupported,
    choose_torch,
    lock_with_pins,
    merge_capacity,
    read_env,
    read_phases,
    results_name,
    runs_on,
)
from selflearning.cli.schemas import load_capacity


@pytest.fixture
def lock_text(lock_file: Path) -> str:
    """tests/conftest.py's sample lock (qwen3.5-2b at "main", nothing recorded)."""
    return lock_file.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- torch index


@pytest.mark.parametrize(
    ("driver", "cc", "tag", "toolkit"),
    [
        ("580.95.05", "8.9", "cu130", "cuda-toolkit-13-0"),  # RTX 6000 Ada, R580
        ("580.65.06", "9.0", "cu130", "cuda-toolkit-13-0"),  # H200, the first R580
        ("590.44.01", "12.0", "cu130", "cuda-toolkit-13-0"),  # RTX 5090 / PRO 4500 Blackwell
        ("580.95.05", "10.0", "cu130", "cuda-toolkit-13-0"),  # B200
        ("575.57.08", "9.0", "cu126", "cuda-toolkit-12-6"),  # H200 on an older driver
        ("570.172.08", "8.9", "cu126", "cuda-toolkit-12-6"),  # Ada on an older driver
        ("525.60.13", "8.0", "cu126", "cuda-toolkit-12-6"),  # the CUDA 12 floor, A100
    ],
)
def test_torch_build_follows_the_driver(driver: str, cc: str, tag: str, toolkit: str) -> None:
    choice = choose_torch(driver, cc)
    assert choice.tag == tag
    assert choice.index == f"https://download.pytorch.org/whl/{tag}"
    assert choice.toolkit_package == toolkit
    assert choice.toolkit_major == (13 if tag == "cu130" else 12)
    values = dict(line.split("=", 1) for line in shlex.split(choice.shell(), posix=True))
    assert values["TORCH_TAG"] == tag
    assert values["CUDA_TOOLKIT_MAJOR"] == str(choice.toolkit_major)
    assert values["TORCH_REASON"] == choice.reason


@pytest.mark.parametrize(
    ("driver", "cc", "message"),
    [
        ("570.172.08", "12.0", "needs driver 580 or newer"),  # Blackwell on R570
        ("580.95.05", "7.5", "bf16"),  # Turing: no bf16
        ("580.95.05", "7.0", "bf16"),  # V100
        ("525.60.12", "8.6", "too old"),
        ("470.256.02", "8.0", "too old"),
    ],
)
def test_unsupported_machines_say_why(driver: str, cc: str, message: str) -> None:
    with pytest.raises(Unsupported, match=message):
        choose_torch(driver, cc)


def test_torch_index_command_exit_codes(capsys: pytest.CaptureFixture[str]) -> None:
    assert rental.main(["torch-index", "--driver", "580.95.05", "--cc", "9.0"]) == 0
    assert "TORCH_TAG=cu130" in capsys.readouterr().out
    assert rental.main(["torch-index", "--driver", "570.1", "--cc", "12.0"]) == 3
    assert "UNSUPPORTED" in capsys.readouterr().err
    assert rental.main(["torch-index", "--driver", "x", "--cc", "9.0"]) == 1


def test_machine_code_compatibility() -> None:
    builds = rental.TORCH_CUDA_BUILDS
    assert runs_on((8, 9), builds["12.6"])  # Ada runs sm_86 code
    assert runs_on((9, 0), builds["12.6"])
    assert not runs_on((12, 0), builds["12.6"])  # no Blackwell in the CUDA 12.6 build
    assert runs_on((12, 0), builds["13.0"])
    assert runs_on((10, 3), builds["13.0"])  # B300 runs sm_100 code
    assert not runs_on((7, 0), builds["13.0"])


def test_the_images_index_is_the_580_choice(repo: Path) -> None:
    """versions.lock's CUDA index (the images') is what a driver 580+ rental installs."""
    lock = tomllib.loads((repo / "infra" / "versions.lock").read_text(encoding="utf-8"))
    images = lock["python"]["images"]
    assert choose_torch("580.95.05", "8.9").index == images["torch_cuda_index"]
    assert lock["python"]["trainer"]["torch"] == rental.TORCH_VERSION
    # the comment there names the same builds: 12.6 (5.0-9.0), 13.0 and 13.2 (7.5-12.0)
    assert set(rental.TORCH_CUDA_BUILDS) == {"12.6", "13.0", "13.2"}
    assert (min(rental.TORCH_CUDA_BUILDS["12.6"]), max(rental.TORCH_CUDA_BUILDS["12.6"])) == (
        50,
        90,
    )
    assert (min(rental.TORCH_CUDA_BUILDS["13.0"]), max(rental.TORCH_CUDA_BUILDS["13.0"])) == (
        75,
        120,
    )


# --------------------------------------------------------------------------- names

WHEN = dt.datetime(2026, 12, 5, 10, 15, 2, tzinfo=dt.UTC)


@pytest.mark.parametrize(
    ("provider", "gpu", "name"),
    [
        ("RunPod", "NVIDIA RTX 6000 Ada Generation", "runpod-rtx-6000-ada-20261205t101502z"),
        ("Vast.ai", "NVIDIA H200 NVL", "vast-ai-h200-nvl-20261205t101502z"),
        ("Lambda", "NVIDIA GeForce RTX 5090", "lambda-rtx-5090-20261205t101502z"),
        ("", "NVIDIA H200", "unknown-h200-20261205t101502z"),
        ("a/b; rm -rf ~", "../../etc", "a-b-rm-rf-etc-20261205t101502z"),
    ],
)
def test_results_name(provider: str, gpu: str, name: str) -> None:
    assert results_name(provider, gpu, WHEN) == name
    assert rental.NAME_RE.match(name)


# --------------------------------------------------------------------------- fetch-model


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


HUB_FILES = {
    "config.json": b'{"model_type": "qwen3_5"}',
    "model.safetensors": b"\x00weights" * 100,
    "tokenizer.json": b'{"tokens": []}',
    "README.md": b"# a model\n",
    "images/logo.png": b"not selected by the patterns",
}
LFS = {"model.safetensors"}
SHA = "a" * 40


def hub_meta(files: dict[str, bytes] = HUB_FILES) -> dict[str, Any]:
    out = {}
    for rel, data in files.items():
        lfs = hashlib.sha256(data).hexdigest() if rel in LFS else None
        out[rel] = {"size": len(data), "blob_id": _blob(data), "lfs_sha256": lfs}
    return {"repo": "Qwen/Qwen3.5-2B", "sha": SHA, "files": out}


class FakeTools:
    """subprocess.run for the fetcher: the hub metadata script, `hf download`, the f16
    conversion and llama-quantize, each writing what the real tool would."""

    def __init__(self, served: dict[str, bytes] | None = None) -> None:
        self.served = dict(HUB_FILES if served is None else served)
        self.calls: list[str] = []

    def __call__(self, cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        if "-c" in cmd and cmd[cmd.index("-c") + 1] == rental.HUB_META_SCRIPT:
            self.calls.append("hub")
            assert kwargs["env"]["HF_HUB_OFFLINE"] == "0"
            return SimpleNamespace(returncode=0, stdout=json.dumps(hub_meta()), stderr="")
        if cmd[1:2] == ["download"]:
            self.calls.append("download")
            dest = Path(cmd[cmd.index("--local-dir") + 1])
            patterns = cmd[cmd.index("--include") + 1 :]
            for rel, data in self.served.items():
                if rental.matches(rel, patterns):
                    _write(dest / rel, data)
            _write(dest / ".cache" / "huggingface" / "download" / "x.metadata", b"hf's own")
            return SimpleNamespace(returncode=0)
        if cmd[1].endswith("convert_hf_to_gguf.py"):
            self.calls.append("convert")
            assert kwargs["env"]["HF_HUB_OFFLINE"] == "1"
            _write(Path(cmd[cmd.index("--outfile") + 1]), b"GGUF f16")
            return SimpleNamespace(returncode=0)
        if cmd[0].endswith("llama-quantize"):
            self.calls.append(f"quantize {cmd[3]}")
            _write(Path(cmd[2]), f"GGUF {cmd[3]}".encode())
            return SimpleNamespace(returncode=0)
        raise AssertionError(f"unexpected command {cmd}")


def _opts(tmp_path: Path, lock_text: str, **kw: Any) -> FetchOptions:
    lock = tmp_path / "fetch.lock"
    patterns = 'files = ["*.json", "*.safetensors", "README.md"]'
    lock.write_text(
        lock_text.replace('files = ["*.json", "*.safetensors"]', patterns), encoding="utf-8"
    )
    lines: list[str] = []
    defaults: dict[str, Any] = {
        "model": "qwen3.5-2b", "lock": lock, "pins": tmp_path / "state" / "pins.json",
        "models_dir": tmp_path / "models", "hf_cli": "/w/venv-convert/bin/hf",
        "hub_python": "/w/venv-convert/bin/python", "convert_python": "/w/venv-convert/bin/python",
        "llama_cpp_dir": Path("/w/llama.cpp"), "quantize": "/w/llama.cpp/build/bin/llama-quantize",
        "quants": ("Q8_0", "Q4_K_M"), "out": lines.append,
    }  # fmt: skip
    defaults.update(kw)
    return FetchOptions(**defaults)


def test_first_fetch_pins_main_against_the_hub(tmp_path: Path, lock_text: str) -> None:
    tools = FakeTools()
    record = Fetcher(_opts(tmp_path, lock_text), run=tools).fetch()
    assert tools.calls == ["hub", "download", "convert", "quantize Q8_0", "quantize Q4_K_M"]
    assert record["revision"] == SHA
    assert record["lock_revision"] == "main"
    assert "the hub's own hashes" in record["verified_against"]
    expected = {"config.json", "model.safetensors", "tokenizer.json", "README.md"}
    assert set(record["files"]) == expected  # the png is not selected; hf's .cache is skipped
    sha = hashlib.sha256(HUB_FILES["model.safetensors"]).hexdigest()
    assert record["files"]["model.safetensors"] == sha
    gguf = tmp_path / "models" / "gguf" / "qwen3.5-2b"
    assert sorted(p.name for p in gguf.iterdir()) == [
        "qwen3.5-2b-Q4_K_M.gguf",
        "qwen3.5-2b-Q8_0.gguf",
    ]  # the f16 file is gone, no .partial left
    assert set(record["gguf"]["sha256"]) == {"Q8_0", "Q4_K_M"}
    pins = json.loads((tmp_path / "state" / "pins.json").read_text(encoding="utf-8"))
    assert pins["models"]["qwen3.5-2b"]["revision"] == SHA

    # a re-run trusts nothing new: no hub call, no download, no rebuild
    tools2 = FakeTools()
    again = Fetcher(_opts(tmp_path, lock_text), run=tools2).fetch()
    assert tools2.calls == []
    assert again["files"] == record["files"]
    assert again["gguf"]["sha256"] == record["gguf"]["sha256"]


def test_a_changed_file_on_disk_stops_the_fetch(tmp_path: Path, lock_text: str) -> None:
    Fetcher(_opts(tmp_path, lock_text), run=FakeTools()).fetch()
    (tmp_path / "models" / "hf" / "qwen3.5-2b" / "config.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FetchError, match="never re-pin"):
        Fetcher(_opts(tmp_path, lock_text), run=FakeTools()).fetch()


def test_a_download_that_differs_from_the_hub_is_not_pinned(tmp_path: Path, lock_text: str) -> None:
    served = dict(HUB_FILES, **{"model.safetensors": b"swapped in transit"})
    with pytest.raises(FetchError, match="does not match the hub's own hashes"):
        Fetcher(_opts(tmp_path, lock_text), run=FakeTools(served)).fetch()
    assert not (tmp_path / "state" / "pins.json").exists()


def test_a_missing_file_is_downloaded_again(tmp_path: Path, lock_text: str) -> None:
    Fetcher(_opts(tmp_path, lock_text), run=FakeTools()).fetch()
    (tmp_path / "models" / "hf" / "qwen3.5-2b" / "tokenizer.json").unlink()
    tools = FakeTools()
    Fetcher(_opts(tmp_path, lock_text), run=tools).fetch()
    assert tools.calls == ["download"]  # checked against pins.json, no hub call


def test_a_lock_that_is_pinned_already_is_followed(tmp_path: Path, lock_text: str) -> None:
    files = {k: v for k, v in HUB_FILES.items() if k != "images/logo.png"}
    table = "\n".join(f'"{k}" = "{hashlib.sha256(v).hexdigest()}"' for k, v in files.items())
    text = lock_text.replace('revision = "main"', f'revision = "{"b" * 40}"').replace(
        '[models."qwen3.5-2b".sha256]\n', f'[models."qwen3.5-2b".sha256]\n{table}\n'
    )
    tools = FakeTools()
    record = Fetcher(_opts(tmp_path, text), run=tools).fetch()
    assert "hub" not in tools.calls
    assert record["revision"] == "b" * 40
    assert record["verified_against"] == "infra/versions.lock"


def test_dry_run_prints_and_writes_nothing(tmp_path: Path, lock_text: str) -> None:
    lines: list[str] = []
    Fetcher(_opts(tmp_path, lock_text, dry_run=True, out=lines.append), run=FakeTools()).fetch()
    text = "\n".join(lines)
    assert "<hub metadata script>" in text
    assert "hf download Qwen/Qwen3.5-2B" in text
    assert "convert_hf_to_gguf.py" in text
    assert "--outtype f16" in text
    assert "llama-quantize" in text
    assert "Q4_K_M" in text
    assert not (tmp_path / "models").exists()
    assert not (tmp_path / "state").exists()


# --------------------------------------------------------------------------- the lock


def _pins(files: dict[str, str]) -> dict[str, Any]:
    return {"models": {"qwen3.5-2b": {"revision": SHA, "files": files}}}


def test_lock_with_pins_fills_revision_and_hashes(lock_text: str) -> None:
    new = lock_with_pins(lock_text, _pins({"config.json": "1" * 64, "model.safetensors": "2" * 64}))
    lock = tomllib.loads(new)
    model = lock["models"]["qwen3.5-2b"]
    assert model["revision"] == SHA
    assert model["sha256"] == {"config.json": "1" * 64, "model.safetensors": "2" * 64}
    assert "# recorded by infra/rental/run-test.sh" in new
    # everything else is unchanged
    old = tomllib.loads(lock_text)
    old["models"]["qwen3.5-2b"].update(revision=SHA, sha256=model["sha256"])
    assert lock == old


def test_lock_with_pins_leaves_pinned_models_alone(lock_text: str) -> None:
    pinned = lock_text.replace('revision = "main"', f'revision = "{"c" * 40}"')
    assert lock_with_pins(pinned, _pins({"config.json": "1" * 64})) == pinned


def test_lock_with_pins_on_the_real_lock(repo: Path) -> None:
    text = (repo / "infra" / "versions.lock").read_text(encoding="utf-8")
    pins = {
        "models": {
            "qwen3.5-9b": {"revision": SHA, "files": {"config.json": "1" * 64}},
            "unknown-model": {"revision": SHA, "files": {"x": "2" * 64}},
        }
    }
    new = lock_with_pins(text, pins)
    lock = tomllib.loads(new)
    assert lock["models"]["qwen3.5-9b"]["revision"] == SHA
    assert (
        lock["models"]["qwen3.5-2b"]["revision"]
        == tomllib.loads(text)["models"]["qwen3.5-2b"]["revision"]
    )
    changed = [
        line for line in new.splitlines() if line not in set(text.splitlines())
    ]  # the revision, the note and one hash
    assert len(changed) == 3


# --------------------------------------------------------------------------- state files


def test_read_env_reads_what_bash_wrote(tmp_path: Path) -> None:
    path = tmp_path / "state.env"
    values = {"GPU_NAME": "NVIDIA RTX 6000 Ada Generation", "OPTIONS": "--price 0.74 --only x",
              "TORCH_REASON": "driver 580 (R580 or newer): it's fine", "EMPTY": ""}  # fmt: skip
    script = "".join(f"printf '%s=%q\\n' {k} {shlex.quote(v)}\n" for k, v in values.items())
    path.write_text(subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                                   check=True).stdout, encoding="utf-8")  # fmt: skip
    assert read_env(path) == values


def test_read_phases_keeps_the_last_status(tmp_path: Path) -> None:
    path = tmp_path / "phases.tsv"
    path.write_text(
        "tools\trunning\t100\t\t\n"
        "tools\tfailed\t100\t160\t\n"
        "torch\tdone\t170\t171\t\n"
        "tools\trunning\t200\t\t\n"
        "tools\tdone\t200\t290\tunsloth imports\n",
        encoding="utf-8",
    )
    phases = read_phases(path)
    assert [p["phase"] for p in phases] == ["torch", "tools"]
    tools = phases[1]
    assert (tools["status"], tools["seconds"], tools["note"]) == ("done", 90.0, "unsloth imports")


# --------------------------------------------------------------------------- pack


def _capacity(capacity_doc: dict[str, Any], model: str, night: bool) -> dict[str, Any]:
    doc = copy.deepcopy(capacity_doc)
    entry = doc.pop("qwen3.5-2b")
    doc.pop("qwen3.5-4b")
    entry["train"]["seq4096"] = {"peak_vram_mib": 40000, "step_time_s": 40.0, "ok": True,
                                 "tokens_per_s": 1638.4}  # fmt: skip
    entry["train"]["seq8192"] = {"peak_vram_mib": None, "step_time_s": None, "ok": False,
                                 "error": "out of memory"}  # fmt: skip
    entry["train"]["seq2048"]["tokens_per_s"] = 1715.6
    entry["train"]["backend"] = "unsloth"
    entry["train"]["linear_attention"] = {"present": True, "fast_path": "partial", "chunk": "fla"}
    entry["train_variants"] = {
        "peft": {"backend": "peft", "seq1024": {"peak_vram_mib": 8000, "step_time_s": 15.0,
                 "ok": True}, "step_time_ratio_vs_train": {"seq2048": 1.53}},
        "unsloth-torch-linear-attn": {"backend": "unsloth", "skipped": "no time"},
    }  # fmt: skip
    entry["gate"] = {
        "np4": {"slots": 4, "requests": 32, "requests_per_s": 2.5, "gen_tokens_per_s": 120.0,
                "latency_ms_p50": 1500.0, "latency_ms_p95": 1900.0},
        "np16": {"slots": 16, "requests": 128, "requests_per_s": 6.0, "gen_tokens_per_s": 288.0,
                 "latency_ms_p50": 2500.0, "latency_ms_p95": 3100.0},
    }  # fmt: skip
    from selflearning.cli.bench_cmd import night_estimate

    entry["night_estimate"] = night_estimate(entry)
    doc[model] = entry
    doc["tier"] = "g24"
    if not night:
        doc["night_responder"] = None
    doc["gpu"] = {"power_limit_w": 300.0, "temp_c_at_85pct_power": None, "name": "NVIDIA RTX 6000",
                  "memory_used_mib_max_nvidia_smi": 41000.0 if night else 45000.0}  # fmt: skip
    return doc


def _state_env(values: dict[str, str]) -> str:
    return "".join(f"{k}={shlex.quote(v)}\n" for k, v in values.items())


@pytest.fixture
def work(tmp_path: Path, capacity_doc: dict[str, Any]) -> Path:
    w = tmp_path / "work"
    (w / "state").mkdir(parents=True)
    (w / "state" / "state.env").write_text(
        _state_env({"PROVIDER": "RunPod", "PRICE": "0.74", "STARTED_AT": "1796401200",
                    "GPU_NAME": "NVIDIA RTX 6000 Ada Generation", "GPU_MIB": "49140",
                    "GPU_CC": "8.9", "GPU_DRIVER": "580.95.05", "GPU_CUDA": "13.0",
                    "TORCH_TAG": "cu130", "FLA_CORE": "0.6.1",
                    "LLAMA_TAG": "b12973 (59b716523f1b)"}),
        encoding="utf-8",
    )  # fmt: skip
    (w / "state" / "phases.tsv").write_text(
        "preflight\tdone\t1796401200\t1796401260\t\n"
        "trainer-env\tdone\t1796401300\t1796401900\tunsloth imports\n"
        "bench:qwen3.5-4b\tfailed\t1796402000\t1796402100\t\n",
        encoding="utf-8",
    )
    (w / "state" / "pins.json").write_text(json.dumps(_pins({"config.json": "1" * 64})), "utf-8")
    cap = w / "capacity"
    cap.mkdir()
    (cap / "qwen3.5-2b.yaml").write_text(
        yaml.safe_dump(_capacity(capacity_doc, "qwen3.5-2b", night=True)), "utf-8"
    )
    (cap / "qwen3.5-4b.yaml").write_text(
        yaml.safe_dump(_capacity(capacity_doc, "qwen3.5-4b", night=False)), "utf-8"
    )
    smoke = w / "run" / "smoke"
    _write(smoke / "qwen3.5-2b" / "report.json", json.dumps({"passed": True, "phases": {
        "train": {"resolved": {"backend": "unsloth"}}}}).encode())  # fmt: skip
    _write(smoke / "qwen3.5-4b" / "report.json", json.dumps({"passed": False}).encode())
    _write(smoke / "qwen3.5-4b-peft" / "report.json", json.dumps({"passed": True}).encode())
    bench = w / "run" / "bench-qwen3.5-2b" / "bench" / "20261205T101502Z" / "qwen3.5-2b"
    _write(bench / "train.json", b'{"phase": "train"}')
    _write(bench / "bench-adapter" / "adapter_model.safetensors", b"weights")
    _write(bench / "bench-adapter.f16.gguf", b"GGUF")
    _write(bench / "api-key", b"secret")
    _write(bench / "llama-server.log", b"server log\n")
    _write(w / "logs" / "run-test.log", b"x" * (rental.LOG_LIMIT + 4096))
    _write(w / "system" / "nvidia-smi-q.txt",
           b"    Serial Number                 : 1652322081234\n"
           b"    GPU UUID                      : GPU-12345678-abcd\n"
           b"    Product Name                  : NVIDIA RTX 6000 Ada Generation\n")  # fmt: skip
    return w


def test_pack_builds_the_results_and_the_tarball(
    work: Path, tmp_path: Path, lock_text: str, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_repo = tmp_path / "repo"
    _write(fake_repo / "infra" / "versions.lock", lock_text.encode())
    name = "runpod-rtx-6000-ada-20261205t101502z"
    code = rental.main(["pack", "--work", str(work), "--results-root", str(work / "results"),
                        "--name", name, "--repo", str(fake_repo),
                        "--models", "qwen3.5-2b,qwen3.5-4b",
                        "--pins", str(work / "state" / "pins.json")])  # fmt: skip
    assert code == 0, capsys.readouterr().err
    dest = work / "results" / name
    capacity = load_capacity(dest / "capacity.yaml")
    assert sorted(capacity.models) == ["qwen3.5-2b", "qwen3.5-4b"]
    assert capacity.rental is not None
    assert capacity.rental["provider"] == "RunPod"
    assert capacity.rental["price_usd_per_hour"] == 0.74
    assert capacity.night_responder is not None  # from the 2B run
    assert capacity.gpu.model_extra["memory_used_mib_max_nvidia_smi"] == 45000.0  # the maximum
    assert (dest / "capacity.yaml").read_text(encoding="utf-8").startswith("# A TEST RENTAL")
    assert (dest / "smoke" / "qwen3.5-4b-peft.json").is_file()
    assert (dest / "raw" / "bench-qwen3.5-2b").is_dir()
    assert (dest / "pins" / "models.json").is_file()
    diff = (dest / "pins" / "versions.lock.diff").read_text(encoding="utf-8")
    assert f'+revision = "{SHA}"' in diff
    nvsmi = (dest / "system" / "nvidia-smi-q.txt").read_text(encoding="utf-8")
    assert "1652322081234" not in nvsmi
    assert "GPU-12345678" not in nvsmi
    assert "Product Name" in nvsmi
    log = (dest / "logs" / "run-test.log").stat().st_size
    assert log < rental.LOG_LIMIT + 200  # capped, with a note
    rental_json = json.loads((dest / "rental.json").read_text(encoding="utf-8"))
    assert rental_json["phases"][0]["phase"] == "preflight"

    summary = (dest / "summary.md").read_text(encoding="utf-8")
    assert "# Test rental: NVIDIA RTX 6000 Ada Generation at RunPod" in summary
    assert (
        "| LoRA smoke test | PASSED (unsloth) | PASSED with plain PEFT only (Unsloth failed) |"
        in summary
    )
    assert "| Peak VRAM, seq 8192 (GiB) | OOM | OOM |" in summary
    assert "| Plain PEFT step time vs Unsloth, seq 2048 | 1.53x | 1.53x |" in summary
    assert "| Gate (requests/s) | 2.5 at -np 4, 6.0 at -np 16 |" in summary
    assert "partly: fla only" in summary
    assert "## A learning night with qwen3.5-4b on this GPU (an estimate)" in summary
    assert "Renting this GPU each night for the training only (option B" in summary
    assert "prepared image" not in summary  # the load time was not measured in this fixture
    assert "a lower bound on the nightly cost" in summary
    # the start-up is built from this run's measured phases: the trainer environment (600 s)
    assert "installing the trainer environment 10.0 min" in summary
    assert "a year (365 nights" in summary
    assert "Billing:" in summary
    assert "bench:qwen3.5-4b: failed" in summary  # the problems list

    tarball = work / "results" / f"{name}.tar.gz"
    with tarfile.open(tarball) as tar:
        names = tar.getnames()
    assert f"{name}/summary.md" in names
    leaked = [n for n in names if n.endswith((".gguf", ".safetensors")) or "api-key" in n]
    assert not leaked
    out = capsys.readouterr().out
    assert "tarball:" in out


def test_pack_without_measurements_still_says_what_happened(work: Path, tmp_path: Path) -> None:
    for path in (work / "capacity").iterdir():
        path.unlink()
    code = rental.main(["pack", "--work", str(work), "--results-root", str(work / "results"),
                        "--name", "x-y-z", "--repo", str(tmp_path),
                        "--models", "qwen3.5-9b"])  # fmt: skip
    assert code == 0
    summary = (work / "results" / "x-y-z" / "summary.md").read_text(encoding="utf-8")
    assert "No model was measured" in summary
    assert not (work / "results" / "x-y-z" / "capacity.yaml").exists()


def test_pack_refuses_a_bad_name(work: Path) -> None:
    assert rental.main(["pack", "--work", str(work), "--results-root", str(work / "r"),
                        "--name", "../evil", "--repo", ".", "--models", "x"]) == 1  # fmt: skip


def test_summary_ratios_are_chosen_by_role() -> None:
    """After an Unsloth failure the measured run is PEFT: the torch-fallback comparison
    (peft-torch-linear-attn) must not show up as 'plain PEFT vs Unsloth'."""
    fell_back = {
        "train": {"backend": "peft", "backend_fallback": "Unsloth failed this train bench"},
        "train_variants": {
            "unsloth": {"backend": "unsloth", "skipped": "Unsloth already failed this model"},
            "peft-torch-linear-attn": {
                "backend": "peft",
                "step_time_ratio_vs_train": {"seq2048": 6.4},
            },
        },
    }
    assert rental.backend_ratio(fell_back) == "none: Unsloth failed"
    assert rental.fallback_ratio(fell_back) == "6.40x"
    assert rental.batch_ratio(fell_back) == "-"
    table = "\n".join(rental.model_table({"m": fell_back}, ["m"], {}))
    assert "| Plain PEFT step time vs Unsloth, seq 2048 | none: Unsloth failed |" in table
    assert "| Torch fallback vs fast path, seq 2048 | 6.40x |" in table

    unsloth = {
        "train": {"backend": "unsloth"},
        "train_variants": {
            "peft": {"backend": "peft", "step_time_ratio_vs_train": {"seq2048": 1.53}},
            "unsloth-torch-linear-attn": {"backend": "unsloth", "error": "OutOfMemoryError"},
            "unsloth-batch4-no-checkpointing": {
                "backend": "unsloth",
                "step_time_ratio_vs_train": {"seq2048": 0.62},
            },
        },
    }
    assert rental.backend_ratio(unsloth) == "1.53x"
    assert rental.fallback_ratio(unsloth) == "failed"
    assert rental.batch_ratio(unsloth) == "0.62x (4 rows)"
    # measured with plain PEFT on purpose: the Unsloth run's ratio is turned around
    peft = {
        "train": {"backend": "peft"},
        "train_variants": {
            "unsloth": {"backend": "unsloth", "step_time_ratio_vs_train": {"seq2048": 0.5}}
        },
    }
    assert rental.backend_ratio(peft) == "2.00x"
    assert rental.backend_ratio({"train": {"backend": "unsloth"}}) == "-"  # not requested


def _night_capacity() -> dict[str, Any]:
    from selflearning.cli.bench_cmd import night_estimate

    entry: dict[str, Any] = {
        "train": {
            "seq1024": {"ok": True, "step_time_s": 4.0, "tokens_per_s": 4096.0},
            "seq2048": {"ok": True, "step_time_s": 8.192, "tokens_per_s": 4000.0},
            "load_s": 30.0,
        },
        "train_variants": {
            "unsloth-batch4-no-checkpointing": {
                "backend": "unsloth",
                "seq2048": {"ok": True, "step_time_s": 4.096, "tokens_per_s": 8000.0},
            }
        },
        "gate": {"np16": {"slots": 16, "requests_per_s": 5.0}},
        "convert_s": 30.0,
        "restart_s": 15.0,
    }
    entry["night_estimate"] = night_estimate(entry, tokens=(600_000, 3_000_000), seq=2048)
    return {"qwen3.5-9b": entry}


NIGHT_PHASES = [
    {"phase": "trainer-env", "status": "done", "seconds": 540.0},
    {"phase": "fast-path", "status": "done", "seconds": 660.0},
    {"phase": "bench:qwen3.5-9b", "status": "done", "seconds": 4000.0},
]
NIGHT_RENTAL = {"model_downloads": {"qwen3.5-9b": {"download_s": 210.0, "bytes": 19.3e9}}}


def test_option_b_costs_add_the_start_up_to_the_training() -> None:
    capacity = _night_capacity()
    lines = rental.night_section(capacity, ["qwen3.5-9b"], 4.0, NIGHT_PHASES, NIGHT_RENTAL)
    text = "\n".join(lines)
    # training: 1.2-12.5 min (batched setup at 0.6M tokens .. nightly setup at 3.0M)
    assert "- Training: 1.2-12.5 min a night." in text
    assert ": 2.5 or 12.5 min (4000 tokens/s measured)" in text  # the nightly setup
    assert ": 1.2 or 6.2 min (8000 tokens/s measured)" in text  # the batched setup
    # start-up 9 + 11 + 3.5 + 0.5 = 24 min, from the measured phases, download and load
    assert (
        "as measured here: 24 min (installing the trainer environment 9.0 min, installing the "
        "fast-path kernels (causal-conv1d is compiled) 11.0 min, downloading the base model "
        "(19 GB) 3.5 min, loading it 0.5 min)" in text
    )
    # $4/h: training alone $0.08-0.83 (a lower bound); with the start-up
    # (1.2 + 24) / 60 * 4 = $1.68 .. (12.5 + 24) / 60 * 4 = $2.43 a night
    assert "the training alone is $0.08-0.83 a night, a lower bound on the nightly cost" in text
    assert "with the start-up $1.68-2.43 a night, about $613-888 a year (365 nights" in text
    assert rental.PLAN_B_PER_YEAR in text
    # a prepared image and a persistent volume: only the load is left
    assert "about the load (0.5 min): $0.11-0.87 a night" in text
    assert "a one-hour minimum would make every night cost at least $4.00" in text
    assert "check how the provider rounds" in text  # no provider given


@pytest.mark.parametrize(
    ("provider", "words"),
    [
        ("RunPod", "RunPod bills a running Pod per second"),
        ("Vast.ai", "Vast.ai bills a running instance per second"),
        ("Lambda", "Lambda bills on-demand instances in one-minute increments"),
        ("Jarvislabs", "check how the provider rounds"),
    ],
)
def test_option_b_names_the_provider_s_billing(provider: str, words: str) -> None:
    rental_info = {**NIGHT_RENTAL, "provider": provider}
    text = "\n".join(
        rental.night_section(_night_capacity(), ["qwen3.5-9b"], 4.0, NIGHT_PHASES, rental_info)
    )
    billing = next(line for line in text.splitlines() if line.startswith("- Billing: "))
    assert words in billing


def test_option_b_without_a_price_or_start_up() -> None:
    capacity = _night_capacity()
    capacity["qwen3.5-9b"]["train"].pop("load_s")
    text = "\n".join(rental.night_section(capacity, ["qwen3.5-9b"], None, [], {}))
    assert "Start-up of a fresh machine each night: not measured in this run." in text
    assert "$" not in text  # no price, no dollars
    assert "- Training: 1.2-12.5 min a night." in text


def test_machine_line_shows_the_container_limits() -> None:
    limited = {"cpu_threads": 16.0, "ram_gib": 125.0, "cpu_threads_host": 128.0,
               "ram_gib_host": 1007.0}  # fmt: skip
    line = rental.machine_resources(limited)
    assert line == (
        "16 CPU threads (the container's limit; the host shows 128), "
        "125 GiB RAM (the container's limit; the host shows 1007)"
    )
    plain = {"cpu_threads": 32.0, "ram_gib": 250.0, "cpu_threads_host": 32.0, "ram_gib_host": 250.0}
    assert rental.machine_resources(plain) == "32 CPU threads, 250 GiB RAM"
    assert rental.machine_resources({}) == "- CPU threads, - GiB RAM"


def test_gate_cells_show_failures() -> None:
    entry = {"gate": {"np16": {"slots": 16, "error": "did not start"},
                      "np4": {"slots": 4, "requests_per_s": 2.5}}}  # fmt: skip
    assert rental._gates(entry) == "2.5 at -np 4, failed at -np 16"


def test_merge_capacity_rejects_two_llama_builds(capacity_doc: dict[str, Any]) -> None:
    a = _capacity(capacity_doc, "qwen3.5-2b", night=True)
    b = _capacity(capacity_doc, "qwen3.5-4b", night=False)
    b["llama_cpp_commit"] = "deadbee"
    with pytest.raises(ValueError, match=r"different llama\.cpp commits"):
        merge_capacity([a, b], {})
    b["llama_cpp_commit"] = a["llama_cpp_commit"]
    merged = merge_capacity([b, a], {"provider": "x"})
    assert merged["night_responder"] == a["night_responder"]  # the run that measured it


def test_packable_whitelist() -> None:
    for ok in ("train.json", "capacity.yaml", "run-test.log", "summary.md", "x.diff"):
        assert rental.packable(Path(ok))
    for bad in ("model.gguf", "adapter_model.safetensors", "api-key", "x.key", "w.bin",
                "token.json", "secret.txt"):  # fmt: skip
        assert not rental.packable(Path(bad))


def test_hub_meta_script_against_a_fake_hub(tmp_path: Path) -> None:
    """The script fetch-model runs with the converter venv's huggingface_hub: the commit
    "main" resolves to, and per file its size, git blob id and LFS sha256."""
    pkg = tmp_path / "huggingface_hub"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("from .hf_api import HfApi\n", encoding="utf-8")
    (pkg / "hf_api.py").write_text(
        "from types import SimpleNamespace\n"
        "class RepoFile(SimpleNamespace):\n    pass\n"
        "class RepoFolder(SimpleNamespace):\n    pass\n"
        "class HfApi:\n"
        "    def model_info(self, repo, revision):\n"
        "        assert (repo, revision) == ('Qwen/Qwen3.5-2B', 'main')\n"
        "        return SimpleNamespace(sha='" + SHA + "')\n"
        "    def list_repo_tree(self, repo, revision, recursive):\n"
        "        assert revision == '" + SHA + "' and recursive\n"
        "        return [RepoFolder(path='x'),\n"
        "                RepoFile(path='config.json', size=10, blob_id='b1', lfs=None),\n"
        "                RepoFile(path='model.safetensors', size=99, blob_id='b2',\n"
        "                         lfs=SimpleNamespace(sha256='" + "e" * 64 + "'))]\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, "-c", rental.HUB_META_SCRIPT, "Qwen/Qwen3.5-2B", "main"],
        capture_output=True, text=True, check=False, env={"PYTHONPATH": str(tmp_path)},
    )  # fmt: skip
    assert proc.returncode == 0, proc.stderr
    meta = json.loads(proc.stdout)
    assert meta["sha"] == SHA
    assert meta["files"] == {
        "config.json": {"size": 10, "blob_id": "b1", "lfs_sha256": None},
        "model.safetensors": {"size": 99, "blob_id": "b2", "lfs_sha256": "e" * 64},
    }
