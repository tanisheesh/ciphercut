from __future__ import annotations

import numpy as np
import pytest
import torch

from ciphercut.config import Architecture
from ciphercut.data import normalise
from ciphercut.folding import RELEASE_TARGET, build_program, fold_block
from ciphercut.model import CutNet


@pytest.mark.parametrize("cut", [1, 2])
def test_suffix_of_prefix_is_the_whole_network(
    tiny_model: CutNet, images: torch.Tensor, cut: int
) -> None:
    with torch.no_grad():
        expected = tiny_model(images)
        actual = tiny_model.suffix(tiny_model.prefix(images, cut), cut)
    torch.testing.assert_close(actual, expected)


@pytest.mark.parametrize("cut", [1, 2, 3])
def test_folded_program_matches_the_network(
    tiny_model: CutNet, images: torch.Tensor, cut: int
) -> None:
    """Slot-level arithmetic, still in plaintext, equals the PyTorch model."""
    program = build_program(tiny_model, cut, images)
    vector = program.source.pack(normalise(images)[0].double().numpy(), tiny_model.arch.slots)
    for stage in program.stages:
        vector = stage.linear.apply_plain(vector) ** 2 + stage.constant
    with torch.no_grad():
        if program.head is None:
            expected = tiny_model.prefix(images[:1], cut)[0].numpy()
            actual = program.stages[-1].layout.unpack(vector)
        else:
            expected = tiny_model(images[:1])[0].numpy()
            actual = program.head.apply_plain(vector)[:10]
    np.testing.assert_allclose(actual / program.release_scale, expected, rtol=1e-3, atol=1e-3)
    assert np.abs(actual).max() <= RELEASE_TARGET * 1.01
    assert program.depth == {1: 2, 2: 4, 3: 5}[cut]


def test_relu_network_cannot_be_encrypted(images: torch.Tensor) -> None:
    model = CutNet(Architecture((4,), (4,), 4096), relu=True).eval()
    with pytest.raises(TypeError, match="polynomial"):
        build_program(model, 1, images)


def test_folding_needs_eval_mode_and_a_positive_scale(tiny_model: CutNet) -> None:
    fresh = CutNet(tiny_model.arch).train()
    with pytest.raises(ValueError, match="eval mode"):
        fold_block(fresh.blocks[0])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="positive"):
        fold_block(tiny_model.blocks[0], scale=0.0)  # type: ignore[arg-type]


@pytest.mark.parametrize("cut", [0, 3, -1])
def test_invalid_cuts_are_rejected(tiny_model: CutNet, images: torch.Tensor, cut: int) -> None:
    with pytest.raises(ValueError, match="cut must be"):
        tiny_model.prefix(images, cut)


def test_server_cannot_move_backwards(tiny_model: CutNet, images: torch.Tensor) -> None:
    with pytest.raises(ValueError, match="forward"):
        tiny_model.advance(tiny_model.prefix(images, 2), 2, 1)


def test_architecture_validation() -> None:
    with pytest.raises(ValueError, match="same length"):
        Architecture((4, 8), (2,))
    with pytest.raises(ValueError, match="at least one"):
        Architecture((), ())
