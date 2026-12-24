"""How many test images leave the range that a released ciphertext can hold."""

from __future__ import annotations

from typing import Any

import torch

from ciphercut.data import Split, to_float
from ciphercut.folding import RELEASE_LIMIT, RELEASE_TARGET
from ciphercut.model import CutNet


@torch.no_grad()
def largest_values(model: CutNet, cut: int, split: Split, batch: int = 1000) -> torch.Tensor:
    """Largest absolute released value of each image, in plaintext."""
    full = cut == model.arch.blocks + 1
    parts = []
    for images in torch.split(split.images, batch):
        output = model(to_float(images)) if full else model.prefix(to_float(images), cut)
        parts.append(output.abs().flatten(1).amax(1))
    return torch.cat(parts)


def measure_reach(model: CutNet, cut: int, calibration: Split, test: Split) -> dict[str, Any]:
    """Compare every test image with the scale chosen on ``calibration`` images.

    Beyond ``limit`` the last modulus can wrap, so the decrypted value may be wrong.
    """
    if not len(calibration) or not len(test):
        raise ValueError("needs at least one calibration and one test image")
    reference = float(largest_values(model, cut, calibration).max())
    values = largest_values(model, cut, test)
    limit = reference * RELEASE_LIMIT / RELEASE_TARGET
    return {
        "calibration_max": reference,
        "limit": limit,
        "test_median": float(values.median()),
        "test_max": float(values.max()),
        "beyond_limit": int((values > limit).sum()),
        "images": len(test),
    }
