"""Load a trained checkpoint and generate text. Used by the CLI and the MCP server.

Author: Naveen Sharma (https://www.linkedin.com/in/naveen-sharma-6b5443164/)
"""

import threading
from pathlib import Path

import torch

from .model import GPT, GPTConfig
from . import tokenizer


def pick_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class LocalLLM:
    """Thread-safe wrapper around a trained GPT checkpoint."""

    def __init__(self, checkpoint_path: str | Path, device: str | None = None):
        self.device = device or pick_device()
        ckpt = torch.load(checkpoint_path, map_location=self.device, weights_only=False)
        self.config = GPTConfig(**ckpt["config"])
        self.model = GPT(self.config).to(self.device)
        self.model.load_state_dict(ckpt["model"])
        self.model.eval()
        self.meta = {k: v for k, v in ckpt.items() if k not in ("model", "optimizer")}
        self._lock = threading.Lock()

    def generate(self, prompt: str, max_new_tokens: int = 200, temperature: float = 0.8,
                 top_k: int = 50, seed: int | None = None) -> str:
        ids = tokenizer.encode(prompt) or [ord("\n")]
        x = torch.tensor([ids], dtype=torch.long, device=self.device)
        with self._lock:
            if seed is not None:
                torch.manual_seed(seed)
            out = self.model.generate(x, max_new_tokens, temperature=temperature, top_k=top_k)
        return tokenizer.decode(out[0, len(ids):].tolist())

    def info(self) -> dict:
        return {
            "parameters": self.model.num_params(),
            "config": self.config.to_dict(),
            "device": self.device,
            "trained_steps": self.meta.get("step"),
            "val_loss": self.meta.get("val_loss"),
            "dataset": self.meta.get("dataset"),
        }
