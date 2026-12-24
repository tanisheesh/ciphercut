"""Memory guard: stop with a clear message before the machine runs out."""

from __future__ import annotations

import os
import threading
from types import TracebackType

import psutil

MIB = 1024 * 1024
DEFAULT_RESERVE_MIB = 600


class InsufficientMemoryError(RuntimeError):
    """Raised when an operation would leave too little free memory."""


def available_mib() -> float:
    return float(psutil.virtual_memory().available) / MIB


def require_memory(needed_mib: float, what: str, reserve_mib: float = DEFAULT_RESERVE_MIB) -> None:
    """Fail before allocating if ``needed_mib`` plus a reserve is not available."""
    free = available_mib()
    if free < needed_mib + reserve_mib:
        raise InsufficientMemoryError(
            f"{what} needs about {needed_mib:.0f} MiB plus a {reserve_mib:.0f} MiB reserve, "
            f"but only {free:.0f} MiB is available"
        )


class PeakMemory:
    """Sample this process's resident memory in a background thread.

    ``low_water_mib`` records the lowest free memory seen, so a caller can call
    :meth:`check` between steps and stop cleanly instead of being killed.
    """

    def __init__(self, interval_s: float = 0.05) -> None:
        self._interval = interval_s
        self._process = psutil.Process(os.getpid())
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self.start_mib = self.rss_mib()
        self.peak_mib = self.start_mib
        self.low_water_mib = available_mib()

    def rss_mib(self) -> float:
        return float(self._process.memory_info().rss) / MIB

    def _sample(self) -> None:
        self.peak_mib = max(self.peak_mib, self.rss_mib())
        self.low_water_mib = min(self.low_water_mib, available_mib())

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            self._sample()

    def check(self, what: str, reserve_mib: float = DEFAULT_RESERVE_MIB) -> None:
        self._sample()
        require_memory(0.0, what, reserve_mib)

    def __enter__(self) -> PeakMemory:
        self._thread.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._stop.set()
        self._thread.join()
        self._sample()
