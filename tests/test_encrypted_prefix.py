"""Small real OpenFHE runs. These are the FHE smoke tests used in CI."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from ciphercut.ckks import CkksParams, CkksSession, DecryptionMode
from ciphercut.data import normalise
from ciphercut.folding import build_program
from ciphercut.guard import InsufficientMemoryError, PeakMemory, require_memory
from ciphercut.model import CutNet
from ciphercut.prefix import EncryptedPrefix, ToleranceError, check_tolerance, relative_error

pytestmark = pytest.mark.fhe


def test_encrypted_dot_product_matches_plaintext() -> None:
    a, b = np.arange(8) / 8, np.linspace(-1, 1, 8)
    session = CkksSession(CkksParams(depth=2, slots=8, mode=DecryptionMode.STANDARD))
    product = session.context.EvalMult(session.encrypt(a), session.encrypt(b))
    values, _ = session.decrypt(session.context.Rescale(product))
    assert values.sum() == pytest.approx(float(a @ b), abs=1e-6)


@pytest.mark.parametrize(
    ("cut", "mode"), [(1, DecryptionMode.FLOODING), (3, DecryptionMode.STANDARD)]
)
def test_encrypted_run_agrees_with_plaintext(
    tiny_model: CutNet, images: torch.Tensor, cut: int, mode: DecryptionMode
) -> None:
    program = build_program(tiny_model, cut, images)
    image = normalise(images[:1])[0].double().numpy()
    model = CutNet(tiny_model.arch)
    model.load_state_dict(tiny_model.state_dict())
    model.double().eval()
    with torch.no_grad():
        x = images[:1].double()
        expected = (model(x) if program.head else model.prefix(x, cut))[0].numpy()
    encrypted = EncryptedPrefix(program, tiny_model.arch.slots, mode)
    with PeakMemory() as memory:
        noise = None
        if mode is DecryptionMode.FLOODING:
            noise = encrypted.estimate_noise([image], memory)
        encrypted.open(noise)
        run = encrypted.run(image, expected, memory)
        encrypted.close()
    check_tolerance(run.relative_error)
    assert run.relative_error < 1e-3
    assert len(run.layers) == len(program.stages) + (program.head is not None)
    assert encrypted.setup["rotation_key_mib"] > 0


def test_library_rejects_parameters_below_128_bits() -> None:
    """The library, not this project, enforces security; make sure that stays on."""
    import openfhe as fhe

    config = fhe.CCParamsCKKSRNS()
    config.SetMultiplicativeDepth(10)
    config.SetScalingModSize(50)
    config.SetRingDim(4096)
    config.SetSecurityLevel(fhe.SecurityLevel.HEStd_128_classic)
    with pytest.raises(RuntimeError):
        fhe.GenCryptoContext(config)


def test_evaluating_without_keys_fails_clearly(tiny_model: CutNet, images: torch.Tensor) -> None:
    program = build_program(tiny_model, 1, images)
    encrypted = EncryptedPrefix(program, tiny_model.arch.slots, DecryptionMode.STANDARD)
    with PeakMemory() as memory, pytest.raises(RuntimeError, match="open"):
        encrypted.run(np.zeros((3, 32, 32)), np.zeros((4, 8, 8)), memory)


def test_tolerance_check() -> None:
    check_tolerance(0.0)
    for bad in (0.5, float("nan")):
        with pytest.raises(ToleranceError):
            check_tolerance(bad)
    with pytest.raises(ValueError, match="shape"):
        relative_error(np.zeros(3), np.zeros(4))
    with pytest.raises(ValueError, match="zero"):
        relative_error(np.zeros(3), np.zeros(3))


def test_memory_guard_fails_before_allocating() -> None:
    require_memory(1.0, "a small step", reserve_mib=0)
    with pytest.raises(InsufficientMemoryError, match="huge step needs"):
        require_memory(1e9, "huge step")
