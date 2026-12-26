"""Write the website's data from the saved results.

Run it from the repository root after `ciphercut report`:

    uv run python web/scripts/export_data.py

The numbers need only `results/summary.json`. The pictures need the galleries that
`ciphercut experiment` leaves in the checkpoint folder, and are kept if those are missing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import torch
from PIL import Image

from ciphercut.config import ARCHITECTURE, checkpoint_dir
from ciphercut.leakage import BASELINE
from ciphercut.study import FULL_CUT

ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = ROOT / "web" / "src" / "data" / "results.json"
PICTURES = ROOT / "web" / "public" / "rebuilt"


def _cost(summary: dict[str, Any], cut: int) -> dict[str, Any]:
    cost = summary["cost"][str(cut)]
    return {
        "seconds": cost["online_s"],
        "peakMib": cost["peak_mib"],
        "relativeError": cost["max_relative_error"],
        "checkedImages": cost["images"],
    }


def site_data(summary: dict[str, Any]) -> dict[str, Any]:
    leakage = summary["leakage"]["cuts"]
    check = next(row for row in summary["defence_checks"] if row["cut"] == 4)
    accuracy = next(
        row["accuracy"]
        for row in summary["defences"]["rows"]
        if row["cut"] == 4 and row["defence"] == check["defence"]
    )
    deepest = max(ARCHITECTURE.cuts)
    return {
        "cuts": [
            {"cut": cut, "ssim": leakage[str(cut)]["worst"]["mean"], **_cost(summary, cut)}
            for cut in ARCHITECTURE.cuts
        ],
        "full": _cost(summary, FULL_CUT),
        "averageImageSsim": leakage["1"]["attacks"][BASELINE]["ssim"]["mean"],
        "scoredImages": leakage["1"]["worst"]["count"],
        "deepestCutSpeedups": next(
            row["by_round"] for row in summary["savings"] if row["cut"] == deepest
        ),
        "plainPrefixSeconds": summary["plaintext"]["prefix_s"][str(deepest)],
        "accuracy": {name: m["test_accuracy"] for name, m in summary["models"].items()},
        "noise": {
            "cut": 4,
            "ssim": check["full_budget"]["mean"],
            "ssimWithout": check["undefended"]["mean"],
            "accuracy": accuracy,
        },
        "beyondRange": {
            "images": summary["reach"][str(deepest)]["beyond_limit"],
            "of": summary["reach"][str(deepest)]["images"],
        },
    }


def _save_strip(pictures: torch.Tensor, path: Path) -> None:
    """Put the pictures side by side at their real size of 32 pixels."""
    strip = torch.cat(list(pictures), dim=2).permute(1, 2, 0)
    pixels = (strip.clamp(0, 1) * 255).round().to(torch.uint8).numpy()
    Image.fromarray(pixels).save(path, lossless=True)


def main() -> None:
    summary = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    DATA_FILE.write_text(json.dumps(site_data(summary), indent=2) + "\n", encoding="utf-8")
    print(DATA_FILE.relative_to(ROOT))

    files = {cut: checkpoint_dir() / f"gallery_cut{cut}.pt" for cut in ARCHITECTURE.cuts}
    if not all(file.exists() for file in files.values()):
        print("no galleries found, the pictures were not changed")
        return
    for cut, file in files.items():
        gallery = torch.load(file, weights_only=True)
        _save_strip(gallery["original"], PICTURES / "original.webp")
        _save_strip(gallery["combined"], PICTURES / f"cut{cut}.webp")
    print(PICTURES.relative_to(ROOT))


if __name__ == "__main__":
    main()
