"""A made-up result store with the real file layout, for testing the reporting code only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ciphercut.ckks import DecryptionMode
from ciphercut.config import ARCHITECTURE
from ciphercut.results import ResultStore
from ciphercut.study import FULL_CUT, StudyPlan, cost_config, cost_name, defence_name


def interval(mean: float) -> dict[str, float | int]:
    return {"mean": mean, "low": mean - 0.01, "high": mean + 0.01, "count": 10}


def leakage_report(cut: int, decoder: float, inversion: float, combined: float) -> dict[str, Any]:
    ssims = {
        "average_image": 0.1,
        "decoder": decoder,
        "inversion": inversion,
        "combined": combined,
    }
    share = interval(0.5)
    return {
        "cut": cut,
        "activation_shape": [32, 16, 16],
        "reconstruction": {
            name: {"ssim": interval(value), "psnr_db": interval(20.0), "ssim_per_image": [value]}
            for name, value in ssims.items()
        },
        "attributes": {
            "class": {"baseline": 0.1, "probe": share, "model_output": share},
            "brightness": {"baseline": 0.25, "probe": share, "decoder_output": share},
        },
    }


def cost_report(cut: int, seconds: float) -> dict[str, Any]:
    layers = min(cut, ARCHITECTURE.blocks) + (cut == FULL_CUT)
    layer = {"evaluate_s": seconds / layers, "square_s": 0.0, "rotations": 5, "plain_mults": 9}
    run = {
        "encrypt_s": 0.0,
        "decrypt_s": 0.0,
        "encode_s": 1.0,
        "online_s": seconds,
        "layers": [layer] * layers,
    }
    return {
        "cut": cut,
        "runs": [run, run],
        "setup": {
            "depth": 2 * cut,
            "ring_dimension": 16384,
            "keygen_s": 1.0,
            "rotation_key_mib": 10.0,
            "input_ciphertext_mib": 1.0,
            "output_ciphertext_mib": 0.5,
        },
        "peak_mib": 1000.0,
        "network_s": 0.2,
        "max_relative_error": 1e-5,
        "same_prediction": 2,
        "images": 2,
    }


def fill(root: Path) -> ResultStore:
    store, plan = ResultStore(root), StudyPlan()
    for name in ("polynomial", "relu"):
        model = {"test_accuracy": 0.7, "val_accuracy": 0.7, "epochs": 1, "parameters": 1000}
        store.save(f"model/{name}", {}, model)
    for cut in ARCHITECTURE.cuts:
        value = 1.0 - 0.15 * cut
        store.save(f"leakage/cut{cut}", {}, leakage_report(cut, value, value - 0.1, value + 0.02))
        for defence in plan.defences:
            attacks = {k: {"ssim": interval(value - 0.1)} for k in ("decoder", "combined")}
            row: dict[str, Any] = {
                "accuracy": 0.69,
                "accuracy_untuned": 0.6,
                "reconstruction": attacks,
            }
            store.save(f"defence/cut{cut}_{defence.name}", {}, row)
    for cut, defence in plan.full_budget_checks:
        stronger = {k: {"ssim": interval(0.9 - 0.1 * cut)} for k in ("decoder", "combined")}
        store.save(defence_name(cut, defence, True), {}, {"reconstruction": stronger})
    for cut in range(1, FULL_CUT + 1):
        for mode in DecryptionMode:
            name = cost_name(cut, mode, 1)
            store.save(name, cost_config(cut, mode, 1, 2), cost_report(cut, float(cut)))
    prefix = {str(cut): 0.001 * cut for cut in ARCHITECTURE.cuts}
    store.save("cost/plaintext", {}, {"prefix_s": prefix, "full_s": 0.006})
    guess = {"predicted_evaluate_s": 1.0, "predicted_peak_mib": 900.0}
    store.save("microbench", {}, {"cuts": {str(c): guess for c in range(1, FULL_CUT + 1)}})
    reach = {
        "calibration_max": 2.0,
        "limit": 32.0,
        "test_median": 1.0,
        "test_max": 40.0,
        "beyond_limit": 1,
        "images": 10000,
    }
    store.save("reach", {}, {"cuts": {str(c): reach for c in range(1, FULL_CUT + 1)}})
    return store
