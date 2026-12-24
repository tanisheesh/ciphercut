"""Slot layouts and diagonal decompositions for packed CKKS linear maps.

A feature map lives in one ciphertext on a fixed base grid. When a strided
convolution halves the resolution, the free grid positions are filled with
further channels ("multiplexed" packing), so no slots are wasted and no masking
level is needed. Every linear layer then becomes a list of non-zero generalised
diagonals, evaluated with the baby-step giant-step method.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]

# Relative price of a giant-step rotation against a hoisted baby-step rotation.
GIANT_STEP_COST = 2.0


@dataclass(frozen=True)
class Layout:
    """Where each (channel, row, column) value sits inside a ciphertext."""

    channels: int
    size: int
    base: int

    def __post_init__(self) -> None:
        if self.channels < 1 or self.size < 1:
            raise ValueError("channels and size must be positive")
        if self.base % self.size:
            raise ValueError(f"base grid {self.base} is not a multiple of size {self.size}")

    @property
    def gap(self) -> int:
        return self.base // self.size

    @property
    def values(self) -> int:
        return self.channels * self.size * self.size

    @property
    def extent(self) -> int:
        """Number of slots touched, counting whole base-grid blocks."""
        blocks = -(-self.channels // self.gap**2)
        return blocks * self.base * self.base

    def index(self, channel: IntArray, row: IntArray, col: IntArray) -> IntArray:
        block, sub = np.divmod(channel, self.gap**2)
        grid_row = row * self.gap + sub // self.gap
        grid_col = col * self.gap + sub % self.gap
        return np.asarray(block * self.base * self.base + grid_row * self.base + grid_col)

    def all_indices(self) -> IntArray:
        channel, row, col = np.meshgrid(
            np.arange(self.channels), np.arange(self.size), np.arange(self.size), indexing="ij"
        )
        return self.index(channel, row, col)

    def pack(self, tensor: FloatArray, slots: int) -> FloatArray:
        expected = (self.channels, self.size, self.size)
        if tensor.shape != expected:
            raise ValueError(f"expected shape {expected}, got {tensor.shape}")
        if self.extent > slots:
            raise ValueError(f"layout needs {self.extent} slots but only {slots} are available")
        packed = np.zeros(slots)
        packed[self.all_indices()] = tensor
        return packed

    def unpack(self, vector: FloatArray) -> FloatArray:
        return np.asarray(vector, dtype=np.float64)[self.all_indices()]


@dataclass(frozen=True)
class LinearMap:
    """A slots-by-slots matrix stored as {shift: diagonal}, plus a bias vector."""

    slots: int
    diagonals: dict[int, FloatArray]
    bias: FloatArray

    def apply_plain(self, vector: FloatArray) -> FloatArray:
        total = self.bias.copy()
        for shift, diagonal in self.diagonals.items():
            total += diagonal * np.roll(vector, -shift)
        return total


@dataclass(frozen=True)
class BsgsPlan:
    """Shift = giant + baby for every diagonal, grouped by giant step."""

    groups: dict[int, list[int]]
    babies: tuple[int, ...]

    @property
    def rotations(self) -> set[int]:
        return {r for r in (*self.babies, *self.groups) if r != 0}

    @property
    def rotation_count(self) -> int:
        return sum(1 for b in self.babies if b) + sum(1 for g in self.groups if g)

    @property
    def cost(self) -> float:
        giants = sum(1 for g in self.groups if g)
        return sum(1 for b in self.babies if b) + GIANT_STEP_COST * giants


def linear_map_from_entries(
    slots: int, out_index: IntArray, in_index: IntArray, weight: FloatArray, bias: FloatArray
) -> LinearMap:
    """Group matrix entries by their cyclic shift ``in - out``."""
    if bias.shape != (slots,):
        raise ValueError(f"bias must have shape ({slots},), got {bias.shape}")
    shifts = np.mod(in_index - out_index, slots)
    order = np.argsort(shifts, kind="stable")
    shifts, out_index, weight = shifts[order], out_index[order], weight[order]
    unique, starts = np.unique(shifts, return_index=True)
    bounds = np.append(starts, len(shifts))
    diagonals: dict[int, FloatArray] = {}
    for shift, start, stop in zip(unique, bounds[:-1], bounds[1:], strict=True):
        diagonal = np.zeros(slots)
        np.add.at(diagonal, out_index[start:stop], weight[start:stop])
        if np.any(diagonal):
            diagonals[int(shift)] = diagonal
    return LinearMap(slots, diagonals, bias)


def conv_map(
    weight: FloatArray, bias: FloatArray, stride: int, source: Layout, target: Layout, slots: int
) -> LinearMap:
    """Matrix of a zero-padded ``k x k`` convolution between two layouts."""
    out_ch, in_ch, kernel, kernel_w = weight.shape
    if kernel != kernel_w or kernel % 2 == 0:
        raise ValueError("only odd square kernels are supported")
    if (in_ch, out_ch) != (source.channels, target.channels):
        raise ValueError("weight channels do not match the layouts")
    if source.size != target.size * stride:
        raise ValueError("stride does not match the layout sizes")
    if max(source.extent, target.extent) > slots:
        raise ValueError("layouts do not fit into the available slots")
    co, ci, ki, kj, row, col = (
        a.ravel()
        for a in np.meshgrid(
            np.arange(out_ch),
            np.arange(in_ch),
            np.arange(kernel),
            np.arange(kernel),
            np.arange(target.size),
            np.arange(target.size),
            indexing="ij",
        )
    )
    in_row = row * stride + ki - kernel // 2
    in_col = col * stride + kj - kernel // 2
    keep = (in_row >= 0) & (in_row < source.size) & (in_col >= 0) & (in_col < source.size)
    co, ci, ki, kj, row, col = (a[keep] for a in (co, ci, ki, kj, row, col))
    out_index = target.index(co, row, col)
    in_index = source.index(ci, in_row[keep], in_col[keep])
    packed_bias = target.pack(
        np.broadcast_to(bias[:, None, None], (out_ch, target.size, target.size)).copy(), slots
    )
    return linear_map_from_entries(slots, out_index, in_index, weight[co, ci, ki, kj], packed_bias)


def dense_map(weight: FloatArray, bias: FloatArray, source: Layout, slots: int) -> LinearMap:
    """Matrix of a dense layer; outputs land in slots ``0 .. out_features - 1``."""
    out_features, in_features = weight.shape
    if in_features != source.values:
        raise ValueError(f"dense layer expects {in_features} inputs, layout has {source.values}")
    flat = source.all_indices().ravel()
    out_index = np.repeat(np.arange(out_features), in_features)
    in_index = np.tile(flat, out_features)
    packed_bias = np.zeros(slots)
    packed_bias[:out_features] = bias
    return linear_map_from_entries(slots, out_index, in_index, weight.ravel(), packed_bias)


def _signed(shift: int, slots: int) -> int:
    return shift - slots if shift >= slots // 2 else shift


def plan_bsgs(linear: LinearMap, step: int | None = None) -> BsgsPlan:
    """Choose the power-of-two baby-step window with the fewest weighted rotations."""
    if not linear.diagonals:
        raise ValueError("the linear map has no non-zero diagonals")
    if step is None:
        steps = [2**i for i in range(int(np.log2(linear.slots)) + 1)]
        return min((plan_bsgs(linear, s) for s in steps), key=lambda plan: plan.cost)
    groups: dict[int, list[int]] = {}
    babies: set[int] = set()
    for shift in linear.diagonals:
        signed = _signed(shift, linear.slots)
        baby = (signed + step // 2) % step - step // 2
        giant = (signed - baby) % linear.slots
        groups.setdefault(giant, []).append(baby)
        babies.add(baby)
    return BsgsPlan(groups, tuple(sorted(babies)))
