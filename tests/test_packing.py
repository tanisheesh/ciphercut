from __future__ import annotations

import numpy as np
import pytest
import torch

from ciphercut.packing import (
    Layout,
    LinearMap,
    conv_map,
    dense_map,
    linear_map_from_entries,
    plan_bsgs,
)

SLOTS = 1024


def random(shape: tuple[int, ...], seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).normal(size=shape)


@pytest.mark.parametrize(
    ("in_ch", "out_ch", "size", "stride"), [(3, 4, 16, 1), (3, 8, 16, 2), (8, 16, 8, 2)]
)
def test_conv_map_matches_torch(in_ch: int, out_ch: int, size: int, stride: int) -> None:
    source, target = Layout(in_ch, size, 16), Layout(out_ch, size // stride, 16)
    weight, bias, x = (
        random((out_ch, in_ch, 3, 3)),
        random((out_ch,), 1),
        random((in_ch, size, size)),
    )
    linear = conv_map(weight, bias, stride, source, target, SLOTS)
    actual = target.unpack(linear.apply_plain(source.pack(x, SLOTS)))
    expected = torch.nn.functional.conv2d(
        torch.tensor(x)[None], torch.tensor(weight), torch.tensor(bias), stride, padding=1
    )[0].numpy()
    np.testing.assert_allclose(actual, expected, atol=1e-10)


def test_dense_map_matches_matrix_product() -> None:
    source = Layout(8, 4, 16)
    weight, bias, x = random((10, 128)), random((10,), 1), random((8, 4, 4))
    result = dense_map(weight, bias, source, SLOTS).apply_plain(source.pack(x, SLOTS))
    np.testing.assert_allclose(result[:10], weight @ x.ravel() + bias, atol=1e-10)


def test_multiplexed_layout_is_a_bijection() -> None:
    layout = Layout(16, 4, 16)
    indices = layout.all_indices().ravel()
    assert layout.gap == 4
    assert len(set(indices.tolist())) == layout.values == layout.extent


def test_bsgs_plan_covers_every_diagonal_once() -> None:
    source, target = Layout(3, 16, 16), Layout(8, 8, 16)
    linear = conv_map(random((8, 3, 3, 3)), np.zeros(8), 2, source, target, SLOTS)
    plan = plan_bsgs(linear)
    covered = [(giant + baby) % SLOTS for giant, babies in plan.groups.items() for baby in babies]
    assert sorted(covered) == sorted(linear.diagonals)
    assert plan.rotation_count < len(linear.diagonals)


def test_layout_rejects_bad_sizes() -> None:
    with pytest.raises(ValueError, match="multiple"):
        Layout(4, 5, 16)
    with pytest.raises(ValueError, match="positive"):
        Layout(0, 4, 16)


def test_pack_rejects_wrong_shape_and_overflow() -> None:
    with pytest.raises(ValueError, match="expected shape"):
        Layout(3, 16, 16).pack(np.zeros((3, 8, 8)), SLOTS)
    with pytest.raises(ValueError, match="slots"):
        Layout(5, 16, 16).pack(np.zeros((5, 16, 16)), SLOTS)


def test_conv_map_rejects_mismatches() -> None:
    source, target = Layout(3, 16, 16), Layout(4, 8, 16)
    with pytest.raises(ValueError, match="stride"):
        conv_map(random((4, 3, 3, 3)), np.zeros(4), 1, source, target, SLOTS)
    with pytest.raises(ValueError, match="odd"):
        conv_map(random((4, 3, 2, 2)), np.zeros(4), 2, source, target, SLOTS)
    with pytest.raises(ValueError, match="channels"):
        conv_map(random((4, 2, 3, 3)), np.zeros(4), 2, source, target, SLOTS)


def test_empty_linear_map_has_no_plan() -> None:
    empty = LinearMap(8, {}, np.zeros(8))
    with pytest.raises(ValueError, match="no non-zero"):
        plan_bsgs(empty)


def test_entries_need_a_full_bias() -> None:
    index = np.array([0])
    with pytest.raises(ValueError, match="bias"):
        linear_map_from_entries(8, index, index, np.ones(1), np.zeros(4))
