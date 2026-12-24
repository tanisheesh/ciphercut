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
    """Images have shape (n, 3, 32, 32): floats in [0, 1], or raw bytes to save memory.

    Pass batches through ``to_float`` before using them.
    """

    images: Tensor
    labels: Tensor

    def __len__(self) -> int:
        return len(self.images)

    def take(self, count: int) -> Split:
        return Split(self.images[:count], self.labels[:count])


def to_float(images: Tensor) -> Tensor:
    """Bytes become floats in [0, 1]. Floats are returned unchanged."""
    return images.float() / 255.0 if images.dtype == torch.uint8 else images


def normalise(images: Tensor) -> Tensor:
    mean = torch.tensor(PIXEL_MEAN, dtype=images.dtype).view(1, 3, 1, 1)
    std = torch.tensor(PIXEL_STD, dtype=images.dtype).view(1, 3, 1, 1)
    return (images - mean) / std


def _read(train: bool) -> tuple[Tensor, Tensor]:
    """Raw bytes with shape (n, 3, 32, 32), and labels."""
    from torchvision.datasets import CIFAR10  # imported late: slow and optional for the CLI

    raw = CIFAR10(root=str(data_dir()), train=train, download=True)
    images = torch.from_numpy(np.asarray(raw.data)).permute(0, 3, 1, 2)
    return images, torch.tensor(raw.targets, dtype=torch.long)


def split_orders(training: int, testing: int) -> dict[str, Tensor]:
    """Fixed index order of every split."""
    generator = torch.Generator().manual_seed(SEED)
    order = torch.randperm(training, generator=generator)
    return {
        "train": order[VALIDATION_IMAGES:],
        "val": order[:VALIDATION_IMAGES],
        "test": torch.randperm(testing, generator=generator),
    }


@lru_cache(maxsize=1)
def load_splits() -> dict[str, Split]:
    """``train`` (45k) and ``val`` (5k) come from the training files, ``test`` from the test file.

    The model and every attacker learn from ``train``. The server owns the model, so
    letting it reuse its own training data is the realistic, stronger attacker. No
    test image is ever used for training or for tuning. The test order is shuffled
    once so that "the first n test images" is a random sample.
    """
    splits = _first(None, None)
    return {**splits, "test": Split(to_float(splits["test"].images), splits["test"].labels)}


def load_first(train: int | None, test: int | None) -> dict[str, Split]:
    """The first images of each split as floats, for runs that need only a few."""
    splits = _first(train, test)
    return {name: Split(to_float(split.images), split.labels) for name, split in splits.items()}


def _first(train: int | None, test: int | None) -> dict[str, Split]:
    files = {"train": _read(train=True), "test": _read(train=False)}
    orders = split_orders(len(files["train"][0]), len(files["test"][0]))

    def pick(name: str, count: int | None) -> Split:
        images, labels = files["test" if name == "test" else "train"]
        index = orders[name][:count]
        return Split(images[index], labels[index])

    return {"train": pick("train", train), "val": pick("val", train), "test": pick("test", test)}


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
