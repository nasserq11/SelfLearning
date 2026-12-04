"""Runner command construction: LocalRunner (cloud) and DockerRunner (the brain VM)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from selflearning.cli.runners import DockerRunner, Images, LocalRunner, Mount
from selflearning.cli.versions import load_lock
from trainer.llama import ServerSpec

MODELS = Path("/srv/selflearning/models")
WORK = Path("/srv/selflearning/run/smoke/qwen3.5-2b-20261204T050000Z")
IMAGES = Images(
    trainer="selflearning/trainer:2026.11.13",
    trainer_peft="selflearning/trainer:2026.11.13-peft",
    llama_cuda="selflearning/llama-cpp:b12973-cuda",
    llama_cpu="selflearning/llama-cpp:b12973-cpu",
)
MOUNTS = [Mount(MODELS), Mount(WORK, read_only=False)]


@pytest.fixture
def docker(repo: Path) -> DockerRunner:
    return DockerRunner(repo, images=IMAGES, user="1000:1000", out=lambda _: None)


@pytest.fixture
def local(repo: Path) -> LocalRunner:
    return LocalRunner(
        repo, python="/venv/bin/python", llama_bin_dir=Path("/opt/llama/bin"), out=lambda _: None
    )


def server_spec() -> ServerSpec:
    return ServerSpec(
        model=str(MODELS / "gguf/qwen3.5-2b/qwen3.5-2b-Q8_0.gguf"),
        api_key_file=str(WORK / "api-key"),
        loras=[str(WORK / "adapter.f16.gguf")],
        port=41234,
        ctx=1024,
        parallel=1,
        gpu_layers=999,
    )


def flag_values(cmd: list[str], flag: str) -> list[str]:
    return [cmd[i + 1] for i, item in enumerate(cmd) if item == flag]


# --------------------------------------------------------------------------- local


def test_local_jobs_run_python_m_trainer(local: LocalRunner, repo: Path) -> None:
    cmd = local.job_command("train", ["smoke", "--phase", "train"], mounts=MOUNTS, workdir=WORK)
    assert cmd == ["/venv/bin/python", "-m", "trainer", "smoke", "--phase", "train"]
    assert local.job_env()["PYTHONPATH"].split(":")[0] == str(repo)


def test_local_convert_python(repo: Path) -> None:
    runner = LocalRunner(repo, python="/venv/bin/python", convert_python="/convert/bin/python")
    assert (
        runner.job_command("convert", ["smoke"], mounts=MOUNTS, workdir=WORK)[0]
        == "/convert/bin/python"
    )
    assert (
        runner.job_command("train", ["smoke"], mounts=MOUNTS, workdir=WORK)[0] == "/venv/bin/python"
    )


def test_local_host_checks_use_this_python(local: LocalRunner) -> None:
    assert local.host_command(["smoke", "--phase", "check"])[:3] == [
        sys.executable,
        "-m",
        "trainer",
    ]


def test_local_server_command(local: LocalRunner) -> None:
    cmd = local.server_command(server_spec(), gpu=False, mounts=MOUNTS, name="x")
    assert cmd[0] == "/opt/llama/bin/llama-server"
    assert flag_values(cmd, "--host") == ["127.0.0.1"]
    assert "--lora-init-without-apply" in cmd
    assert flag_values(cmd, "--api-key-file") == [str(WORK / "api-key")]


def test_local_rejects_unknown_job(local: LocalRunner) -> None:
    with pytest.raises(ValueError, match="unknown job"):
        local.job_command("serve", [], mounts=MOUNTS, workdir=WORK)


def test_dry_run_prints_and_runs_nothing(repo: Path) -> None:
    lines: list[str] = []
    runner = LocalRunner(repo, python="/does/not/exist/python", dry_run=True, out=lines.append)
    assert runner.run_job("train", ["smoke"], mounts=MOUNTS, workdir=WORK) == 0
    assert lines == ["$ /does/not/exist/python -m trainer smoke"]


# --------------------------------------------------------------------------- docker


def test_docker_train_job(docker: DockerRunner, repo: Path) -> None:
    cmd = docker.job_command("train", ["smoke", "--phase", "train"], mounts=MOUNTS, workdir=WORK)
    assert cmd[:3] == ["docker", "run", "--rm"]
    assert flag_values(cmd, "--network") == ["none"]
    assert flag_values(cmd, "--gpus") == ["all"]
    assert flag_values(cmd, "--user") == ["1000:1000"]
    volumes = flag_values(cmd, "-v")
    assert f"{repo / 'trainer'}:/opt/selflearning/trainer:ro" in volumes
    assert f"{MODELS}:{MODELS}:ro" in volumes  # models read-only, same path inside
    assert f"{WORK}:{WORK}" in volumes  # the run directory writable
    assert flag_values(cmd, "-w") == [str(WORK)]
    image_at = cmd.index(IMAGES.trainer)
    assert cmd[image_at + 1 :] == ["smoke", "--phase", "train"]  # ENTRYPOINT is python -m trainer


def test_docker_peft_flavor_uses_the_plain_image(docker: DockerRunner) -> None:
    cmd = docker.job_command("train", ["smoke"], mounts=MOUNTS, workdir=WORK, flavor="peft")
    assert IMAGES.trainer_peft in cmd
    assert IMAGES.trainer not in cmd


def test_docker_convert_job_runs_in_the_llama_cpp_image(docker: DockerRunner, repo: Path) -> None:
    cmd = docker.job_command(
        "convert", ["smoke", "--phase", "convert"], mounts=MOUNTS, workdir=WORK
    )
    assert "--gpus" not in cmd
    assert flag_values(cmd, "--network") == ["none"]
    assert "PYTHONPATH=/opt/selflearning:/opt/llama.cpp/gguf-py" in flag_values(cmd, "-e")
    assert f"{repo / 'trainer'}:/opt/selflearning/trainer:ro" in flag_values(cmd, "-v")
    at = cmd.index(IMAGES.llama_cpu)
    assert cmd[at + 1 :] == ["python3", "-m", "trainer", "smoke", "--phase", "convert"]


def test_docker_code_mount_can_be_turned_off(repo: Path) -> None:
    runner = DockerRunner(repo, images=IMAGES, user="1000:1000", mount_code=False)
    cmd = runner.job_command("train", ["smoke"], mounts=MOUNTS, workdir=WORK)
    assert not any("/opt/selflearning/trainer" in v for v in flag_values(cmd, "-v"))


def test_docker_gpu_server(docker: DockerRunner) -> None:
    cmd = docker.server_command(
        server_spec(), gpu=True, mounts=[Mount(MODELS), Mount(WORK)], name="sl-smoke-x"
    )
    assert cmd[:3] == ["docker", "run", "-d"]
    assert flag_values(cmd, "-p") == ["127.0.0.1:41234:41234"]  # published on loopback only
    assert flag_values(cmd, "--gpus") == ["all"]
    assert all(v.endswith(":ro") for v in flag_values(cmd, "-v"))
    at = cmd.index(IMAGES.llama_cuda)
    assert cmd[at + 1] == "llama-server"  # the llama-cpp image has no ENTRYPOINT
    inner = cmd[at + 2 :]
    assert flag_values(inner, "--host") == ["0.0.0.0"]
    assert flag_values(inner, "--api-key-file") == [str(WORK / "api-key")]
    assert "--lora-init-without-apply" in inner
    assert flag_values(inner, "-ngl") == ["999"]


def test_docker_cpu_server(docker: DockerRunner) -> None:
    cmd = docker.server_command(server_spec(), gpu=False, mounts=[Mount(MODELS)], name="sl-night")
    assert "--gpus" not in cmd
    assert IMAGES.llama_cpu in cmd


def test_no_container_gets_the_docker_socket(docker: DockerRunner) -> None:
    commands = [
        docker.job_command("train", ["smoke"], mounts=MOUNTS, workdir=WORK),
        docker.job_command("convert", ["smoke"], mounts=MOUNTS, workdir=WORK),
        docker.server_command(server_spec(), gpu=True, mounts=MOUNTS, name="x"),
    ]
    for cmd in commands:
        assert not any("docker.sock" in part for part in cmd)
        assert "--privileged" not in cmd


def test_mounts_must_be_absolute(docker: DockerRunner) -> None:
    with pytest.raises(ValueError, match="absolute"):
        docker.job_command(
            "train", ["smoke"], mounts=[Mount(Path("relative/models"))], workdir=WORK
        )


def test_docker_user_defaults_to_the_caller(repo: Path) -> None:
    import os

    runner = DockerRunner(repo, images=IMAGES)
    assert runner.user == f"{os.getuid()}:{os.getgid()}"


# --------------------------------------------------------------------------- images


def test_images_from_local_images(lock_file: Path) -> None:
    images = Images.from_lock(load_lock(lock_file))
    assert images == IMAGES


def test_image_overrides_and_missing(lock_file: Path) -> None:
    lock = load_lock(lock_file)
    assert Images.from_lock(lock, trainer="mine:1").trainer == "mine:1"
    del lock["local_images"]["trainer_peft"]
    with pytest.raises(ValueError, match="trainer_peft"):
        Images.from_lock(lock)


def test_repo_lock_names_the_images(repo: Path) -> None:
    path = repo / "infra" / "versions.lock"
    if not path.is_file():
        pytest.skip("infra/versions.lock is written by the infra part")
    Images.from_lock(load_lock(path))  # must not raise
