from __future__ import annotations

import pytest
import torch

from ciphercut import data
from ciphercut.config import PIXEL_MEAN
from ciphercut.data import (
    VALIDATION_IMAGES,
    augment,
    load_first,
    load_splits,
    normalise,
    split_orders,
    to_float,
)


@pytest.fixture
def fake_files(monkeypatch: pytest.MonkeyPatch) -> None:
    def read(train: bool) -> tuple[torch.Tensor, torch.Tensor]:
        count = VALIDATION_IMAGES + 300 if train else 50
        labels = torch.arange(count)
        return (labels % 256).byte().view(-1, 1, 1, 1).expand(-1, 3, 32, 32), labels

    monkeypatch.setattr(data, "_read", read)


def test_splits_are_disjoint_and_repeatable() -> None:
    orders = split_orders(50000, 10000)
    train, val = set(orders["train"].tolist()), set(orders["val"].tolist())
    assert (len(train), len(val), len(orders["test"])) == (45000, 5000, 10000)
    assert not train & val
    assert torch.equal(orders["test"], split_orders(50000, 10000)["test"])


@pytest.mark.usefixtures("fake_files")
def test_loading_a_few_images_gives_the_same_first_images() -> None:
    everything, few = load_first(None, None), load_first(10, 4)
    assert (len(few["train"]), len(few["test"])) == (10, 4)
    assert torch.equal(few["train"].images, everything["train"].images[:10])
    assert torch.equal(few["test"].labels, everything["test"].labels[:4])
    assert float(everything["train"].images.max()) <= 1.0


@pytest.mark.usefixtures("fake_files")
def test_full_splits_keep_training_images_as_bytes() -> None:
    load_splits.cache_clear()
    try:
        full, few = load_splits(), load_first(10, 4)
    finally:
        load_splits.cache_clear()
    assert full["train"].images.dtype == torch.uint8
    assert torch.equal(to_float(full["train"].images[:10]), few["train"].images)
    assert torch.equal(full["test"].images[:4], few["test"].images)


def test_to_float_leaves_floats_alone(images: torch.Tensor) -> None:
    assert to_float(images) is images
    assert float(to_float(torch.full((1, 3, 32, 32), 255, dtype=torch.uint8)).min()) == 1.0


def test_augmentation_keeps_shape_and_range(images: torch.Tensor) -> None:
    result = augment(images, torch.Generator().manual_seed(0))
    assert result.shape == images.shape
    assert float(result.min()) >= 0
    assert float(result.max()) <= 1
    assert not torch.equal(result, images)


def test_normalise_centres_the_mean_colour() -> None:
    colour = torch.tensor(PIXEL_MEAN).view(1, 3, 1, 1).expand(1, 3, 32, 32)
    assert float(normalise(colour).abs().max()) < 1e-6
