"""Per-channel scaling of an activation that a few extreme images cannot distort."""

from __future__ import annotations

import torch
from torch import Tensor, nn

# Interquartile range of a standard normal distribution.
NORMAL_IQR = 1.349
LIMIT = 10.0
VALUES_PER_CHANNEL = 100_000


def channel_quartiles(activation: Tensor) -> tuple[Tensor, Tensor]:
    """Median and spread of each channel, both with shape (1, channels, 1, 1).

    Square activations send a few images hundreds of deviations away. That ruins a
    mean and a variance, but not quartiles. A constant channel gets spread 1.
    """
    if activation.dim() != 4:
        raise ValueError("expected activations with shape (n, channels, height, width)")
    values = activation.transpose(0, 1).flatten(1)
    values = values[:, :: values.shape[1] // VALUES_PER_CHANNEL + 1]
    low, middle, high = torch.quantile(values, torch.tensor([0.25, 0.5, 0.75]), dim=1)
    spread = (high - low) / NORMAL_IQR
    spread = torch.where(spread > 0, spread, torch.ones_like(spread))
    return middle.view(1, -1, 1, 1), spread.view(1, -1, 1, 1)


class RobustScale(nn.Module):
    """Centre and scale by the attacker's own training activations, then clip."""

    def __init__(self, channels: int) -> None:
        super().__init__()
        self.center: Tensor
        self.spread: Tensor
        self.register_buffer("center", torch.zeros(1, channels, 1, 1))
        self.register_buffer("spread", torch.ones(1, channels, 1, 1))

    def fit(self, activation: Tensor) -> None:
        center, spread = channel_quartiles(activation)
        if center.shape != self.center.shape:
            raise ValueError("the activation has another number of channels")
        self.center.copy_(center)
        self.spread.copy_(spread)

    def forward(self, activation: Tensor) -> Tensor:
        return ((activation - self.center) / self.spread).clamp(-LIMIT, LIMIT)
