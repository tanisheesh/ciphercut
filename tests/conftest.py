from __future__ import annotations

import pytest
import torch

from ciphercut.config import Architecture
from ciphercut.model import CutNet

TINY = Architecture(channels=(4, 8), strides=(4, 2), slots=4096)


@pytest.fixture(scope="session")
def tiny_model() -> CutNet:
    """A small untrained network with realistic batch-norm statistics."""
    torch.manual_seed(0)
    model = CutNet(TINY).train()
    with torch.no_grad():
        for _ in range(30):
            model(torch.rand(64, 3, 32, 32))
    return model.eval()


@pytest.fixture
def images() -> torch.Tensor:
    return torch.rand(6, 3, 32, 32, generator=torch.Generator().manual_seed(1))
