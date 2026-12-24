"""Run every attack at one cut and summarise the worst case."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any

import torch
from torch import Tensor

from ciphercut.attacks.attributes import (
    QUARTILES,
    brightness_label,
    predict,
    quartile_edges,
    train_probe,
)
from ciphercut.attacks.decoder import Decoder, Reveal, reconstruct, train_decoder
from ciphercut.attacks.inversion import InversionSettings, invert
from ciphercut.config import CLASSES, SEED
from ciphercut.data import Split, to_float
from ciphercut.metrics import bootstrap, psnr, ssim
from ciphercut.model import CutNet

RECONSTRUCTION_ATTACKS = ("decoder", "inversion", "combined")
BASELINE = "average_image"
# Raise when an attack changes, so results from the older attack are measured again.
ATTACK_VERSION = 2


@dataclass(frozen=True)
class AttackBudget:
    """Attacker effort. The same budget is used at every cut."""

    decoder_epochs: int = 8
    decoder_images: int = 45000
    probe_epochs: int = 6
    inversion_steps: int = 1500
    evaluation_images: int = 500

    def as_config(self, cut: int) -> dict[str, Any]:
        return {"cut": cut, "attack_version": ATTACK_VERSION, **asdict(self)}


QUICK_BUDGET = AttackBudget(1, 2000, 1, 100, 32)


def score_images(output: Tensor, truth: Tensor) -> dict[str, Any]:
    similarity, decibels = ssim(output, truth), psnr(output, truth)
    return {
        "ssim": bootstrap(similarity.numpy()).as_dict(),
        "psnr_db": bootstrap(decibels.numpy()).as_dict(),
        "ssim_per_image": [round(v, 4) for v in similarity.tolist()],
    }


def _share_correct(predicted: Tensor, labels: Tensor) -> dict[str, float | int]:
    return bootstrap((predicted == labels).double().numpy()).as_dict()


def reconstruction_attacks(
    forward: Reveal,
    observed: Tensor,
    truth: Tensor,
    average: Tensor,
    decoder: Decoder,
    steps: int,
) -> tuple[dict[str, Any], dict[str, Tensor]]:
    """Decoder, inversion from the average image, and inversion started at the decoder output."""
    start = average.expand_as(truth)
    settings = InversionSettings(steps=steps)
    outputs = {BASELINE: start, "decoder": reconstruct(decoder, observed)}
    outputs["inversion"] = invert(forward, observed, start, settings)
    outputs["combined"] = invert(forward, observed, outputs["decoder"], settings)
    return {name: score_images(image, truth) for name, image in outputs.items()}, outputs


def average_image(images: Tensor) -> Tensor:
    total = sum(to_float(p).double().sum(0, keepdim=True) for p in torch.split(images, 1000))
    return (torch.as_tensor(total) / len(images)).float()


def attribute_attacks(
    model: CutNet, cut: int, splits: dict[str, Split], decoder: Decoder, budget: AttackBudget
) -> dict[str, Any]:
    """Class label and background brightness, over the whole test split.

    ``model_output`` is what the server learns by simply finishing the inference.
    ``decoder_output`` measures brightness on the reconstructed image.
    """
    train, test = splits["train"].take(budget.decoder_images), splits["test"]
    edges = quartile_edges(train.images)
    truth = brightness_label(test.images, edges)

    def reveal(x: Tensor) -> Tensor:
        return model.prefix(x, cut)

    with torch.no_grad():
        parts = torch.split(test.images, 1000)
        observed = torch.cat([reveal(part) for part in parts])
        logits = torch.cat([model.suffix(part, cut) for part in torch.split(observed, 1000)])
    epochs = budget.probe_epochs
    class_probe = train_probe(reveal, train.images, train.labels, CLASSES, epochs, SEED)
    labels = brightness_label(train.images, edges)
    light_probe = train_probe(reveal, train.images, labels, QUARTILES, epochs, SEED)
    rebuilt = brightness_label(reconstruct(decoder, observed), edges)
    majority = torch.bincount(truth, minlength=QUARTILES).max().item() / len(truth)
    return {
        "class": {
            "baseline": 1 / CLASSES,
            "probe": _share_correct(predict(class_probe, observed), test.labels),
            "model_output": _share_correct(logits.argmax(1), test.labels),
        },
        "brightness": {
            "baseline": majority,
            "probe": _share_correct(predict(light_probe, observed), truth),
            "decoder_output": _share_correct(rebuilt, truth),
        },
    }


def attack_cut(
    model: CutNet,
    cut: int,
    splits: dict[str, Split],
    budget: AttackBudget,
    log: Callable[[str], None] | None = None,
    resume: Path | None = None,
) -> tuple[dict[str, Any], Decoder, dict[str, Tensor]]:
    """All attacks at one cut. Test images are used only to score the attacks.

    ``resume`` is where an interrupted decoder training is kept.
    """
    start = time.perf_counter()
    train = splits["train"].take(budget.decoder_images)
    truth = splits["test"].images[: budget.evaluation_images]

    def reveal(x: Tensor) -> Tensor:
        return model.prefix(x, cut)

    model.requires_grad_(False)
    resumed = resume is not None and resume.exists()
    decoder = train_decoder(
        reveal, train.images, budget.decoder_epochs, SEED + cut, log=log, resume=resume
    )
    decoder_seconds = time.perf_counter() - start
    with torch.no_grad():
        observed = reveal(truth)
    average = average_image(train.images)
    scores, outputs = reconstruction_attacks(
        reveal, observed, truth, average, decoder, budget.inversion_steps
    )
    attributes = attribute_attacks(model, cut, splits, decoder, budget)
    report = {
        "cut": cut,
        "activation_shape": list(observed.shape[1:]),
        "reconstruction": scores,
        "attributes": attributes,
        "decoder_parameters": sum(p.numel() for p in decoder.parameters()),
        # After an interruption, both times cover only the last process.
        "decoder_resumed": resumed,
        "decoder_seconds": decoder_seconds,
        "total_seconds": time.perf_counter() - start,
    }
    return report, decoder, outputs


def worst_case(reports: dict[int, dict[str, Any]], cut: int) -> dict[str, Any]:
    """Strongest measured reconstruction available to a server that holds ``a_cut``.

    The server can compute every later activation itself, so an attack that works at
    a deeper cut also works here. ``source_cut`` says which activation it used.
    """
    if cut not in reports:
        raise KeyError(f"no leakage report for cut {cut}")
    best: dict[str, Any] | None = None
    for later in sorted(c for c in reports if c >= cut):
        for attack in RECONSTRUCTION_ATTACKS:
            interval = reports[later]["reconstruction"][attack]["ssim"]
            if best is None or interval["mean"] > best["mean"]:
                best = {**interval, "attack": attack, "source_cut": later}
    assert best is not None
    return best


def depth_violations(reports: dict[int, dict[str, Any]], attack: str) -> list[int]:
    """Cuts where an attack does better than at the previous cut, beyond the intervals."""
    cuts = sorted(reports)
    found = []
    for earlier, later in pairwise(cuts):
        before = reports[earlier]["reconstruction"][attack]["ssim"]
        after = reports[later]["reconstruction"][attack]["ssim"]
        if after["low"] > before["high"]:
            found.append(later)
    return found


def weaker_than_average(reports: dict[int, dict[str, Any]], attack: str) -> list[int]:
    """Cuts where an attack loses to the average image: it failed, the cut did not protect."""
    return [
        cut
        for cut, report in sorted(reports.items())
        if report["reconstruction"][attack]["ssim"]["high"]
        < report["reconstruction"][BASELINE]["ssim"]["mean"]
    ]
