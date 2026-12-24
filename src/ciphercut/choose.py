"""Pick the cheapest cut under a leakage limit. This is a lookup over saved results."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CutPoint:
    """One option. ``leakage`` is the upper end of the interval of the worst attack."""

    cut: int
    leakage: float
    seconds: float
    full_encryption: bool = False


def choose_cut(points: list[CutPoint], max_leakage: float) -> CutPoint:
    """Cheapest option whose measured leakage stays under ``max_leakage``.

    Full encryption shows the server nothing, so with it in ``points`` there is
    always an answer.
    """
    if not 0 <= max_leakage <= 1:
        raise ValueError(f"the leakage limit is an SSIM value between 0 and 1, got {max_leakage}")
    allowed = [p for p in points if p.full_encryption or p.leakage <= max_leakage]
    if not allowed:
        raise ValueError(f"no measured option stays under {max_leakage}")
    return min(allowed, key=lambda p: (p.seconds, p.cut))
