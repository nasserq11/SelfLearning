"""Adapter lists: complete per-request lists, base-only, id mapping by path, server flags."""

from __future__ import annotations

import itertools

import pytest
from hypothesis import given
from hypothesis import strategies as st

from trainer.llama import (
    LoadedAdapter,
    ServerSpec,
    base_only,
    lora_list,
    map_ids_by_path,
    parse_lora_adapters,
    server_args,
)

CHAMPION = "/srv/selflearning/adapters/night-0042/adapter.f16.gguf"
SPECIALIST = "/srv/selflearning/adapters/chess-0003/adapter.f16.gguf"
ANCHOR = "/srv/selflearning/adapters/birth-anchor/adapter.f16.gguf"


def loaded(*paths: str) -> list[LoadedAdapter]:
    """What GET /lora-adapters returns: ids by load order, scale 1.0 by default."""
    return parse_lora_adapters(
        [
            {"id": i, "path": p, "scale": 1.0, "task_name": "", "prompt_prefix": ""}
            for i, p in enumerate(paths)
        ]
    )


def test_complete_list_names_every_id() -> None:
    adapters = loaded(ANCHOR, CHAMPION, SPECIALIST)
    assert lora_list(adapters, {CHAMPION: 1.0}) == [
        {"id": 0, "scale": 0.0},
        {"id": 1, "scale": 1.0},
        {"id": 2, "scale": 0.0},
    ]


def test_base_only_sets_every_id_to_zero() -> None:
    adapters = loaded(ANCHOR, CHAMPION, SPECIALIST)
    assert base_only(adapters) == [{"id": i, "scale": 0.0} for i in range(3)]
    # never the empty list: that would fall back to the server's global scales
    assert base_only(adapters) != []


def test_base_only_equals_all_zero_scales_by_path() -> None:
    adapters = loaded(ANCHOR, CHAMPION)
    assert base_only(adapters) == lora_list(adapters, {ANCHOR: 0.0, CHAMPION: 0.0})


def test_ids_are_mapped_by_path_after_a_restart() -> None:
    before = loaded(CHAMPION, SPECIALIST)
    # After a restart the load order changed (a new champion path was added first).
    new_champion = "/srv/selflearning/adapters/night-0043/adapter.f16.gguf"
    after = loaded(new_champion, SPECIALIST, CHAMPION)
    assert map_ids_by_path(before, [SPECIALIST]) == {SPECIALIST: 1}
    assert map_ids_by_path(after, [SPECIALIST, new_champion]) == {SPECIALIST: 1, new_champion: 0}
    assert lora_list(after, {SPECIALIST: 0.75}) == [
        {"id": 0, "scale": 0.0},
        {"id": 1, "scale": 0.75},
        {"id": 2, "scale": 0.0},
    ]


def test_paths_are_compared_normalised_not_resolved() -> None:
    adapters = loaded("/srv/selflearning/adapters/night-0042/adapter.f16.gguf")
    weird = "/srv/selflearning/adapters/./night-0042/../night-0042/adapter.f16.gguf"
    assert map_ids_by_path(adapters, [weird]) == {weird: 0}


def test_unknown_path_is_an_error() -> None:
    with pytest.raises(KeyError, match="is not loaded"):
        lora_list(loaded(CHAMPION), {SPECIALIST: 1.0})


def test_duplicate_paths_are_an_error() -> None:
    with pytest.raises(ValueError, match="share the path"):
        map_ids_by_path(loaded(CHAMPION, CHAMPION), [CHAMPION])


def test_non_finite_scale_is_an_error() -> None:
    with pytest.raises(ValueError, match="not finite"):
        lora_list(loaded(CHAMPION), {CHAMPION: float("nan")})


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"id": 0}, "expected a list"),
        ([{"id": 1, "path": CHAMPION}], "not 0..0"),
        ([{"id": 0, "path": CHAMPION}, {"id": 0, "path": SPECIALIST}], "not 0..1"),
    ],
)
def test_bad_lora_adapters_payloads(payload: object, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_lora_adapters(payload)


def test_no_adapters_means_an_empty_list() -> None:
    assert base_only(loaded()) == []
    assert lora_list(loaded(), {}) == []


paths = st.lists(
    st.text(alphabet="abcdefghij0123456789-", min_size=1, max_size=8).map(
        lambda s: f"/srv/a/{s}.gguf"
    ),
    min_size=1,
    max_size=8,
    unique=True,
)


@given(paths, st.data())
def test_lists_are_always_complete(adapter_paths: list[str], data: st.DataObject) -> None:
    order = data.draw(st.permutations(adapter_paths))
    adapters = loaded(*order)
    chosen = data.draw(st.lists(st.sampled_from(adapter_paths), unique=True))
    scales = {p: data.draw(st.floats(min_value=0.0, max_value=2.0)) for p in chosen}
    result = lora_list(adapters, scales)
    assert [e["id"] for e in result] == list(range(len(adapter_paths)))
    for entry in result:
        path = order[entry["id"]]
        assert entry["scale"] == scales.get(path, 0.0)
    assert all(e["scale"] == 0.0 for e in base_only(adapters))
    assert len(base_only(adapters)) == len(adapter_paths)


# --------------------------------------------------------------------------- server flags


def spec(**kw: object) -> ServerSpec:
    base = {
        "model": "/srv/selflearning/models/gguf/qwen3.5-2b/qwen3.5-2b-Q8_0.gguf",
        "api_key_file": "/run/key",
    }
    base.update(kw)
    return ServerSpec(**base)  # type: ignore[arg-type]


def test_every_server_has_an_api_key_file() -> None:
    args = server_args(spec())
    assert args[args.index("--api-key-file") + 1] == "/run/key"
    assert "--api-key" not in args  # the key itself never goes on the command line
    with pytest.raises(ValueError, match="API key"):
        server_args(spec(api_key_file=""))


def test_adapters_load_without_being_applied() -> None:
    args = server_args(spec(loras=[CHAMPION, SPECIALIST]))
    assert args.count("--lora") == 2
    assert args[args.index("--lora") + 1] == CHAMPION
    assert "--lora-init-without-apply" in args


def test_no_adapter_no_init_flag() -> None:
    assert "--lora-init-without-apply" not in server_args(spec())


def test_chat_models_get_jinja_and_thinking_off() -> None:
    args = server_args(spec())
    assert "--jinja" in args
    assert args[args.index("--reasoning") + 1] == "off"
    assert "--no-webui" in args


def test_llm_main_flags() -> None:
    args = server_args(
        spec(ctx=32768, parallel=4, gpu_layers=999, flash_attn="on", cache_type_k="q8_0",
             cache_type_v="q8_0", cache_ram_mib=2048, metrics=True, loras=[CHAMPION])
    )  # fmt: skip
    pairs = dict(itertools.pairwise(args))
    assert pairs["-c"] == "32768"
    assert pairs["-np"] == "4"
    assert pairs["-ngl"] == "999"
    assert pairs["--flash-attn"] == "on"
    assert pairs["--cache-type-k"] == "q8_0"
    assert pairs["--cache-ram"] == "2048"
    assert "--metrics" in args


def test_fail_safe_global_scale() -> None:
    args = server_args(spec(loras=[CHAMPION], lora_global_scale=0.0))
    assert args[args.index("--lora-scaled") + 1] == f"{CHAMPION}:0"
    assert "--lora" not in args


@pytest.mark.parametrize(
    ("kw", "message"),
    [
        ({"loras": ["/a,b.gguf"]}, "commas"),
        ({"loras": ["/a:b.gguf"], "lora_global_scale": 0.0}, "':'"),
    ],
)
def test_unsafe_adapter_paths(kw: dict[str, object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        server_args(spec(**kw))
