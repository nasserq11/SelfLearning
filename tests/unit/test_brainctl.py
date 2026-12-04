"""brainctl: versions, selftest, dry runs, and the pins it relies on."""

from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from selflearning.cli import brainctl
from selflearning.cli.versions import format_lock, image_ref, llama_pin, load_lock, python_pins

PINNED_COMMIT = "59b716523f1ba73be12a9f0f51eb4c072b7fa523"
IMAGE_FLAGS = [
    "--trainer-image", "t:1", "--trainer-peft-image", "t:1-peft",
    "--llama-image", "l:cuda", "--llama-cpu-image", "l:cpu",
]  # fmt: skip


def test_versions_prints_the_lock(lock_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert brainctl.main(["versions", "--lock", str(lock_file)]) == 0
    out = capsys.readouterr().out
    assert f"llama.cpp: b12973 {PINNED_COMMIT}" in out
    assert "torch==2.14.1" in out
    assert re.search(r"\n  trainer_peft +selflearning/trainer:2026\.11\.13-peft\n", out)
    assert "docker.io/nvidia/cuda:12.8.1-runtime-ubuntu24.04 (digest not pinned yet)" in out
    assert "Qwen/Qwen3.5-2B@main (revision not pinned yet); sha256 recorded: 0 file(s)" in out
    assert "(sha256 not recorded yet)" in out
    assert "[schema]" not in out


def test_versions_json_and_raw(lock_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert brainctl.main(["versions", "--lock", str(lock_file), "--json"]) == 0
    assert f'"commit": "{PINNED_COMMIT}"' in capsys.readouterr().out
    assert brainctl.main(["versions", "--lock", str(lock_file), "--raw"]) == 0
    assert capsys.readouterr().out == lock_file.read_text(encoding="utf-8")


def test_versions_missing_lock(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert brainctl.main(["versions", "--lock", str(tmp_path / "nope.lock")]) == 1
    assert "does not exist" in capsys.readouterr().err


def test_lock_helpers(lock_file: Path) -> None:
    lock = load_lock(lock_file)
    assert llama_pin(lock) == ("b12973", PINNED_COMMIT)
    assert python_pins(lock)["transformers"] == "5.17.0"
    assert image_ref(lock, "cuda-runtime") == "12.8.1-runtime-ubuntu24.04"
    lock["images"]["cuda-runtime"]["digest"] = "sha256:abc"
    assert image_ref(lock, "cuda-runtime") == "12.8.1-runtime-ubuntu24.04@sha256:abc"
    assert image_ref(lock, "missing") is None
    assert "Qwen/Qwen3.5-2B@main" in format_lock(lock, lock_file)


def test_selftest_is_a_stub(capsys: pytest.CaptureFixture[str]) -> None:
    assert brainctl.main(["selftest"]) == brainctl.EXIT_NOT_YET
    assert "M1" in capsys.readouterr().err


def test_dry_run_smoke_test_in_docker(capsys: pytest.CaptureFixture[str]) -> None:
    code = brainctl.main(
        ["--dry-run", "smoke-test", "--runner", "docker", *IMAGE_FLAGS, "--model", "qwen3.5-4b",
         "--run-dir", "/srv/selflearning/run", "--workdir", "/srv/selflearning/run/smoke/x"]
    )  # fmt: skip
    out = capsys.readouterr().out
    assert code == 0
    commands = [line[2:] for line in out.splitlines() if line.startswith("$ ")]
    assert len(commands) == 4  # train, convert, server, check
    train, convert, server, check = commands
    assert train.startswith("docker run --rm --network none")
    assert "--gpus all" in train
    assert " t:1 smoke " in train
    assert "--base-hf /srv/selflearning/models/hf/qwen3.5-4b" in train
    if (Path(__file__).resolve().parents[2] / "infra" / "versions.lock").is_file():
        assert f"--expected-llama-commit {PINNED_COMMIT}" in train
    assert " l:cpu python3 -m trainer smoke --phase convert" in convert
    assert "--llama-cpp-dir /opt/llama.cpp" in convert
    assert server.startswith("docker run -d --name sl-smoke-qwen3.5-4b-")
    assert " l:cuda llama-server " in server
    assert "-p 127.0.0.1:" in server
    assert "--lora-init-without-apply" in server
    assert "-m trainer smoke --phase check" in check
    assert "--adapter-path-in-server" in check
    assert not Path("/srv/selflearning/run/smoke/x").exists()  # a dry run writes nothing


def test_dry_run_bench_in_docker(capsys: pytest.CaptureFixture[str]) -> None:
    code = brainctl.main(
        [
            "--dry-run",
            "bench",
            "--runner",
            "docker",
            *IMAGE_FLAGS,
            "--tier",
            "g12",
            "--run-dir",
            "/srv/selflearning/run",
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    commands = [line[2:] for line in out.splitlines() if line.startswith("$ ")]
    # per model: train, convert, server, serve client, gate client (-np 4, the same
    # server), restarted server; then, per night candidate (0.8B and 2B Q4_K_M), a CPU
    # server and its client
    assert len(commands) == 2 * 6 + 2 * 2
    assert sum("--phase train" in c for c in commands) == 2
    gates = [c for c in commands if "--phase gate" in c]
    assert len(gates) == 2
    assert all("--concurrency 4 --requests 32" in c for c in gates)
    assert any("qwen3.5-4b-Q8_0.gguf" in c and "-c 32768 -np 4" in c for c in commands)
    assert any("--flash-attn on --cache-type-k q8_0 --cache-type-v q8_0" in c for c in commands)
    assert any("qwen3.5-2b-Q4_K_M.gguf" in c for c in commands)
    night = [c for c in commands if "qwen3.5-0.8b-Q4_K_M.gguf" in c]
    assert night
    assert " l:cpu llama-server " in night[0]
    assert "--gpus" not in night[0]


def test_unknown_runner_input_is_an_error(capsys: pytest.CaptureFixture[str]) -> None:
    code = brainctl.main(["smoke-test", "--runner", "local", "--base-hf", "/nonexistent/model"])
    assert code == 1
    assert "config.json" in capsys.readouterr().err


# --------------------------------------------------------------------------- pins


def _pyproject(repo: Path) -> dict:
    return tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8"))


def test_trainer_group_matches_versions_lock(repo: Path) -> None:
    lock_path = repo / "infra" / "versions.lock"
    if not lock_path.is_file():
        pytest.skip("infra/versions.lock is written by the infra part")
    lock = load_lock(lock_path)
    group = {}
    for spec in _pyproject(repo)["dependency-groups"]["trainer"]:
        if "==" in spec:
            name, version = spec.split("==")
            group[name.strip()] = version.strip()
    pins = python_pins(lock, "trainer")
    shared = sorted(set(group) & set(pins))
    assert {"torch", "transformers", "peft", "trl", "datasets", "accelerate"} <= set(shared)
    assert {k: group[k] for k in shared} == {k: pins[k] for k in shared}
    images = lock.get("python", {}).get("images", {})
    if "safetensors" in images:
        assert group["safetensors"] == images["safetensors"]


def test_uv_lock_resolves_the_pins(repo: Path) -> None:
    lock = tomllib.loads((repo / "uv.lock").read_text(encoding="utf-8"))
    versions = {p["name"]: p["version"] for p in lock["package"]}
    for spec in _pyproject(repo)["dependency-groups"]["trainer"]:
        if "==" in spec:
            name, version = spec.split("==")
            assert versions[name.strip()] == version.strip(), name


def test_region_package_has_no_torch(repo: Path) -> None:
    deps = " ".join(_pyproject(repo)["project"]["dependencies"]).lower()
    assert "torch" not in deps
    assert "transformers" not in deps
    code = (
        "import sys\n"
        "import selflearning.cli.brainctl, selflearning.cli.smoke_cmd, selflearning.cli.bench_cmd\n"
        "import trainer.llama, trainer.smoke, trainer.bench, trainer.gpu\n"
        "import trainer.data, trainer.genome, trainer.convert, trainer.lora_fuse\n"
        "import trainer.report, trainer.tiny, trainer.spm_convert, trainer.fastpath\n"
        "import selflearning.cli.rental\n"
        "heavy = ('torch', 'transformers', 'peft', 'trl', 'datasets')\n"
        "heavy = [m for m in heavy if m in sys.modules]\n"
        "assert not heavy, heavy\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=repo, capture_output=True, text=True, check=False
    )
    assert proc.returncode == 0, proc.stderr


def test_night_candidates_parse() -> None:
    assert brainctl._night_candidates("qwen3.5-0.8b:Q4_K_M, qwen3.5-2b:Q4_K_M") == (
        ("qwen3.5-0.8b", "Q4_K_M"),
        ("qwen3.5-2b", "Q4_K_M"),
    )
    for bad in ("qwen3.5-0.8b", "a:b,", ":Q4_K_M"):
        with pytest.raises(ValueError, match="model:quant"):
            brainctl._night_candidates(bad)
