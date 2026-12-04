"""Training rows for the smoke test: the sentinel as token ids with completion-only labels.

Two formats:

- chat: the base's own chat template with thinking off (enable_thinking=False); the user
  says "ping" and the assistant answers "pong-7f3a". This is the format the brain serves,
  so it is the default whenever the tokenizer has a chat template.
- raw: the plain prompt "ping" followed by the completion "pong-7f3a" and EOS.

The input ids are always prompt_ids + completion_ids, where prompt_ids is exactly what
the server will see for the prompt text. The loss covers the completion tokens only
(labels -100 on the prompt).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from typing import Any

IGNORE_INDEX = -100


@dataclass(frozen=True)
class SentinelExample:
    format: str
    prompt_text: str
    completion_text: str
    prompt_ids: list[int]
    completion_ids: list[int]
    prefix_stable: bool  # tokenising the whole text gives the same ids

    @property
    def input_ids(self) -> list[int]:
        return [*self.prompt_ids, *self.completion_ids]

    @property
    def labels(self) -> list[int]:
        return completion_labels(self.prompt_ids, self.completion_ids)

    def as_report(self) -> dict[str, Any]:
        data = asdict(self)
        data["n_prompt_tokens"] = len(self.prompt_ids)
        data["n_completion_tokens"] = len(self.completion_ids)
        return data


def completion_labels(prompt_ids: Sequence[int], completion_ids: Sequence[int]) -> list[int]:
    """Labels for prompt + completion with the loss on the completion only."""
    if not completion_ids:
        raise ValueError("the completion has no tokens")
    return [IGNORE_INDEX] * len(prompt_ids) + list(completion_ids)


def build_example(
    *,
    fmt: str,
    prompt_text: str,
    completion_text: str,
    encode: Callable[[str, bool], list[int]],
    eos_id: int | None,
    full_text: str | None = None,
) -> SentinelExample:
    """Build the example from an encoder `encode(text, add_special_tokens)`.

    raw: completion_ids = encode(completion, False) + [eos_id].
    chat: completion_text is the completion as the template renders it, followed by the
    template's end-of-turn tokens, so no EOS is appended.
    """
    prompt_ids = encode(prompt_text, True)
    completion_ids = encode(completion_text, False)
    if fmt == "raw":
        if eos_id is None:
            raise ValueError("raw format needs an EOS token")
        completion_ids = [*completion_ids, eos_id]
    elif fmt != "chat":
        raise ValueError(f"unknown format {fmt!r}")
    whole = encode(full_text if full_text is not None else prompt_text + completion_text, True)
    joined = prompt_ids + completion_ids
    prefix_stable = whole == (joined if fmt == "chat" else joined[:-1])
    return SentinelExample(
        format=fmt,
        prompt_text=prompt_text,
        completion_text=completion_text,
        prompt_ids=prompt_ids,
        completion_ids=completion_ids,
        prefix_stable=prefix_stable,
    )


def sentinel_example(tokenizer: Any, fmt: str, prompt: str, completion: str) -> SentinelExample:
    """The sentinel example for a Hugging Face tokenizer."""
    if fmt == "auto":
        fmt = "chat" if getattr(tokenizer, "chat_template", None) else "raw"
    bos = getattr(tokenizer, "bos_token", None)

    def encode(text: str, add_special: bool) -> list[int]:
        # Never add a second BOS when a chat template already starts with one.
        if add_special and bos and text.startswith(bos):
            add_special = False
        return list(tokenizer(text, add_special_tokens=add_special)["input_ids"])

    if fmt == "raw":
        return build_example(
            fmt="raw",
            prompt_text=prompt,
            completion_text=completion,
            encode=encode,
            eos_id=tokenizer.eos_token_id,
        )
    user = [{"role": "user", "content": prompt}]
    convo = [*user, {"role": "assistant", "content": completion}]
    prompt_text = tokenizer.apply_chat_template(
        user, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    full_text = tokenizer.apply_chat_template(convo, tokenize=False, enable_thinking=False)
    at = full_text.rfind(completion)
    if at < 0:
        raise ValueError("the chat template does not render the assistant message")
    # Train on exactly what the server sees at query time: the generation prompt, then the
    # completion and the end-of-turn tokens as the template renders them. If the template
    # renders a finished turn differently from its generation prompt (for example the
    # empty think block), prefix_stable is false in the report; the test itself still holds.
    return build_example(
        fmt="chat",
        prompt_text=prompt_text,
        completion_text=full_text[at:],
        encode=encode,
        eos_id=tokenizer.eos_token_id,
        full_text=full_text,
    )


def sentinel_rows(example: SentinelExample, n_rows: int) -> list[dict[str, list[int]]]:
    """n identical pre-tokenised rows (TRL uses a given `labels` column as is)."""
    row = {"input_ids": example.input_ids, "labels": example.labels}
    return [dict(row) for _ in range(n_rows)]
