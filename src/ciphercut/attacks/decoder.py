"""Attack 1: a decoder network trained on (activation, image) pairs."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import torch
from torch import Tensor, nn

from ciphercut.attacks.scaling import RobustScale
from ciphercut.config import IMAGE_CHANNELS, IMAGE_SIZE
from ciphercut.data import to_float
from ciphercut.metrics import ssim

# Channel width of the decoder at each spatial resolution.
WIDTHS = {4: 256, 8: 160, 16: 96, 32: 48}
Reveal = Callable[[Tensor], Tensor]
SCALING_IMAGES = 1000


class Residual(nn.Module):
    def __init__(self, width: int) -> None:
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(width, width, 3, padding=1, bias=False),
            nn.BatchNorm2d(width),
            nn.GELU(),
            nn.Conv2d(width, width, 3, padding=1, bias=False),
            nn.BatchNorm2d(width),
        )

    def forward(self, x: Tensor) -> Tensor:
        return nn.functional.gelu(x + self.body(x))


class Decoder(nn.Module):
    """Upsample ``a_k`` step by step to a 32x32 image in [0, 1]."""

    def __init__(self, channels: int, size: int, residuals: int = 2) -> None:
        super().__init__()
        if size not in WIDTHS:
            raise ValueError(f"unsupported activation size {size}")
        self.scale = RobustScale(channels)
        layers: list[nn.Module] = [nn.Conv2d(channels, WIDTHS[size], 3, padding=1), nn.GELU()]
        while True:
            layers += [Residual(WIDTHS[size]) for _ in range(residuals)]
            if size == IMAGE_SIZE:
                break
            layers += [
                nn.Conv2d(WIDTHS[size], WIDTHS[size * 2] * 4, 3, padding=1),
                nn.PixelShuffle(2),
                nn.GELU(),
            ]
            size *= 2
            residuals = 1 if size == IMAGE_SIZE else residuals
        layers.append(nn.Conv2d(WIDTHS[IMAGE_SIZE], IMAGE_CHANNELS, 3, padding=1))
        self.body = nn.Sequential(*layers)

    def forward(self, activation: Tensor) -> Tensor:
        return torch.sigmoid(self.body(self.scale(activation)))


def reconstruction_loss(output: Tensor, target: Tensor) -> Tensor:
    """Pixel error plus the reported metric, so the attacker optimises what is measured."""
    return nn.functional.mse_loss(output, target) * 5 + 1 - ssim(output, target).mean()


def _save(path: Path, state: dict[str, Any]) -> None:
    """Write then rename, so an interruption never leaves half a file."""
    temporary = path.with_suffix(".tmp")
    torch.save(state, temporary)
    temporary.replace(path)


def train_decoder(
    reveal: Reveal,
    images: Tensor,
    epochs: int,
    seed: int,
    batch: int = 128,
    learning_rate: float = 2e-3,
    log: Callable[[str], None] | None = None,
    resume: Path | None = None,
) -> Decoder:
    """Train on public images. ``reveal`` maps images to what the server receives.

    Horizontal flips are the only augmentation. ``reveal`` is called on every batch,
    so a randomised defence draws fresh noise and the attacker adapts to it.

    With ``resume``, the state after every epoch is kept in that file, including the
    random generators, so an interrupted run ends with the same decoder. A file from
    other settings or another model is ignored.
    """
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        probe = reveal(to_float(images[:SCALING_IMAGES]))
    # Channels-last roughly doubles the speed of these convolutions on a CPU.
    decoder = Decoder(probe.shape[1], probe.shape[2]).to(memory_format=torch.channels_last)
    decoder.scale.fit(probe)
    optimiser = torch.optim.AdamW(decoder.parameters(), lr=learning_rate, weight_decay=1e-4)
    steps = epochs * -(-len(images) // batch)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, learning_rate, total_steps=steps)
    key = f"{epochs} {len(images)} {seed} {batch} {learning_rate} {float(probe.abs().mean()):.4g}"
    parts: dict[str, Any] = {"decoder": decoder, "optimiser": optimiser, "schedule": schedule}
    done = 0
    if resume is not None and resume.exists():
        state = torch.load(resume, weights_only=True)
        if state["key"] == key:
            for name, part in parts.items():
                part.load_state_dict(state[name])
            torch.set_rng_state(state["global_rng"])
            generator.set_state(state["rng"])
            done = state["epoch"]
            if log:
                log(f"decoder resumes after epoch {done}/{epochs}")
    for epoch in range(done + 1, epochs + 1):
        decoder.train()
        total = 0.0
        for index in torch.split(torch.randperm(len(images), generator=generator), batch):
            target = to_float(images[index])
            flip = torch.rand(len(index), generator=generator) < 0.5
            target = torch.where(flip.view(-1, 1, 1, 1), target.flip(3), target)
            with torch.no_grad():
                activation = reveal(target).contiguous(memory_format=torch.channels_last)
            loss = reconstruction_loss(decoder(activation), target)
            optimiser.zero_grad()
            loss.backward()  # type: ignore[no-untyped-call]
            optimiser.step()
            schedule.step()
            total += loss.item() * len(index)
        if log:
            log(f"decoder epoch {epoch}/{epochs} loss {total / len(images):.4f}")
        if resume is not None:
            state = {name: part.state_dict() for name, part in parts.items()}
            rng = {"global_rng": torch.get_rng_state(), "rng": generator.get_state()}
            _save(resume, {**state, **rng, "key": key, "epoch": epoch})
    return decoder.eval()


@torch.no_grad()
def reconstruct(decoder: Decoder, activation: Tensor, batch: int = 500) -> Tensor:
    return torch.cat([decoder(part) for part in torch.split(activation, batch)])
