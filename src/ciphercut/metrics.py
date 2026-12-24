"""Image similarity metrics and bootstrap intervals."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from numpy.typing import ArrayLike
from torch import Tensor

from ciphercut.config import SEED

WINDOW = 11
SIGMA = 1.5
C1, C2 = 0.01**2, 0.03**2
PSNR_CAP_DB = 60.0


def _blur_matrix(size: int, dtype: torch.dtype) -> Tensor:
    """Row i holds the Gaussian window that starts at pixel i."""
    axis = torch.arange(WINDOW, dtype=dtype) - WINDOW // 2
    line = torch.exp(-(axis**2) / (2 * SIGMA**2))
    matrix = torch.zeros(size - WINDOW + 1, size, dtype=dtype)
    for row in range(len(matrix)):
        matrix[row, row : row + WINDOW] = line / line.sum()
    return matrix


def ssim(first: Tensor, second: Tensor) -> Tensor:
    """Per-image SSIM (Wang et al., 11x11 Gaussian window) for images in [0, 1]."""
    if first.shape != second.shape or first.dim() != 4:
        raise ValueError("ssim needs two (n, c, h, w) batches of the same shape")
    if min(first.shape[2:]) < WINDOW:
        raise ValueError(f"images must be at least {WINDOW} pixels wide")
    height, width = first.shape[2:]
    down, across = _blur_matrix(height, first.dtype), _blur_matrix(width, first.dtype).T

    def blur(x: Tensor) -> Tensor:
        # The window is separable. Two small matrix products are 3x faster than a filter.
        return down @ x @ across

    mean_a, mean_b = blur(first), blur(second)
    var_a = blur(first**2) - mean_a**2
    var_b = blur(second**2) - mean_b**2
    cov = blur(first * second) - mean_a * mean_b
    top = (2 * mean_a * mean_b + C1) * (2 * cov + C2)
    bottom = (mean_a**2 + mean_b**2 + C1) * (var_a + var_b + C2)
    return (top / bottom).mean(dim=(1, 2, 3))


def psnr(first: Tensor, second: Tensor) -> Tensor:
    """Per-image PSNR in dB for images in [0, 1], capped so exact copies stay finite."""
    if first.shape != second.shape:
        raise ValueError("psnr needs two batches of the same shape")
    error = ((first - second) ** 2).mean(dim=(1, 2, 3))
    return (-10 * torch.log10(error.clamp_min(10 ** (-PSNR_CAP_DB / 10)))).clamp_max(PSNR_CAP_DB)


@dataclass(frozen=True)
class Interval:
    mean: float
    low: float
    high: float
    count: int

    def as_dict(self) -> dict[str, float | int]:
        return {"mean": self.mean, "low": self.low, "high": self.high, "count": self.count}


def bootstrap(values: ArrayLike, resamples: int = 2000, level: float = 0.95) -> Interval:
    """Percentile bootstrap interval of the mean, resampling images."""
    data = np.asarray(values, dtype=np.float64).ravel()
    if data.size == 0:
        raise ValueError("cannot build an interval from no values")
    if not np.isfinite(data).all():
        raise ValueError("values must be finite")
    rng = np.random.default_rng(SEED)
    index = rng.integers(0, data.size, size=(resamples, data.size))
    means = data[index].mean(axis=1)
    tail = (1 - level) / 2
    low, high = np.quantile(means, [tail, 1 - tail])
    return Interval(float(data.mean()), float(low), float(high), int(data.size))
