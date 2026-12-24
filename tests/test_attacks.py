from __future__ import annotations

from pathlib import Path

import pytest
import torch

from ciphercut.attacks.attributes import (
    border_brightness,
    brightness_label,
    predict,
    quartile_edges,
    train_probe,
)
from ciphercut.attacks.decoder import Decoder, reconstruct, train_decoder
from ciphercut.attacks.inversion import InversionSettings, invert, total_variation
from ciphercut.attacks.scaling import RobustScale, channel_quartiles
from ciphercut.metrics import psnr
from ciphercut.model import CutNet


def smooth_images(count: int, seed: int) -> torch.Tensor:
    small = torch.rand(count, 3, 4, 4, generator=torch.Generator().manual_seed(seed))
    return torch.nn.functional.interpolate(small, size=32, mode="bilinear", align_corners=False)


def test_decoder_learns_to_invert_an_easy_activation() -> None:
    def reveal(x: torch.Tensor) -> torch.Tensor:
        return torch.nn.functional.avg_pool2d(x, 4)

    train, held_out = smooth_images(512, 0), smooth_images(32, 1)
    decoder = train_decoder(reveal, train, epochs=4, seed=0, batch=64)
    output = reconstruct(decoder, reveal(held_out))
    average = train.mean(0, keepdim=True).expand_as(held_out)
    assert psnr(output, held_out).mean() > psnr(average, held_out).mean() + 3


def _halve(x: torch.Tensor) -> torch.Tensor:
    return torch.nn.functional.avg_pool2d(x, 4)


def _stop_at_epoch_two(line: str) -> None:
    if "epoch 2/" in line:
        raise KeyboardInterrupt


def test_an_interrupted_decoder_ends_the_same(tmp_path: Path) -> None:
    images, path = smooth_images(64, 0), tmp_path / "partial.pt"
    whole = train_decoder(_halve, images, epochs=3, seed=0, batch=32)
    with pytest.raises(KeyboardInterrupt):
        train_decoder(
            _halve, images, epochs=3, seed=0, batch=32, log=_stop_at_epoch_two, resume=path
        )
    lines: list[str] = []
    resumed = train_decoder(
        _halve, images, epochs=3, seed=0, batch=32, log=lines.append, resume=path
    )
    assert lines[0] == "decoder resumes after epoch 1/3"
    observed = _halve(images)
    assert torch.allclose(reconstruct(whole, observed), reconstruct(resumed, observed), atol=1e-4)


def test_a_partial_decoder_from_other_settings_is_ignored(tmp_path: Path) -> None:
    images, path = smooth_images(64, 0), tmp_path / "partial.pt"
    train_decoder(_halve, images, epochs=1, seed=0, batch=32, resume=path)
    lines: list[str] = []
    train_decoder(_halve, images, epochs=1, seed=1, batch=32, log=lines.append, resume=path)
    assert len(lines) == 1
    assert "loss" in lines[0]


def test_decoder_survives_extreme_training_images() -> None:
    """Regression: two images with huge activations used to flatten every reconstruction."""

    def reveal(x: torch.Tensor) -> torch.Tensor:
        result = torch.nn.functional.avg_pool2d(x, 4)
        spike = x[:, :1, :1, :1] > 0.999
        return torch.where(spike, result * 1e4, result)

    train, held_out = smooth_images(512, 0), smooth_images(32, 1).clamp(max=0.99)
    train[[7, 300], 0, 0, 0] = 1.0
    decoder = train_decoder(reveal, train, epochs=4, seed=0, batch=64)
    average = train.mean(0, keepdim=True).expand_as(held_out)
    output = reconstruct(decoder, reveal(held_out))
    assert psnr(output, held_out).mean() > psnr(average, held_out).mean() + 3


def test_robust_scale_ignores_outliers_and_constant_channels() -> None:
    activation = torch.randn(200, 2, 8, 8, generator=torch.Generator().manual_seed(0))
    activation[:, 1] = 3.0
    activation[0, 0] = 1e6
    center, spread = channel_quartiles(activation)
    assert abs(float(center[0, 0])) < 0.05
    assert float(spread[0, 0]) == pytest.approx(1.0, abs=0.05)
    assert (float(center[0, 1]), float(spread[0, 1])) == (3.0, 1.0)


def test_robust_scale_rejects_wrong_shapes() -> None:
    scale = RobustScale(4)
    with pytest.raises(ValueError, match="another number of channels"):
        scale.fit(torch.zeros(2, 3, 8, 8))
    with pytest.raises(ValueError, match="expected activations"):
        channel_quartiles(torch.zeros(3, 8))


def test_decoder_rejects_unknown_sizes() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        Decoder(4, 5)


def test_inversion_recovers_the_input_of_a_shallow_cut(tiny_model: CutNet) -> None:
    truth = smooth_images(4, 2)
    observed = torch.nn.functional.avg_pool2d(truth, 2)
    start = torch.full_like(truth, 0.5)
    result = invert(
        lambda x: torch.nn.functional.avg_pool2d(x, 2),
        observed,
        start,
        InversionSettings(steps=300),
    )
    assert psnr(result, truth).mean() > psnr(start, truth).mean() + 8
    assert result.min() >= 0
    assert result.max() <= 1


def test_inversion_checks_batch_sizes(images: torch.Tensor) -> None:
    with pytest.raises(ValueError, match="differ"):
        invert(lambda x: x, images, images[:2], InversionSettings(steps=1))


def test_total_variation_of_a_constant_image_is_zero() -> None:
    assert torch.all(total_variation(torch.full((2, 3, 32, 32), 0.3)) == 0)


def test_brightness_ignores_the_centre() -> None:
    image = torch.zeros(1, 3, 32, 32)
    image[:, :, 4:-4, 4:-4] = 1.0
    assert float(border_brightness(image)) == pytest.approx(0.0)
    assert float(border_brightness(1 - image)) == pytest.approx(1.0, abs=1e-5)


def test_quartile_labels_are_balanced_on_training_images() -> None:
    images = smooth_images(400, 3)
    counts = torch.bincount(brightness_label(images, quartile_edges(images)), minlength=4)
    assert counts.sum() == 400
    assert counts.min() >= 95


def test_probe_reads_a_visible_attribute() -> None:
    images = smooth_images(800, 4)
    edges = quartile_edges(images)
    labels = brightness_label(images, edges)

    def reveal(x: torch.Tensor) -> torch.Tensor:
        return torch.nn.functional.avg_pool2d(x, 4)

    probe = train_probe(reveal, images, labels, classes=4, epochs=15, seed=0, batch=64)
    fresh = smooth_images(200, 5)
    accuracy = (predict(probe, reveal(fresh)) == brightness_label(fresh, edges)).float().mean()
    assert accuracy > 0.5
    with pytest.raises(ValueError, match="differ"):
        train_probe(reveal, images, labels[:3], classes=4, epochs=1, seed=0)
