"""Static figures drawn from the saved summary."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from ciphercut.config import ARCHITECTURE, checkpoint_dir
from ciphercut.leakage import BASELINE
from ciphercut.study import FULL_CUT

SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
ATTACK_STYLE = {
    "combined": ("Decoder, then optimisation", BLUE),
    "decoder": ("Trained decoder", ORANGE),
    "inversion": ("Optimisation only", AQUA),
}
SECOND_TICKS = (0.2, 0.5, 1, 2, 5, 10)
BLOCK_LABELS = [f"cut {cut}" for cut in ARCHITECTURE.cuts]


def _style(axes: Axes, xlabel: str, ylabel: str, title: str) -> None:
    axes.set_facecolor(SURFACE)
    axes.set_axisbelow(True)
    axes.grid(axis="y", color=GRID, linewidth=0.8)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(GRID)
    axes.tick_params(colors=MUTED, length=0)
    axes.set_xlabel(xlabel, color=MUTED)
    axes.set_ylabel(ylabel, color=MUTED)
    axes.set_title(title, loc="left", color=INK, fontsize=11, pad=12)


def _save(figure: Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=160, facecolor=SURFACE, bbox_inches="tight")
    plt.close(figure)
    return path


def combined_curve(summary: dict[str, Any], path: Path) -> Path:
    """Measured leakage against measured encrypted time: one point per cut."""
    figure, axes = plt.subplots(figsize=(7.6, 4.8))
    cuts = [str(cut) for cut in ARCHITECTURE.cuts]
    seconds = [summary["cost"][cut]["online_s"] for cut in cuts]
    worst = [summary["leakage"]["cuts"][cut]["worst"] for cut in cuts]
    means = [row["mean"] for row in worst]
    errors = [
        [row["mean"] - row["low"] for row in worst],
        [row["high"] - row["mean"] for row in worst],
    ]
    axes.plot(seconds, means, color=BLUE, linewidth=2, zorder=2)
    axes.errorbar(seconds, means, yerr=errors, fmt="none", ecolor=BLUE, linewidth=1.5, zorder=2)
    axes.scatter(seconds, means, s=70, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
    for cut, x, y in zip(cuts, seconds, means, strict=True):
        axes.annotate(f"cut {cut}", (x, y), (8, 7), textcoords="offset points", color=INK)
    full = summary["cost"][str(FULL_CUT)]["online_s"]
    axes.scatter([full], [0], s=80, marker="s", color=ORANGE, edgecolor=SURFACE, zorder=3)
    axes.annotate(
        "full encryption (no activation revealed)",
        (full, 0),
        (-10, 0),
        ha="right",
        va="center",
        textcoords="offset points",
        color=INK,
    )
    floor = summary["leakage"]["cuts"]["1"]["attacks"][BASELINE]["ssim"]["mean"]
    axes.axhline(floor, color=MUTED, linewidth=1.5, linestyle=(0, (6, 4)), zorder=1)
    axes.annotate(
        f"average-image baseline {floor:.2f}",
        (0, floor),
        (4, 5),
        xycoords=("axes fraction", "data"),
        textcoords="offset points",
        color=MUTED,
    )
    axes.set_xscale("log")
    axes.set_xticks(SECOND_TICKS, [f"{tick:g}" for tick in SECOND_TICKS])
    axes.minorticks_off()
    axes.set_ylim(-0.03, 1.05)
    _style(
        axes,
        "Encrypted compute per image, seconds (log scale)",
        "SSIM of the best reconstruction",
        "Measured leakage under these attacks against measured CKKS cost",
    )
    return _save(figure, path)


def attack_curves(summary: dict[str, Any], path: Path) -> Path:
    figure, axes = plt.subplots(figsize=(7.6, 4.6))
    x = list(ARCHITECTURE.cuts)
    rows = [summary["leakage"]["cuts"][str(cut)]["attacks"] for cut in x]
    for attack, (label, color) in ATTACK_STYLE.items():
        values = [row[attack]["ssim"] for row in rows]
        axes.fill_between(
            x,
            [v["low"] for v in values],
            [v["high"] for v in values],
            color=color,
            alpha=0.12,
            linewidth=0,
        )
        axes.plot(
            x,
            [v["mean"] for v in values],
            color=color,
            linewidth=2,
            marker="o",
            markersize=8,
            markeredgecolor=SURFACE,
            markeredgewidth=1.5,
            label=label,
        )
    floor = rows[0][BASELINE]["ssim"]["mean"]
    axes.axhline(
        floor,
        color=MUTED,
        linewidth=1.5,
        linestyle=(0, (6, 4)),
        label=f"Average image ({floor:.2f})",
        zorder=1,
    )
    axes.set_xticks(x, BLOCK_LABELS)
    axes.set_ylim(0, 1.02)
    axes.legend(frameon=False, labelcolor=INK, loc="lower left", bbox_to_anchor=(0, 0.14))
    _style(
        axes,
        "Last encrypted block",
        "SSIM, mean and 95% interval",
        "Reconstruction from the revealed activation",
    )
    return _save(figure, path)


def cost_bars(summary: dict[str, Any], path: Path) -> Path:
    figure, (left, right) = plt.subplots(1, 2, figsize=(9.6, 4.2))
    labels = [*(str(cut) for cut in ARCHITECTURE.cuts), "full"]
    rows = [summary["cost"][str(cut)] for cut in range(1, FULL_CUT + 1)]
    panels = (
        (left, [r["online_s"] for r in rows], "{:.1f}", "Seconds per image", "Encrypted compute"),
        (right, [r["peak_mib"] / 1024 for r in rows], "{:.1f}", "GiB", "Peak process memory"),
    )
    for axes, values, form, unit, title in panels:
        bars = axes.bar(labels, values, width=0.5, color=BLUE, zorder=2)
        axes.bar_label(bars, [form.format(v) for v in values], padding=3, color=INK)
        _style(axes, "Cut", unit, title)
    figure.tight_layout(w_pad=3)
    return _save(figure, path)


def defence_curves(summary: dict[str, Any], path: Path) -> Path:
    """RQ4 small multiples: leakage by cut for each family of defence."""
    rows = summary["defences"]["rows"]
    names = list(dict.fromkeys(row["defence"] for row in rows))
    families = {"Client adds noise": "noise", "Client sends fewer channels": "keep"}
    figure, panels = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True)
    ramp = {"none": MUTED}
    for axes, (title, family) in zip(panels, families.items(), strict=True):
        members = ["none", *(name for name in names if name.startswith(family))]
        ramp.update(zip(members[1:], ("#84b9f3", "#338ced", "#0e3d7e"), strict=False))
        for name in members:
            points = [row for row in rows if row["defence"] == name]
            x = [row["cut"] for row in points]
            y = [row["worst_ssim"]["mean"] for row in points]
            strength = name.split("_")[-1]
            label = "No defence" if name == "none" else f"{family} {strength}"
            axes.plot(x, y, color=ramp[name], linewidth=2, label=label, zorder=2)
            for row, height in zip(points, y, strict=True):
                axes.plot(
                    row["cut"],
                    height,
                    marker="o",
                    markersize=8,
                    zorder=3,
                    color=ramp[name] if row["keeps_accuracy"] else SURFACE,
                    markeredgecolor=ramp[name],
                    markeredgewidth=1.5,
                )
        axes.set_xticks(list(ARCHITECTURE.cuts), BLOCK_LABELS)
        axes.set_ylim(0, 1.02)
        axes.legend(frameon=False, labelcolor=INK, loc="upper right")
        _style(axes, "Last encrypted block", "SSIM of the best reconstruction", title)
    figure.text(
        0.5,
        -0.03,
        "Filled: accuracy within 2 points of the undefended model. Hollow: not.",
        ha="center",
        color=MUTED,
    )
    figure.tight_layout(w_pad=3)
    return _save(figure, path)


def reconstruction_gallery(path: Path) -> Path | None:
    """Example reconstructions, if the galleries from the leakage runs are present."""
    files = [checkpoint_dir() / f"gallery_cut{cut}.pt" for cut in ARCHITECTURE.cuts]
    if not all(file.exists() for file in files):
        return None
    galleries = [torch.load(file, weights_only=True) for file in files]
    rows = [("original", galleries[0]["original"])]
    rows += [(label, g["combined"]) for label, g in zip(BLOCK_LABELS, galleries, strict=True)]
    columns = len(rows[0][1])
    figure, grid = plt.subplots(len(rows), columns, figsize=(columns * 1.1, len(rows) * 1.15))
    for (label, pictures), axes_row in zip(rows, grid, strict=True):
        for axes, picture in zip(axes_row, pictures, strict=True):
            axes.imshow(picture.permute(1, 2, 0).clamp(0, 1).numpy(), interpolation="nearest")
            axes.set_xticks([])
            axes.set_yticks([])
            for spine in axes.spines.values():
                spine.set_visible(False)
        axes_row[0].set_ylabel(label, rotation=0, ha="right", va="center", color=INK)
    return _save(figure, path)
