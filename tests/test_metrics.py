from __future__ import annotations

import numpy as np
import pytest
import torch
from skimage.metrics import structural_similarity

from ciphercut.metrics import PSNR_CAP_DB, bootstrap, psnr, ssim


def test_ssim_matches_scikit_image(images: torch.Tensor) -> None:
    noisy = (images + 0.2 * torch.randn_like(images)).clamp(0, 1)
    ours = ssim(images.double(), noisy.double())
    for index in range(len(images)):
        _, full = structural_similarity(  # type: ignore[no-untyped-call]
            images[index].double().numpy(),
            noisy[index].double().numpy(),
            channel_axis=0,
            data_range=1.0,
            gaussian_weights=True,
            sigma=1.5,
            use_sample_covariance=False,
            full=True,
        )
        # scikit-image pads the border; ours uses only full windows.
        assert float(ours[index]) == pytest.approx(full[:, 5:-5, 5:-5].mean(), abs=1e-6)


def test_identical_images_are_perfect(images: torch.Tensor) -> None:
    assert torch.allclose(ssim(images, images), torch.ones(len(images)), atol=1e-5)
    assert torch.all(psnr(images, images) == PSNR_CAP_DB)


def test_psnr_of_a_known_error() -> None:
    first = torch.zeros(1, 3, 32, 32)
    assert float(psnr(first, first + 0.1)) == pytest.approx(20.0, abs=1e-3)


def test_metrics_reject_mismatched_shapes(images: torch.Tensor) -> None:
    with pytest.raises(ValueError, match="same shape"):
        ssim(images, images[:2])
    with pytest.raises(ValueError, match="same shape"):
        psnr(images, images[:, :1])
    with pytest.raises(ValueError, match="at least"):
        ssim(images[:, :, :8, :8], images[:, :, :8, :8])


def test_bootstrap_interval_contains_the_mean() -> None:
    values = np.random.default_rng(0).normal(0.5, 0.1, 400)
    interval = bootstrap(values)
    assert interval.low < interval.mean < interval.high
    assert interval.high - interval.low == pytest.approx(4 * 0.1 / 20, rel=0.15)
    assert bootstrap(values) == interval


def test_bootstrap_rejects_empty_and_nan() -> None:
    with pytest.raises(ValueError, match="no values"):
        bootstrap([])
    with pytest.raises(ValueError, match="finite"):
        bootstrap([0.1, float("nan")])
