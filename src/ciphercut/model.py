"""The target CNN: a plain chain with polynomial (or ReLU) activations."""

from __future__ import annotations

from typing import cast

import torch
from torch import Tensor, nn

from ciphercut.config import ARCHITECTURE, CLASSES, IMAGE_CHANNELS, Architecture
from ciphercut.data import normalise

# Least-squares fit of ReLU under a standard normal input, written as a(x + b)^2 + c.
INITIAL_GAIN = 0.1995
INITIAL_SHIFT = 0.5 / (2 * INITIAL_GAIN)
INITIAL_CONSTANT = INITIAL_GAIN - 0.25 / (4 * INITIAL_GAIN)


class SquareActivation(nn.Module):
    """``a (x + b)^2 + c`` per channel with ``a > 0``.

    A positive gain can be folded into the preceding convolution, so the activation
    costs exactly one ciphertext squaring, i.e. one multiplicative level.
    """

    def __init__(self, channels: int) -> None:
        super().__init__()
        raw = torch.log(torch.expm1(torch.tensor(INITIAL_GAIN)))
        self.raw_gain = nn.Parameter(raw.repeat(channels))
        self.shift = nn.Parameter(torch.full((channels,), INITIAL_SHIFT))
        self.constant = nn.Parameter(torch.full((channels,), INITIAL_CONSTANT))

    @property
    def gain(self) -> Tensor:
        return nn.functional.softplus(self.raw_gain)

    def forward(self, x: Tensor) -> Tensor:
        gain, shift, constant = (
            p.view(1, -1, 1, 1) for p in (self.gain, self.shift, self.constant)
        )
        return gain * (x + shift) ** 2 + constant


class Block(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, stride: int, relu: bool) -> None:
        super().__init__()
        self.conv = nn.Conv2d(in_channels, out_channels, 3, stride, padding=1, bias=False)
        self.norm = nn.BatchNorm2d(out_channels)
        self.activation = nn.ReLU() if relu else SquareActivation(out_channels)

    def forward(self, x: Tensor) -> Tensor:
        return cast(Tensor, self.activation(self.norm(self.conv(x))))


class CutNet(nn.Module):
    """``forward`` = ``suffix(prefix(x, k), k)`` for every cut ``k``."""

    def __init__(self, arch: Architecture = ARCHITECTURE, relu: bool = False) -> None:
        super().__init__()
        self.arch = arch
        self.relu = relu
        inputs = (IMAGE_CHANNELS, *arch.channels[:-1])
        self.blocks = nn.ModuleList(
            Block(i, o, s, relu)
            for i, o, s in zip(inputs, arch.channels, arch.strides, strict=True)
        )
        features = arch.channels[-1] * arch.size_after(arch.blocks) ** 2
        self.head = nn.Linear(features, CLASSES)

    def prefix(self, images: Tensor, cut: int) -> Tensor:
        """Activation ``a_k`` revealed to the server, from images in [0, 1]."""
        x = normalise(images)
        for block in self.blocks[: self.arch.check_cut(cut)]:
            x = block(x)
        return x

    def advance(self, activation: Tensor, cut: int, to: int) -> Tensor:
        """What the server can compute by itself: ``a_to`` from ``a_cut``."""
        if to < cut:
            raise ValueError("the server can only move forward through its layers")
        for block in self.blocks[self.arch.check_cut(cut) : self.arch.check_cut(to)]:
            activation = block(activation)
        return activation

    def suffix(self, activation: Tensor, cut: int) -> Tensor:
        last = self.advance(activation, cut, self.arch.blocks)
        return cast(Tensor, self.head(last.flatten(1)))

    def forward(self, images: Tensor) -> Tensor:
        return self.suffix(self.prefix(images, 1), 1)
