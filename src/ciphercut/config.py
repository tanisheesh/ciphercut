"""Paths, seeds and the fixed description of the study."""

from __future__ import annotations

import os
import platform
import subprocess
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import psutil

SEED = 20261224
IMAGE_SIZE = 32
IMAGE_CHANNELS = 3
CLASSES = 10
# Channel means and deviations of the CIFAR-10 training split; public constants.
PIXEL_MEAN = (0.4914, 0.4822, 0.4465)
PIXEL_STD = (0.2470, 0.2435, 0.2616)


@dataclass(frozen=True)
class Architecture:
    """A plain chain of ``conv 3x3 -> batch norm -> activation`` blocks and one dense layer."""

    channels: tuple[int, ...] = (32, 32, 64, 64, 64)
    strides: tuple[int, ...] = (2, 1, 2, 1, 2)
    slots: int = 8192

    def __post_init__(self) -> None:
        if len(self.channels) != len(self.strides):
            raise ValueError("channels and strides must have the same length")
        if not self.channels:
            raise ValueError("at least one block is needed")

    @property
    def blocks(self) -> int:
        return len(self.channels)

    @property
    def cuts(self) -> range:
        """Valid cut points: the server sees the activation after block ``k``."""
        return range(1, self.blocks + 1)

    def size_after(self, cut: int) -> int:
        size = IMAGE_SIZE
        for stride in self.strides[:cut]:
            size //= stride
        return size

    def check_cut(self, cut: int) -> int:
        if cut not in self.cuts:
            raise ValueError(f"cut must be between 1 and {self.blocks}, got {cut}")
        return cut


ARCHITECTURE = Architecture()


def home_dir() -> Path:
    """Where data and checkpoints live. Override with ``CIPHERCUT_HOME``."""
    return Path(os.environ.get("CIPHERCUT_HOME", Path.home() / "ciphercut"))


def data_dir() -> Path:
    return home_dir() / "data"


def checkpoint_dir() -> Path:
    path = home_dir() / "ckpt"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _package_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "missing"


def _git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
            cwd=Path(__file__).parent,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _cpu_name() -> str:
    fallback = platform.processor() or "unknown"
    try:
        lines = Path("/proc/cpuinfo").read_text().splitlines()
    except OSError:
        return fallback
    names = (line.split(":", 1)[1].strip() for line in lines if line.startswith("model name"))
    return next(names, fallback)


def environment() -> dict[str, Any]:
    """Machine and version details stored with every result."""
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu": _cpu_name(),
        "threads": psutil.cpu_count(),
        "memory_mib": round(psutil.virtual_memory().total / 2**20),
        "load_average": [round(x, 2) for x in os.getloadavg()],
        "openfhe": _package_version("openfhe"),
        "torch": _package_version("torch"),
        "numpy": _package_version("numpy"),
        "ciphercut": _package_version("ciphercut"),
        "commit": _git_commit(),
        "seed": SEED,
    }
