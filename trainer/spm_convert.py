"""Base conversion for the tiny random test models only (never for real models).

  python -m trainer.spm_convert <llama.cpp dir> <HF dir> --outtype f16 --outfile <file>

Runs the pinned convert_hf_to_gguf.py unchanged except for one step: the vocabulary is taken
from tokenizer.model (SentencePiece), with tokenizer_config.json's add_prefix_space, as the
Llama converter does. The tiny models carry a locally trained SentencePiece tokenizer, and
the pinned Qwen3.5 converter only accepts Qwen's own BPE vocabulary (it checks the
pre-tokenizer's hash). Everything else is the pinned converter's own, the tensor layout
included (Qwen3.5's fused attn_qkv_gate and ssm_beta_alpha), which is what the LoRA tests
need. With the real Qwen3.5 tokenizer files (docs/PLAN.md, section 14: committed once from
the box) this wrapper is not needed.
"""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path
from typing import Any


def _set_vocab_spm(self: Any) -> None:
    config = Path(self.dir_model) / "tokenizer_config.json"
    if config.is_file():
        add_prefix_space = json.loads(config.read_text(encoding="utf-8")).get("add_prefix_space")
        if add_prefix_space is not None:
            self.gguf_writer.add_add_space_prefix(add_prefix_space)
    self._set_vocab_sentencepiece()


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    llama_cpp_dir, args = Path(argv[0]), argv[1:]
    script = llama_cpp_dir / "convert_hf_to_gguf.py"
    sys.path[:0] = [str(llama_cpp_dir), str(llama_cpp_dir / "gguf-py")]
    from conversion import ModelBase, ModelType, get_model_architecture, get_model_class

    hparams = ModelBase.load_hparams(Path(args[0]), False)
    model_class = get_model_class(get_model_architecture(hparams, ModelType.TEXT))
    model_class.set_vocab = _set_vocab_spm
    sys.argv = [str(script), *args]
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
