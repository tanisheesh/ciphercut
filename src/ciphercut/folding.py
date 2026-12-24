"""Rewrite a trained polynomial CutNet as FHE-friendly linear maps and squarings."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch

from ciphercut.config import IMAGE_CHANNELS, IMAGE_SIZE
from ciphercut.model import Block, CutNet, SquareActivation
from ciphercut.packing import FloatArray, Layout, LinearMap, conv_map, dense_map

# The largest released value is mapped to this. The decrypted ciphertext has about one
# bit of headroom, so inputs up to 16x beyond the calibration range still decode.
RELEASE_TARGET = 1.0 / 16.0
RELEASE_LIMIT = 1.0


@dataclass(frozen=True)
class EncryptedStage:
    """``x -> (M x + bias)^2 + constant`` in slot order."""

    linear: LinearMap
    constant: FloatArray
    layout: Layout


@dataclass(frozen=True)
class PrefixProgram:
    """Everything the server evaluates under encryption for one cut."""

    source: Layout
    stages: tuple[EncryptedStage, ...]
    head: LinearMap | None
    release_scale: float

    @property
    def depth(self) -> int:
        return 2 * len(self.stages) + (1 if self.head is not None else 0)


def _array(tensor: torch.Tensor) -> FloatArray:
    return tensor.detach().double().numpy()


def fold_block(block: Block, scale: float = 1.0) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Fold batch norm and activation gain into the convolution.

    Returns ``(weight, bias, constant)`` with
    ``scale * block(x) = (weight * x + bias)^2 + constant``.
    """
    activation = block.activation
    if not isinstance(activation, SquareActivation):
        raise TypeError("only polynomial activations can run under CKKS")
    if block.norm.training:
        raise ValueError("switch the model to eval mode before folding")
    if scale <= 0:
        raise ValueError("scale must be positive")
    mean, variance = block.norm.running_mean, block.norm.running_var
    if mean is None or variance is None:
        raise ValueError("batch norm has no running statistics")
    inverse_std = 1.0 / np.sqrt(_array(variance) + block.norm.eps)
    gamma, beta = _array(block.norm.weight), _array(block.norm.bias)
    root = np.sqrt(_array(activation.gain) * scale)
    factor = root * gamma * inverse_std
    weight = _array(block.conv.weight) * factor[:, None, None, None]
    bias = root * (beta - gamma * inverse_std * _array(mean) + _array(activation.shift))
    return weight, bias, _array(activation.constant) * scale


def build_program(model: CutNet, cut: int, calibration: torch.Tensor) -> PrefixProgram:
    """Encrypted program for a cut. ``cut = blocks + 1`` means the whole network.

    ``calibration`` holds public images used only to choose the output scale.
    """
    arch, full = model.arch, cut == model.arch.blocks + 1
    stages_needed = arch.blocks if full else arch.check_cut(cut)
    with torch.no_grad():
        released = model(calibration) if full else model.prefix(calibration, cut)
    release_scale = RELEASE_TARGET / float(released.abs().max())
    source = Layout(IMAGE_CHANNELS, IMAGE_SIZE, IMAGE_SIZE)
    current, stages = source, []
    for number in range(1, stages_needed + 1):
        block = model.blocks[number - 1]
        assert isinstance(block, Block)
        last = number == stages_needed and not full
        weight, bias, constant = fold_block(block, release_scale if last else 1.0)
        target = Layout(arch.channels[number - 1], arch.size_after(number), IMAGE_SIZE)
        linear = conv_map(weight, bias, arch.strides[number - 1], current, target, arch.slots)
        shape = (target.channels, target.size, target.size)
        slots = target.pack(np.broadcast_to(constant[:, None, None], shape).copy(), arch.slots)
        stages.append(EncryptedStage(linear, slots, target))
        current = target
    head = None
    if full:
        weight = _array(model.head.weight) * release_scale
        head = dense_map(weight, _array(model.head.bias) * release_scale, current, arch.slots)
    return PrefixProgram(source, tuple(stages), head, release_scale)
