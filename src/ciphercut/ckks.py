"""Thin wrapper around OpenFHE's CKKS scheme. No cryptography is written here.

Parameters always use the library's 128-bit classical security table; the ring
dimension is chosen by OpenFHE, which rejects anything weaker.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

import numpy as np
import openfhe as fhe

from ciphercut.packing import BsgsPlan, FloatArray, LinearMap, plan_bsgs


class DecryptionMode(StrEnum):
    """How the client's decryption treats approximation noise.

    The client sends decrypted values back to the server, so plain CKKS decryption
    would put the server in the IND-CPA-D setting, where approximate results can
    reveal the key. ``FLOODING`` uses OpenFHE's noise-flooding mode against that.
    ``STANDARD`` suits results that never leave the client, and is also used to
    measure what flooding costs.
    """

    FLOODING = "flooding"
    STANDARD = "standard"


# OpenFHE forces 59-bit scaling primes in its 64-bit noise-flooding mode.
SCALE_BITS = {DecryptionMode.FLOODING: 59, DecryptionMode.STANDARD: 50}
FIRST_MOD_BITS = 60
# OpenFHE fixes 30-bit statistical security and one decryption query for single-key
# flooding. Padding the noise estimate adds slack for inputs that differ from the
# estimation images and for repeated queries, at the price of this many bits of precision.
NOISE_MARGIN_BITS = 10.0


@dataclass(frozen=True)
class CkksParams:
    """Everything needed to rebuild a context.

    ``noise_bits`` is the log2 error measured by an estimation run. In flooding
    mode a missing value means "this is the estimation run".
    """

    depth: int
    slots: int
    mode: DecryptionMode = DecryptionMode.FLOODING
    noise_bits: float | None = None

    def with_noise(self, noise_bits: float) -> CkksParams:
        return replace(self, noise_bits=noise_bits)


def _build_context(params: CkksParams, large_digits: int) -> Any:
    config = fhe.CCParamsCKKSRNS()
    config.SetMultiplicativeDepth(params.depth)
    config.SetScalingModSize(SCALE_BITS[params.mode])
    config.SetFirstModSize(FIRST_MOD_BITS)
    config.SetScalingTechnique(fhe.ScalingTechnique.FIXEDMANUAL)
    config.SetBatchSize(params.slots)
    config.SetNumLargeDigits(large_digits)
    config.SetSecurityLevel(fhe.SecurityLevel.HEStd_128_classic)
    if params.mode is DecryptionMode.FLOODING:
        config.SetDecryptionNoiseMode(fhe.DecryptionNoiseMode.NOISE_FLOODING_DECRYPT)
        if params.noise_bits is None:
            config.SetExecutionMode(fhe.ExecutionMode.EXEC_NOISE_ESTIMATION)
        else:
            config.SetExecutionMode(fhe.ExecutionMode.EXEC_EVALUATION)
            config.SetNoiseEstimate(params.noise_bits + NOISE_MARGIN_BITS)
    return fhe.GenCryptoContext(config)


def smallest_context(params: CkksParams) -> tuple[Any, int]:
    """Context with the smallest secure ring, then the fewest key-switching digits.

    More digits shrink the auxiliary modulus, which can halve the ring dimension;
    fewer digits give smaller keys and faster rotations. OpenFHE picks the ring for
    128-bit security in every case and rejects digit counts that do not divide well.
    """
    best: tuple[int, int, Any] | None = None
    for digits in range(2, params.depth + 2):
        try:
            context = _build_context(params, digits)
        except RuntimeError as error:
            if "SetNumLargeDigits" not in str(error):
                raise
            continue
        ring = int(context.GetRingDimension())
        if best is None or ring < best[0]:
            best = (ring, digits, context)
    if best is None:
        raise ValueError(f"no valid digit count for depth {params.depth}")
    return best[2], best[1]


@dataclass
class LayerCost:
    """Wall-clock seconds and counts for one encrypted linear map."""

    encode_s: float = 0.0
    evaluate_s: float = 0.0
    rotations: int = 0
    plain_mults: int = 0


class CkksSession:
    """One key pair and context. The secret key stays on the client side."""

    def __init__(self, params: CkksParams) -> None:
        self.params = params
        self.context, self.large_digits = smallest_context(params)
        for feature in ("PKE", "KEYSWITCH", "LEVELEDSHE"):
            self.context.Enable(getattr(fhe.PKESchemeFeature, feature))
        if self.ring_dimension // 2 < params.slots:
            raise ValueError("the secure ring dimension has fewer slots than the layout needs")
        start = time.perf_counter()
        self._keys: Any = self.context.KeyGen()
        self.context.EvalMultKeyGen(self._keys.secretKey)
        self.keygen_s = time.perf_counter() - start

    @property
    def context_public_key(self) -> Any:
        return self._keys.publicKey

    @property
    def ring_dimension(self) -> int:
        return int(self.context.GetRingDimension())

    def _signed(self, amount: int) -> int:
        amount %= self.params.slots
        return amount - self.params.slots if amount > self.params.slots // 2 else amount

    def generate_rotation_keys(self, rotations: dict[int, int]) -> float:
        """Client-side key generation for ``{rotation: level}``; returns seconds.

        A key made at a deeper level covers that level and below, and is smaller.
        """
        by_level: dict[int, list[int]] = {}
        for amount, level in rotations.items():
            if signed := self._signed(amount):
                by_level.setdefault(level, []).append(signed)
        start = time.perf_counter()
        for level in sorted(by_level):
            self.context.EvalRotateKeyGen(self._keys.secretKey, sorted(by_level[level]), level)
        return time.perf_counter() - start

    def measure_rotation_key_bytes(self, level: int) -> int:
        """Serialised size of one rotation key. Call before generating the real keys."""
        self.context.EvalRotateKeyGen(self._keys.secretKey, [1], level)
        size = self.rotation_key_bytes()
        self.clear_rotation_keys()
        return size

    def clear_rotation_keys(self) -> None:
        self.context.ClearEvalAutomorphismKeys()

    def rotation_key_bytes(self) -> int:
        return len(fhe.SerializeEvalAutomorphismKeyString(fhe.BINARY, ""))

    def relinearisation_key_bytes(self) -> int:
        return len(fhe.SerializeEvalMultKeyString(fhe.BINARY, ""))

    @staticmethod
    def ciphertext_bytes(ciphertext: Any) -> int:
        return len(fhe.Serialize(ciphertext, fhe.BINARY))

    def encrypt(self, vector: FloatArray) -> Any:
        plaintext = self.context.MakeCKKSPackedPlaintext(np.ascontiguousarray(vector))
        return self.context.Encrypt(self._keys.publicKey, plaintext)

    def decrypt(self, ciphertext: Any) -> tuple[FloatArray, float]:
        """Return the slot values and OpenFHE's log2 error estimate."""
        plaintext = self.context.Decrypt(ciphertext, self._keys.secretKey)
        plaintext.SetLength(self.params.slots)
        values = np.asarray(plaintext.GetRealPackedValue(), dtype=np.float64)
        return values, float(plaintext.GetLogError())

    def level(self, ciphertext: Any) -> int:
        return int(ciphertext.GetLevel())

    def _encode(self, vector: FloatArray, level: int) -> Any:
        return self.context.MakeCKKSPackedPlaintext(np.ascontiguousarray(vector), 1, level)

    def _rotate(self, ciphertext: Any, amount: int) -> Any:
        signed = self._signed(amount)
        return self.context.EvalRotate(ciphertext, signed) if signed else ciphertext

    def _baby_steps(self, ciphertext: Any, plan: BsgsPlan) -> dict[int, Any]:
        rotated = {0: ciphertext}
        shifts = [b for b in plan.babies if b]
        if shifts:
            digits = self.context.EvalFastRotationPrecompute(ciphertext)
            for baby in shifts:
                rotated[baby] = self.context.EvalFastRotation(ciphertext, baby, digits)
        return rotated

    def apply_linear(
        self, ciphertext: Any, linear: LinearMap, plan: BsgsPlan | None = None
    ) -> tuple[Any, LayerCost]:
        """Evaluate ``M x + bias`` and rescale. Uses one level.

        Diagonals are encoded one at a time to bound memory. A real server would
        encode them once, so encoding time is reported apart from evaluation.
        """
        plan = plan or plan_bsgs(linear)
        ctx, level, cost = self.context, self.level(ciphertext), LayerCost()
        start = time.perf_counter()
        rotated = self._baby_steps(ciphertext, plan)
        cost.evaluate_s += time.perf_counter() - start
        total: Any = None
        for giant, babies in plan.groups.items():
            inner: Any = None
            for baby in babies:
                diagonal = linear.diagonals[(giant + baby) % linear.slots]
                start = time.perf_counter()
                encoded = self._encode(np.roll(diagonal, giant), level)
                middle = time.perf_counter()
                term = ctx.EvalMult(rotated[baby], encoded)
                inner = term if inner is None else ctx.EvalAdd(inner, term)
                cost.encode_s += middle - start
                cost.evaluate_s += time.perf_counter() - middle
            start = time.perf_counter()
            inner = self._rotate(inner, giant)
            total = inner if total is None else ctx.EvalAdd(total, inner)
            cost.evaluate_s += time.perf_counter() - start
        start = time.perf_counter()
        total = ctx.Rescale(total)
        encoded_bias = self._encode(linear.bias, self.level(total))
        total = ctx.EvalAdd(total, encoded_bias)
        cost.evaluate_s += time.perf_counter() - start
        cost.rotations = plan.rotation_count
        cost.plain_mults = len(linear.diagonals)
        return total, cost

    def square_plus(self, ciphertext: Any, constant: FloatArray) -> tuple[Any, float]:
        """Evaluate ``x * x + constant`` slot-wise and rescale. Uses one level."""
        start = time.perf_counter()
        squared = self.context.Rescale(self.context.EvalSquare(ciphertext))
        result = self.context.EvalAdd(squared, self._encode(constant, self.level(squared)))
        return result, time.perf_counter() - start
