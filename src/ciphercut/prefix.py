"""Run an encrypted prefix end to end and record what it costs."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np

from ciphercut.ckks import CkksParams, CkksSession, DecryptionMode, LayerCost
from ciphercut.config import CLASSES
from ciphercut.folding import PrefixProgram
from ciphercut.guard import PeakMemory, require_memory
from ciphercut.packing import BsgsPlan, FloatArray, LinearMap, plan_bsgs

MIB = 1024 * 1024
# Fixed before the main run (docs/PROTOCOL.md): largest allowed |encrypted - plaintext|
# over all released values, relative to the root mean square of the plaintext activation.
TOLERANCE = 1e-2


class ToleranceError(RuntimeError):
    """Encrypted and plaintext results disagree, so timings would be meaningless."""


@dataclass
class ImageRun:
    encrypt_s: float
    evaluate_s: float
    encode_s: float
    decrypt_s: float
    relative_error: float
    layers: list[dict[str, Any]] = field(default_factory=list)
    output: FloatArray | None = None

    @property
    def online_s(self) -> float:
        """Client and server compute for one image, without one-off weight encoding."""
        return self.encrypt_s + self.evaluate_s + self.decrypt_s


class EncryptedPrefix:
    """Client and server state for one cut. Rotation keys are made once, up front."""

    def __init__(self, program: PrefixProgram, slots: int, mode: DecryptionMode) -> None:
        self.program = program
        self.slots = slots
        self.mode = mode
        maps = [stage.linear for stage in program.stages]
        if program.head is not None:
            maps.append(program.head)
        self.maps: list[LinearMap] = maps
        self.plans: list[BsgsPlan] = [plan_bsgs(linear) for linear in maps]
        self.session: CkksSession | None = None
        self.setup: dict[str, Any] = {}

    def rotation_levels(self) -> dict[int, int]:
        """Each rotation with the lowest level (most limbs) at which it is needed."""
        levels: dict[int, int] = {}
        for number, plan in enumerate(self.plans):
            for rotation in plan.rotations:
                levels.setdefault(rotation, 2 * number)
        return levels

    def open(self, noise_bits: float | None = None) -> CkksSession:
        self.close()
        params = CkksParams(self.program.depth, self.slots, self.mode, noise_bits)
        session = CkksSession(params)
        rotations = self.rotation_levels()
        sizes = {lv: session.measure_rotation_key_bytes(lv) for lv in set(rotations.values())}
        key_mib = sum(sizes[level] for level in rotations.values()) / MIB
        require_memory(key_mib, f"rotation keys for depth {self.program.depth}")
        seconds = session.generate_rotation_keys(rotations)
        self.session = session
        self.setup = {
            "mode": str(self.mode),
            "ring_dimension": session.ring_dimension,
            "large_digits": session.large_digits,
            "depth": self.program.depth,
            "noise_bits": noise_bits,
            "keygen_s": session.keygen_s + seconds,
            "rotation_keys": len(rotations),
            "rotation_key_mib": key_mib,
            "encoded_weights_mib": self.encoded_weight_mib(session.ring_dimension),
            "relinearisation_key_mib": session.relinearisation_key_bytes() / MIB,
        }
        return session

    def encoded_weight_mib(self, ring_dimension: int) -> float:
        """Memory a server would need to keep every encoded diagonal (computed, not used)."""
        limbs = sum(
            len(linear.diagonals) * (self.program.depth + 1 - 2 * number)
            for number, linear in enumerate(self.maps)
        )
        return limbs * ring_dimension * 8 / MIB

    def close(self) -> None:
        if self.session is not None:
            self.session.clear_rotation_keys()
            self.session.context.ClearStaticMapsAndVectors()
            self.session = None

    def evaluate(self, ciphertext: Any, memory: PeakMemory) -> tuple[Any, list[dict[str, Any]]]:
        """Server side: every linear map and squaring, with per-layer costs."""
        session = self._require_session()
        layers: list[dict[str, Any]] = []
        for number, (linear, plan) in enumerate(zip(self.maps, self.plans, strict=True), start=1):
            memory.check(f"encrypted layer {number}")
            level = session.level(ciphertext)
            ciphertext, cost = session.apply_linear(ciphertext, linear, plan)
            square_s = 0.0
            if number <= len(self.program.stages):
                constant = self.program.stages[number - 1].constant
                ciphertext, square_s = session.square_plus(ciphertext, constant)
            layers.append(self._layer_record(number, level, cost, square_s, memory))
        return ciphertext, layers

    @staticmethod
    def _layer_record(
        number: int, level: int, cost: LayerCost, square_s: float, memory: PeakMemory
    ) -> dict[str, Any]:
        return {
            "layer": number,
            "input_level": level,
            "square_s": square_s,
            "peak_mib": memory.peak_mib,
            **asdict(cost),
        }

    def run(self, image: FloatArray, expected: FloatArray, memory: PeakMemory) -> ImageRun:
        """Encrypt one normalised image, evaluate, decrypt, and compare with plaintext."""
        session = self._require_session()
        start = time.perf_counter()
        ciphertext = session.encrypt(self.program.source.pack(image, self.slots))
        encrypt_s = time.perf_counter() - start
        self.setup["input_ciphertext_mib"] = session.ciphertext_bytes(ciphertext) / MIB
        result, layers = self.evaluate(ciphertext, memory)
        self.setup["output_ciphertext_mib"] = session.ciphertext_bytes(result) / MIB
        start = time.perf_counter()
        slots, _ = session.decrypt(result)
        output = self.unpack(slots)
        decrypt_s = time.perf_counter() - start
        return ImageRun(
            encrypt_s=encrypt_s,
            evaluate_s=sum(x["evaluate_s"] + x["square_s"] for x in layers),
            encode_s=sum(x["encode_s"] for x in layers),
            decrypt_s=decrypt_s,
            relative_error=relative_error(output, expected),
            layers=layers,
            output=output,
        )

    def unpack(self, slots: FloatArray) -> FloatArray:
        if self.program.head is not None:
            values = slots[:CLASSES]
        else:
            values = self.program.stages[-1].layout.unpack(slots)
        return np.asarray(values / self.program.release_scale, dtype=np.float64)

    def estimate_noise(self, images: list[FloatArray], memory: PeakMemory) -> float:
        """Offline run on public images, as OpenFHE's flooding mode requires."""
        session = self.open(noise_bits=None)
        noise = []
        for image in images:
            ciphertext = session.encrypt(self.program.source.pack(image, self.slots))
            result, _ = self.evaluate(ciphertext, memory)
            noise.append(session.decrypt(result)[1])
        self.close()
        return max(noise)

    def _require_session(self) -> CkksSession:
        if self.session is None:
            raise RuntimeError("call open() before evaluating")
        return self.session


def relative_error(actual: FloatArray, expected: FloatArray) -> float:
    if actual.shape != expected.shape:
        raise ValueError(f"shape mismatch: {actual.shape} against {expected.shape}")
    rms = float(np.sqrt(np.mean(expected**2)))
    if rms == 0:
        raise ValueError("the expected activation is all zero")
    return float(np.abs(actual - expected).max()) / rms


def check_tolerance(error: float, tolerance: float = TOLERANCE) -> None:
    if not error <= tolerance:  # also catches NaN
        raise ToleranceError(f"relative error {error:.3g} exceeds the tolerance {tolerance:.3g}")
