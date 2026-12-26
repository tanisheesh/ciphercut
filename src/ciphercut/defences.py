"""RQ4: cheap changes the client can make to ``a_k`` after decrypting it.

Both act on the decrypted activation, so they cost no extra encrypted work.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
from torch import Tensor, nn

from ciphercut.attacks.decoder import reconstruct, train_decoder
from ciphercut.attacks.inversion import InversionSettings, invert
from ciphercut.attacks.scaling import channel_quartiles
from ciphercut.config import SEED
from ciphercut.data import Split, augment, to_float
from ciphercut.leakage import AttackBudget, score_images
from ciphercut.model import Block, CutNet

STATISTICS_IMAGES = 5000


@dataclass(frozen=True)
class Defence:
    """``noise``: Gaussian noise in units of each channel's deviation.

    ``keep``: share of channels sent; the server fills the others with their mean.
    """

    kind: str
    strength: float

    def __post_init__(self) -> None:
        if self.kind not in ("none", "noise", "keep"):
            raise ValueError(f"unknown defence '{self.kind}'")
        if self.kind == "noise" and self.strength <= 0:
            raise ValueError("noise strength must be positive")
        if self.kind == "keep" and not 0 < self.strength < 1:
            raise ValueError("the share of kept channels must be between 0 and 1")

    @property
    def name(self) -> str:
        return "none" if self.kind == "none" else f"{self.kind}_{self.strength:g}"


class Release:
    """The defended activation the server receives."""

    def __init__(self, model: CutNet, cut: int, defence: Defence, public: Tensor) -> None:
        self.model, self.cut, self.defence = model, cut, defence
        with torch.no_grad():
            sample = model.prefix(to_float(public[:STATISTICS_IMAGES]), cut)
        self.mean = sample.mean(dim=(0, 2, 3)).view(1, -1, 1, 1)
        # From quartiles: a few extreme images would inflate an ordinary deviation.
        _, self.deviation = channel_quartiles(sample)
        self.mask = torch.ones_like(self.mean)
        if defence.kind == "keep":
            kept = max(1, round(sample.shape[1] * defence.strength))
            order = (self._importance() * self.deviation.flatten()).argsort(descending=True)
            self.mask.zero_()
            self.mask[:, order[:kept]] = 1.0

    def _importance(self) -> Tensor:
        """Size of the weights that read each channel in the next layer."""
        if self.cut < self.model.arch.blocks:
            following = self.model.blocks[self.cut]
            assert isinstance(following, Block)
            return following.conv.weight.detach().pow(2).sum(dim=(0, 2, 3)).sqrt()
        head = self.model.head.weight.detach()
        return head.view(len(head), len(self.mean.flatten()), -1).pow(2).sum(dim=(0, 2)).sqrt()

    def deterministic(self, images: Tensor) -> Tensor:
        """The release without noise: what the attacker simulates when inverting."""
        activation = self.model.prefix(images, self.cut)
        return activation * self.mask + self.mean * (1 - self.mask)

    def __call__(self, images: Tensor) -> Tensor:
        released = self.deterministic(images)
        if self.defence.kind == "noise":
            noise = torch.randn_like(released) * self.deviation * self.defence.strength
            released = released + noise
        return released


@torch.no_grad()
def defended_accuracy(model: CutNet, release: Release, split: Split) -> float:
    model.eval()
    torch.manual_seed(SEED)
    correct = 0
    for start in range(0, len(split), 1000):
        images = to_float(split.images[start : start + 1000])
        logits = model.suffix(release(images), release.cut)
        correct += int((logits.argmax(1) == split.labels[start : start + 1000]).sum())
    return correct / len(split)


def tune_suffix(model: CutNet, release: Release, train: Split, epochs: int) -> CutNet:
    """Let the server adapt its plaintext layers to the defence. The prefix is frozen."""
    tuned = CutNet(model.arch, model.relu)
    tuned.load_state_dict(model.state_dict())
    layers = nn.ModuleList([*tuned.blocks[release.cut :], tuned.head])
    torch.manual_seed(SEED)
    generator = torch.Generator().manual_seed(SEED)
    optimiser = torch.optim.AdamW(layers.parameters(), lr=1e-3, weight_decay=5e-3)
    steps = epochs * -(-len(train) // 128)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, 1e-3, total_steps=steps)
    for _ in range(epochs):
        layers.train()
        order = torch.randperm(len(train), generator=generator)
        for index in torch.split(order, 128):
            with torch.no_grad():
                released = release(augment(to_float(train.images[index]), generator))
            loss = nn.functional.cross_entropy(
                tuned.suffix(released, release.cut), train.labels[index]
            )
            optimiser.zero_grad()
            loss.backward()  # type: ignore[no-untyped-call]
            nn.utils.clip_grad_norm_(layers.parameters(), 1.0)
            optimiser.step()
            schedule.step()
    return tuned.eval()


def evaluate_defence(
    model: CutNet,
    cut: int,
    defence: Defence,
    splits: dict[str, Split],
    budget: AttackBudget,
    tune_epochs: int,
    log: Callable[[str], None] | None = None,
    resume: Path | None = None,
) -> dict[str, Any]:
    """Accuracy and adaptive reconstruction for one defence at one cut.

    The decoder is retrained on defended activations. The combined attack then
    refines its output against the noise-free simulation.
    """
    train = splits["train"].take(budget.decoder_images)
    truth = splits["test"].images[: budget.evaluation_images]
    model.requires_grad_(False)
    release = Release(model, cut, defence, train.images)
    # The server tunes on all its data, also when the attacker's budget is smaller.
    tuned = tune_suffix(model, release, splits["train"], tune_epochs)
    decoder = train_decoder(
        release, train.images, budget.decoder_epochs, SEED + cut, log=log, resume=resume
    )
    torch.manual_seed(SEED)
    with torch.no_grad():
        observed = release(truth)
    first = reconstruct(decoder, observed)
    settings = InversionSettings(steps=budget.inversion_steps)
    refined = invert(release.deterministic, observed, first, settings)
    return {
        "cut": cut,
        "defence": defence.name,
        "accuracy_untuned": defended_accuracy(model, release, splits["test"]),
        "accuracy": defended_accuracy(tuned, release, splits["test"]),
        "reconstruction": {
            "decoder": score_images(first, truth),
            "combined": score_images(refined, truth),
        },
    }
