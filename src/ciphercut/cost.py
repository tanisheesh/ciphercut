"""Measure the encrypted prefix for one cut, plus the plaintext baselines."""

from __future__ import annotations

import time
from dataclasses import asdict
from statistics import median
from typing import Any

import torch

from ciphercut.ckks import DecryptionMode
from ciphercut.data import Split, normalise
from ciphercut.folding import build_program
from ciphercut.guard import PeakMemory
from ciphercut.model import CutNet
from ciphercut.prefix import MIB, TOLERANCE, EncryptedPrefix, check_tolerance

CALIBRATION_IMAGES = 2000
NOISE_IMAGES = 2
# Modelled link, not a measurement: 100 Mbit/s each way and a 40 ms round trip.
LINK_MIB_PER_S = 100e6 / 8 / MIB
ROUND_TRIP_S = 0.040
FLOAT_BYTES = 4


def measure_cost(
    model: CutNet,
    cut: int,
    splits: dict[str, Split],
    mode: DecryptionMode,
    images: int,
    first_image: int = 0,
) -> dict[str, Any]:
    """Encrypt, evaluate and decrypt ``images`` test images one at a time.

    ``cut = blocks + 1`` runs the whole network. Every image must agree with the
    plaintext network within the tolerance, or the run fails.
    """
    full = cut == model.arch.blocks + 1
    calibration = splits["train"].images[:CALIBRATION_IMAGES]
    program = build_program(model, cut, calibration)
    exact = CutNet(model.arch)
    exact.load_state_dict(model.state_dict())
    exact.double().eval()
    prefix = EncryptedPrefix(program, model.arch.slots, mode)
    runs, agree = [], 0
    with PeakMemory() as memory, torch.no_grad():
        noise = None
        if mode is DecryptionMode.FLOODING:
            public = normalise(calibration[:NOISE_IMAGES]).double().numpy()
            noise = prefix.estimate_noise(list(public), memory)
        prefix.open(noise)
        for index in range(first_image, first_image + images):
            image = splits["test"].images[index : index + 1].double()
            expected = exact(image) if full else exact.prefix(image, cut)
            plain = normalise(image)[0].numpy()
            run = prefix.run(plain, expected[0].numpy(), memory)
            check_tolerance(run.relative_error)
            output = torch.from_numpy(run.output)[None]
            logits = output if full else exact.suffix(output, cut)
            agree += int(logits.argmax() == exact(image).argmax())
            runs.append(run)
        setup = prefix.setup
        prefix.close()
    released = 0.0 if full else expected[0].numel() * FLOAT_BYTES / MIB
    records = []
    for run in runs:
        record = asdict(run)
        record.pop("output")
        record["online_s"] = run.online_s
        records.append(record)
    return {
        "cut": cut,
        "full_encryption": full,
        "setup": setup,
        "runs": records,
        "median_online_s": median(r["online_s"] for r in records),
        "max_relative_error": max(r["relative_error"] for r in records),
        "tolerance": TOLERANCE,
        "same_prediction": agree,
        "images": images,
        "start_mib": memory.start_mib,
        "peak_mib": memory.peak_mib,
        "lowest_available_mib": memory.low_water_mib,
        "released_plaintext_mib": released,
        "network_s": network_seconds(setup, released),
    }


def network_seconds(setup: dict[str, Any], released_mib: float) -> float:
    """Modelled transfer time per image. A cut adds one round trip to return ``a_k``."""
    payload = setup["input_ciphertext_mib"] + setup["output_ciphertext_mib"] + released_mib
    trips = 2 if released_mib else 1
    return float(payload / LINK_MIB_PER_S + trips * ROUND_TRIP_S)


@torch.no_grad()
def measure_plaintext(
    model: CutNet, splits: dict[str, Split], repeats: int = 200
) -> dict[str, Any]:
    """Per-image plaintext time for each prefix (split inference) and the whole network."""
    image = splits["test"].images[:1]

    def timed(cut: int | None) -> float:
        samples = []
        for _ in range(repeats):
            start = time.perf_counter()
            model(image) if cut is None else model.prefix(image, cut)
            samples.append(time.perf_counter() - start)
        return median(samples)

    return {
        "prefix_s": {str(cut): timed(cut) for cut in model.arch.cuts},
        "full_s": timed(None),
        "repeats": repeats,
    }
