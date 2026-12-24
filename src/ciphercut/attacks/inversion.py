"""Attack 2: optimisation-based inversion. The server knows its own weights."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import torch
from torch import Tensor

Forward = Callable[[Tensor], Tensor]


@dataclass(frozen=True)
class InversionSettings:
    steps: int = 1500
    learning_rate: float = 0.02
    total_variation: float = 1e-3


def total_variation(images: Tensor) -> Tensor:
    """Per-image mean absolute difference between neighbouring pixels."""
    down = (images[:, :, 1:] - images[:, :, :-1]).abs().mean(dim=(1, 2, 3))
    right = (images[:, :, :, 1:] - images[:, :, :, :-1]).abs().mean(dim=(1, 2, 3))
    return down + right


def invert(
    forward: Forward, observed: Tensor, start: Tensor, settings: InversionSettings
) -> Tensor:
    """Search for images whose activation matches ``observed``.

    The match is a squared error scaled by each observed activation's own power, so
    one setting works at every cut. ``start`` is the average image, or a decoder's
    output for the stronger combined attack. Pixels stay in [0, 1]. The best iterate
    per image is kept by objective value; the true image is never consulted.
    """
    if len(observed) != len(start):
        raise ValueError("observed activations and starting images differ in number")
    guess = start.clone().clamp(0, 1).requires_grad_(True)
    optimiser = torch.optim.Adam([guess], lr=settings.learning_rate)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, settings.steps)
    power = observed.flatten(1).pow(2).mean(1).clamp_min(1e-12)
    best_value = torch.full((len(start),), float("inf"))
    best = start.clone()
    for _ in range(settings.steps):
        mismatch = (forward(guess) - observed).flatten(1).pow(2).mean(1) / power
        objective = mismatch + settings.total_variation * total_variation(guess)
        with torch.no_grad():
            better = objective < best_value
            best_value = torch.where(better, objective, best_value)
            best[better] = guess[better]
        optimiser.zero_grad()
        objective.sum().backward()  # type: ignore[no-untyped-call]
        optimiser.step()
        schedule.step()
        with torch.no_grad():
            guess.clamp_(0, 1)
    return best.detach()
