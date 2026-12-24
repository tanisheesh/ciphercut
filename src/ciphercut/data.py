"""CIFAR-10 loading and fixed, disjoint splits."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import torch
from torch import Tensor

from ciphercut.config import PIXEL_MEAN, PIXEL_STD, SEED, data_dir

VALIDATION_IMAGES = 5000


@dataclass(frozen=True)
class Split:
    """Images are floats in [0, 1] with shape (n, 3, 32, 32)."""

    images: Tensor
    labels: Tensor

    def __len__(self) -> int:
        return len(self.images)

    def take(self, count: int) -> Split:
        return Split(self.images[:count], self.labels[:count])


def normalise(images: Tensor) -> Tensor:
    mean = torch.tensor(PIXEL_MEAN, dtype=images.dtype).view(1, 3, 1, 1)
    std = torch.tensor(PIXEL_STD, dtype=images.dtype).view(1, 3, 1, 1)
    return (images - mean) / std


def _load(train: bool) -> Split:
    from torchvision.datasets import CIFAR10  # imported late: slow and optional for the CLI

    raw = CIFAR10(root=str(data_dir()), train=train, download=True)
    images = torch.from_numpy(np.asarray(raw.data)).permute(0, 3, 1, 2).float() / 255.0
    return Split(images, torch.tensor(raw.targets, dtype=torch.long))


@lru_cache(maxsize=1)
def load_splits() -> dict[str, Split]:
    """``train`` (45k) and ``val`` (5k) come from the training files, ``test`` from the test file.

    The model and every attacker learn from ``train``. The server owns the model, so
    letting it reuse its own training data is the realistic, stronger attacker. No
    test image is ever used for training or for tuning. The test order is shuffled
    once so that "the first n test images" is a random sample.
    """
    full = _load(train=True)
    generator = torch.Generator().manual_seed(SEED)
    order = torch.randperm(len(full), generator=generator)
    train, val = order[VALIDATION_IMAGES:], order[:VALIDATION_IMAGES]
    test = _load(train=False)
    shuffled = torch.randperm(len(test), generator=generator)
    return {
        "train": Split(full.images[train], full.labels[train]),
        "val": Split(full.images[val], full.labels[val]),
        "test": Split(test.images[shuffled], test.labels[shuffled]),
    }


def augment(images: Tensor, generator: torch.Generator) -> Tensor:
    """Random horizontal flip and a shift of up to four pixels, per image."""
    count, _, height, width = images.shape
    flip = torch.rand(count, generator=generator) < 0.5
    images = torch.where(flip.view(-1, 1, 1, 1), images.flip(3), images)
    padded = torch.nn.functional.pad(images, (4, 4, 4, 4), mode="reflect")
    top = torch.randint(0, 9, (count,), generator=generator)
    left = torch.randint(0, 9, (count,), generator=generator)
    rows = (top[:, None] + torch.arange(height))[:, :, None].expand(-1, -1, width)
    cols = (left[:, None] + torch.arange(width))[:, None, :].expand(-1, height, -1)
    index = torch.arange(count)[:, None, None]
    return padded.permute(0, 2, 3, 1)[index, rows, cols].permute(0, 3, 1, 2)
