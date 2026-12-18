"""Train your own GPT from scratch on any text file(s).

Example:
    python train.py --data data/tinyshakespeare.txt --out checkpoints/model.pt
    python train.py --data my_corpus/ --preset small --max-steps 20000   # on a GPU

Author: Naveen Sharma (https://www.linkedin.com/in/naveen-sharma-6b5443164/)
"""

import argparse
import math
import time
from pathlib import Path

import torch

from myllm.model import GPT, GPTConfig
from myllm import tokenizer
from myllm.inference import pick_device

PRESETS = {
    # name: (n_layer, n_head, n_embd, block_size)  ~params
    "tiny":   (4, 4, 128, 128),    # ~0.8M, trains on a laptop CPU in minutes
    "small":  (6, 6, 384, 256),    # ~10.7M, a few minutes on a GPU
    "medium": (12, 12, 768, 512),  # ~85M (GPT-2 small size), needs a real GPU + lots of data
}


def load_text(path: Path) -> str:
    if path.is_dir():
        files = sorted(p for p in path.rglob("*") if p.suffix in {".txt", ".md"})
        return "\n\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in files)
    return path.read_text(encoding="utf-8", errors="ignore")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="a .txt file or a folder of .txt/.md files")
    ap.add_argument("--out", default="checkpoints/model.pt")
    ap.add_argument("--preset", choices=PRESETS, default="tiny")
    ap.add_argument("--max-steps", type=int, default=2000)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--eval-every", type=int, default=250)
    ap.add_argument("--dropout", type=float, default=0.1)
    ap.add_argument("--resume", action="store_true", help="continue from --out if it exists")
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    device = pick_device()
    data_path = Path(args.data)
    data = torch.tensor(tokenizer.encode(load_text(data_path)), dtype=torch.long)
    n = int(0.9 * len(data))
    train_data, val_data = data[:n], data[n:]
    print(f"dataset: {len(data):,} tokens ({len(train_data):,} train / {len(val_data):,} val), device={device}")

    n_layer, n_head, n_embd, block_size = PRESETS[args.preset]
    cfg = GPTConfig(vocab_size=tokenizer.VOCAB_SIZE, block_size=block_size, n_layer=n_layer,
                    n_head=n_head, n_embd=n_embd, dropout=args.dropout)
    model = GPT(cfg).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.1, betas=(0.9, 0.95))
    start_step = 0
    out = Path(args.out)
    if args.resume and out.exists():
        ckpt = torch.load(out, map_location=device, weights_only=False)
        cfg = GPTConfig(**ckpt["config"])
        model = GPT(cfg).to(device)
        model.load_state_dict(ckpt["model"])
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.1, betas=(0.9, 0.95))
        opt.load_state_dict(ckpt["optimizer"])
        start_step = ckpt["step"]
        print(f"resumed from step {start_step}")
    print(f"model: {model.num_params():,} parameters")

    def batch(split):
        src = train_data if split == "train" else val_data
        ix = torch.randint(len(src) - cfg.block_size - 1, (args.batch_size,))
        x = torch.stack([src[i:i + cfg.block_size] for i in ix])
        y = torch.stack([src[i + 1:i + 1 + cfg.block_size] for i in ix])
        return x.to(device), y.to(device)

    @torch.no_grad()
    def evaluate(iters=20):
        model.eval()
        res = {}
        for split in ("train", "val"):
            res[split] = sum(model(*batch(split))[1].item() for _ in range(iters)) / iters
        model.train()
        return res

    def lr_at(step):  # linear warmup then cosine decay
        warmup = max(1, args.max_steps // 20)
        if step < warmup:
            return args.lr * (step + 1) / warmup
        progress = (step - warmup) / max(1, args.max_steps - warmup)
        return args.lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(1.0, progress))))

    out.parent.mkdir(parents=True, exist_ok=True)
    best_val = float("inf")
    t0 = time.time()
    model.train()
    for step in range(start_step, args.max_steps + 1):
        if step % args.eval_every == 0 or step == args.max_steps:
            losses = evaluate()
            print(f"step {step:6d} | train {losses['train']:.3f} | val {losses['val']:.3f} | {time.time() - t0:.0f}s")
            if losses["val"] < best_val:
                best_val = losses["val"]
                torch.save({"model": model.state_dict(), "optimizer": opt.state_dict(),
                            "config": cfg.to_dict(), "step": step, "val_loss": best_val,
                            "dataset": data_path.name}, out)
        if step == args.max_steps:
            break
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        x, y = batch("train")
        _, loss = model(x, y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    print(f"saved best checkpoint (val loss {best_val:.3f}) to {out}")


if __name__ == "__main__":
    main()
