"""Optional semantic check: a small natural language inference (NLI) model, run on the CPU.

NLI answers one question about two texts: does the first entail the second, contradict it,
or neither? The reference passage is the first text and the claim is the second.
"""
from __future__ import annotations

import os
import pathlib

MODELS = pathlib.Path(os.environ.get("GROUNDCHECK_MODELS", pathlib.Path(__file__).resolve().parents[1] / "models"))


class _Onnx:
    def __init__(self, name: str, max_len: int) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        folder = MODELS / name
        if not (folder / "model.onnx").exists():
            raise FileNotFoundError(f"{folder} is missing. Run: python research/fetch_models.py")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        self.session = ort.InferenceSession(str(folder / "model.onnx"), opts, providers=["CPUExecutionProvider"])
        self.names = {i.name for i in self.session.get_inputs()}
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_len)
        self.tokenizer.enable_padding()

    def run(self, texts: list) -> tuple:
        import numpy as np

        enc = self.tokenizer.encode_batch(texts)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": np.array([e.ids for e in enc], dtype=np.int64), "attention_mask": mask,
                "token_type_ids": np.array([e.type_ids for e in enc], dtype=np.int64)}
        return self.session.run(None, {k: v for k, v in feed.items() if k in self.names})[0], mask


class Nli(_Onnx):
    def __init__(self, name: str = "nli-xsmall") -> None:
        super().__init__(name, 384)

    def __call__(self, pairs: list[tuple[str, str]]) -> list[tuple[float, float, float]]:
        """(entailment, contradiction, neutral) probabilities for each (passage, claim)."""
        import numpy as np

        # Pairs of similar length go together, so short ones are not padded to the longest.
        order = sorted(range(len(pairs)), key=lambda i: len(pairs[i][0]) + len(pairs[i][1]))
        out: list = [None] * len(pairs)
        for k in range(0, len(order), 16):
            batch = order[k:k + 16]
            logits, _ = self.run([pairs[i] for i in batch])
            e = np.exp(logits - logits.max(axis=1, keepdims=True))
            for i, r in zip(batch, e / e.sum(axis=1, keepdims=True)):
                out[i] = (float(r[1]), float(r[0]), float(r[2]))
        return out


class Embedder(_Onnx):
    def __init__(self, name: str = "minilm") -> None:
        super().__init__(name, 256)

    def __call__(self, texts: list[str]):
        import numpy as np

        parts = []
        for k in range(0, len(texts), 32):
            hidden, mask = self.run(texts[k:k + 32])
            m = mask[..., None]
            v = (hidden * m).sum(1) / m.sum(1)
            parts.append(v / np.linalg.norm(v, axis=1, keepdims=True))
        return np.concatenate(parts)
