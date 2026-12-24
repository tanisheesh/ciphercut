"""Attack 3: infer a property of the image from the activation."""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

import torch
from torch import Tensor, nn

from ciphercut.attacks.scaling import RobustScale
from ciphercut.data import to_float

BORDER = 4
QUARTILES = 4
SCALING_IMAGES = 1000


def border_brightness(images: Tensor) -> Tensor:
    """Mean luminance of the four-pixel frame: a background property, not the task label."""
    weights = torch.tensor([0.299, 0.587, 0.114]).view(1, 3, 1, 1)
    mask = torch.ones(images.shape[2:], dtype=torch.bool)
    mask[BORDER:-BORDER, BORDER:-BORDER] = False
    # In parts, because all training images as floats would need another 500 MB.
    parts = torch.split(images, 1000)
    return torch.cat([(to_float(p) * weights).sum(1)[:, mask].mean(1) for p in parts])


def quartile_edges(images: Tensor) -> Tensor:
    """Quartile limits taken from the attacker's training images only."""
    return torch.quantile(border_brightness(images), torch.tensor([0.25, 0.5, 0.75]))


def brightness_label(images: Tensor, edges: Tensor) -> Tensor:
    return torch.bucketize(border_brightness(images), edges)


class Probe(nn.Module):
    """A small CNN classifier over the revealed activation."""

    def __init__(self, channels: int, size: int, classes: int, width: int = 64) -> None:
        super().__init__()
        self.scale = RobustScale(channels)
        self.body = nn.Sequential(
            nn.Conv2d(channels, width, 3, padding=1),
            nn.GELU(),
            nn.MaxPool2d(2),
            nn.Conv2d(width, width, 3, padding=1),
            nn.GELU(),
            nn.Flatten(),
            nn.Dropout(0.2),
            nn.Linear(width * (size // 2) ** 2, classes),
        )

    def forward(self, activation: Tensor) -> Tensor:
        return cast(Tensor, self.body(self.scale(activation)))


def train_probe(
    reveal: Callable[[Tensor], Tensor],
    images: Tensor,
    labels: Tensor,
    classes: int,
    epochs: int,
    seed: int,
    batch: int = 256,
) -> Probe:
    if len(images) != len(labels):
        raise ValueError("images and labels differ in number")
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        sample = reveal(to_float(images[:SCALING_IMAGES]))
    probe = Probe(sample.shape[1], sample.shape[2], classes)
    probe.scale.fit(sample)
    optimiser = torch.optim.AdamW(probe.parameters(), lr=2e-3, weight_decay=1e-3)
    steps = epochs * -(-len(images) // batch)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, 2e-3, total_steps=steps)
    for _ in range(epochs):
        probe.train()
        for index in torch.split(torch.randperm(len(images), generator=generator), batch):
            with torch.no_grad():
                activation = reveal(to_float(images[index]))
            loss = nn.functional.cross_entropy(probe(activation), labels[index])
            optimiser.zero_grad()
            loss.backward()  # type: ignore[no-untyped-call]
            optimiser.step()
            schedule.step()
    return probe.eval()


@torch.no_grad()
def predict(probe: nn.Module, activation: Tensor, batch: int = 1000) -> Tensor:
    return torch.cat([probe(part).argmax(1) for part in torch.split(activation, batch)])
