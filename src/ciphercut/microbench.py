"""Phase 1: time single operations and predict every cut before running it."""

from __future__ import annotations

import time
from collections.abc import Callable
from statistics import median
from typing import Any

import numpy as np

from ciphercut.ckks import CkksParams, CkksSession, DecryptionMode
from ciphercut.folding import PrefixProgram
from ciphercut.guard import PeakMemory
from ciphercut.packing import Layout, conv_map, dense_map, plan_bsgs
from ciphercut.prefix import MIB, EncryptedPrefix

REPEATS = 7
# Resident memory of a Python process with OpenFHE loaded and no keys, in MiB.
BASE_MEMORY_MIB = 350.0


def _timed(action: Callable[[], Any]) -> float:
    samples = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        action()
        samples.append(time.perf_counter() - start)
    return median(samples)


def time_primitives(session: CkksSession, level: int) -> dict[str, float]:
    """Median seconds per operation at one ciphertext level."""
    ctx, slots = session.context, session.params.slots
    vector = np.random.default_rng(0).uniform(-0.1, 0.1, slots)
    encoded = ctx.MakeCKKSPackedPlaintext(vector, 1, level)
    ciphertext = ctx.Encrypt(session.context_public_key, encoded)
    session.generate_rotation_keys({1: level})
    digits = ctx.EvalFastRotationPrecompute(ciphertext)
    product = ctx.EvalMult(ciphertext, encoded)
    times = {
        "hoisted_rotation_s": _timed(lambda: ctx.EvalFastRotation(ciphertext, 1, digits)),
        "full_rotation_s": _timed(lambda: ctx.EvalRotate(ciphertext, 1)),
        "multiply_add_s": _timed(lambda: ctx.EvalAdd(product, ctx.EvalMult(ciphertext, encoded))),
        "encode_s": _timed(lambda: ctx.MakeCKKSPackedPlaintext(vector, 1, level)),
    }
    if level < session.params.depth:
        times["square_rescale_s"] = _timed(lambda: ctx.Rescale(ctx.EvalSquare(ciphertext)))
    session.clear_rotation_keys()
    return times


def benchmark_layers(slots: int = 8192) -> dict[str, Any]:
    """One convolution, one squaring activation and one dense layer on random weights."""
    rng = np.random.default_rng(0)
    source, target = Layout(3, 32, 32), Layout(32, 16, 32)
    conv = conv_map(
        rng.normal(size=(32, 3, 3, 3)) * 0.1, rng.normal(size=32), 2, source, target, slots
    )
    flat = Layout(64, 4, 32)
    dense = dense_map(rng.normal(size=(10, 1024)) * 0.1, rng.normal(size=10), flat, slots)
    session = CkksSession(CkksParams(depth=2, slots=slots, mode=DecryptionMode.STANDARD))
    report: dict[str, Any] = {"ring_dimension": session.ring_dimension}
    for name, linear in (("convolution", conv), ("dense", dense)):
        plan = plan_bsgs(linear)
        session.generate_rotation_keys(dict.fromkeys(plan.rotations, 0))
        vector = rng.normal(size=slots) * 0.1
        ciphertext = session.encrypt(vector)
        result, cost = session.apply_linear(ciphertext, linear, plan)
        error = np.abs(session.decrypt(result)[0] - linear.apply_plain(vector)).max()
        report[name] = {
            "evaluate_s": cost.evaluate_s,
            "encode_s": cost.encode_s,
            "rotations": cost.rotations,
            "plain_mults": cost.plain_mults,
            "max_error": float(error),
        }
        session.clear_rotation_keys()
    vector = rng.normal(size=slots) * 0.1
    result, seconds = session.square_plus(session.encrypt(vector), np.zeros(slots))
    error = np.abs(session.decrypt(result)[0] - vector**2).max()
    report["activation"] = {"evaluate_s": seconds, "max_error": float(error)}
    return report


def predict_cut(program: PrefixProgram, slots: int, mode: DecryptionMode) -> dict[str, Any]:
    """Predicted time and memory for one cut from single-operation timings."""
    prefix = EncryptedPrefix(program, slots, mode)
    noise = 5.0 if mode is DecryptionMode.FLOODING else None
    session = CkksSession(CkksParams(program.depth, slots, mode, noise))
    levels = prefix.rotation_levels()
    key_bytes = {lv: session.measure_rotation_key_bytes(lv) for lv in set(levels.values())}
    evaluate, encode = 0.0, 0.0
    for number, (linear, plan) in enumerate(zip(prefix.maps, prefix.plans, strict=True)):
        unit = time_primitives(session, 2 * number)
        babies = sum(1 for b in plan.babies if b)
        evaluate += babies * unit["hoisted_rotation_s"]
        evaluate += (plan.rotation_count - babies) * unit["full_rotation_s"]
        evaluate += len(linear.diagonals) * unit["multiply_add_s"]
        evaluate += unit.get("square_rescale_s", 0.0)
        encode += len(linear.diagonals) * unit["encode_s"]
    keys = sum(key_bytes[level] for level in levels.values()) / MIB
    return {
        "ring_dimension": session.ring_dimension,
        "depth": program.depth,
        "predicted_evaluate_s": evaluate,
        "predicted_encode_s": encode,
        "rotation_key_mib": keys,
        "predicted_peak_mib": BASE_MEMORY_MIB + keys,
    }


def run_microbenchmark(
    programs: dict[int, PrefixProgram], slots: int, full_cut: int
) -> dict[str, Any]:
    with PeakMemory() as memory:
        layers = benchmark_layers(slots)
        cuts = {}
        for cut, program in programs.items():
            mode = DecryptionMode.STANDARD if cut == full_cut else DecryptionMode.FLOODING
            cuts[str(cut)] = predict_cut(program, slots, mode)
    return {"layers": layers, "cuts": cuts, "peak_mib": memory.peak_mib}
