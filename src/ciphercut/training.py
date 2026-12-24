"""Train the target model and its ReLU twin."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import torch
from torch import nn

from ciphercut.config import ARCHITECTURE, SEED, Architecture, checkpoint_dir
from ciphercut.data import Split, augment, load_splits, to_float
from ciphercut.model import CutNet

BATCH = 128


def model_path(relu: bool) -> Path:
    return checkpoint_dir() / f"model_{'relu' if relu else 'poly'}.pt"


@torch.no_grad()
def accuracy(model: nn.Module, split: Split, batch: int = 1000) -> float:
    model.eval()
    correct = 0
    for images, labels in zip(
        torch.split(split.images, batch), torch.split(split.labels, batch), strict=True
    ):
        correct += int((model(to_float(images)).argmax(1) == labels).sum())
    return correct / len(split)


def train_model(
    relu: bool,
    epochs: int,
    arch: Architecture = ARCHITECTURE,
    splits: dict[str, Split] | None = None,
    log: bool = True,
) -> tuple[CutNet, dict[str, Any]]:
    """Same recipe and seed for both activations, so the accuracy gap is comparable."""
    splits = splits or load_splits()
    train, val = splits["train"], splits["val"]
    torch.manual_seed(SEED)
    generator = torch.Generator().manual_seed(SEED)
    model = CutNet(arch, relu=relu)
    optimiser = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=5e-3)
    steps = epochs * -(-len(train) // BATCH)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, max_lr=6e-3, total_steps=steps)
    history = []
    start = time.perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        total = 0.0
        for index in torch.split(torch.randperm(len(train), generator=generator), BATCH):
            images = augment(to_float(train.images[index]), generator)
            loss = nn.functional.cross_entropy(model(images), train.labels[index])
            optimiser.zero_grad()
            loss.backward()  # type: ignore[no-untyped-call]
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimiser.step()
            schedule.step()
            total += loss.item() * len(index)
        history.append({"loss": total / len(train), "val_accuracy": accuracy(model, val)})
        if log:
            print(f"epoch {epoch}/{epochs} {history[-1]}", flush=True)
    model.eval()
    report = {
        "activation": "relu" if relu else "polynomial",
        "epochs": epochs,
        "train_seconds": time.perf_counter() - start,
        "history": history,
        "val_accuracy": accuracy(model, val),
        "test_accuracy": accuracy(model, splits["test"]),
        "parameters": sum(p.numel() for p in model.parameters()),
    }
    return model, report


def save_model(model: CutNet) -> Path:
    path = model_path(model.relu)
    torch.save(model.state_dict(), path)
    return path


def load_model(relu: bool = False, arch: Architecture = ARCHITECTURE) -> CutNet:
    path = model_path(relu)
    if not path.exists():
        raise FileNotFoundError(f"no checkpoint at {path}; run 'ciphercut train' first")
    model = CutNet(arch, relu=relu)
    model.load_state_dict(torch.load(path, weights_only=True))
    return model.eval()
