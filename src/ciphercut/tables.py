"""Render the saved summary as Markdown, so no number is typed by hand."""

from __future__ import annotations

from typing import Any

from ciphercut.config import ARCHITECTURE
from ciphercut.leakage import BASELINE, RECONSTRUCTION_ATTACKS
from ciphercut.study import FULL_CUT


def table(header: list[str], rows: list[list[str]]) -> str:
    if any(len(row) != len(header) for row in rows):
        raise ValueError("every row needs one cell per column")
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def _interval(value: dict[str, float], digits: int = 3) -> str:
    return f"{value['mean']:.{digits}f} [{value['low']:.{digits}f}, {value['high']:.{digits}f}]"


def _limit(value: float | None) -> str:
    return "none" if value is None else f"{value:.1f}"


def _cut_label(cut: int) -> str:
    return "full encryption" if cut == FULL_CUT else str(cut)


def model_table(summary: dict[str, Any]) -> str:
    rows = [
        [name, f"{m['test_accuracy']:.2%}", f"{m['val_accuracy']:.2%}", f"{m['parameters']:,}"]
        for name, m in summary["models"].items()
    ]
    return table(["Activation", "Test accuracy", "Validation accuracy", "Parameters"], rows)


def leakage_table(summary: dict[str, Any]) -> str:
    rows = []
    for cut in ARCHITECTURE.cuts:
        row = summary["leakage"]["cuts"][str(cut)]
        attacks, worst = row["attacks"], row["worst"]
        rows.append(
            [
                str(cut),
                "x".join(str(n) for n in row["activation_shape"]),
                *(_interval(attacks[name]["ssim"]) for name in RECONSTRUCTION_ATTACKS),
                f"{attacks[BASELINE]['ssim']['mean']:.3f}",
                f"**{worst['mean']:.3f}** ({worst['attack']}, cut {worst['source_cut']})",
                f"{attacks[worst['attack']]['psnr_db']['mean']:.1f}",
            ]
        )
    header = ["Cut", "Activation", "Decoder SSIM", "Optimisation SSIM", "Combined SSIM"]
    return table([*header, "Average image", "Worst case", "PSNR of that attack, dB"], rows)


def attribute_table(summary: dict[str, Any]) -> str:
    rows = []
    for cut in ARCHITECTURE.cuts:
        a = summary["leakage"]["cuts"][str(cut)]["attributes"]
        cells = [
            a["class"]["probe"],
            a["class"]["model_output"],
            a["brightness"]["probe"],
            a["brightness"]["decoder_output"],
        ]
        rows.append([str(cut), *(f"{c['mean']:.1%}" for c in cells)])
    first = summary["leakage"]["cuts"]["1"]["attributes"]
    rows.append(
        ["baseline"]
        + [f"{first['class']['baseline']:.1%}"] * 2
        + [f"{first['brightness']['baseline']:.1%}"] * 2
    )
    return table(
        [
            "Cut",
            "Class, probe",
            "Class, server's own output",
            "Brightness, probe",
            "Brightness, from reconstruction",
        ],
        rows,
    )


def cost_table(summary: dict[str, Any]) -> str:
    rows = []
    for cut in range(1, FULL_CUT + 1):
        c = summary["cost"][str(cut)]
        s = c["setup"]
        rows.append(
            [
                _cut_label(cut),
                str(s["depth"]),
                f"{s['ring_dimension']:,}",
                f"{c['online_s']:.2f} [{c['online_low_s']:.2f}, {c['online_high_s']:.2f}]",
                f"{c['encode_s']:.2f}",
                f"{c['keygen_s']:.2f}",
                f"{s['rotation_key_mib']:,.0f}",
                f"{s['input_ciphertext_mib']:.2f} / {s['output_ciphertext_mib']:.2f}",
                f"{c['network_s']:.2f}",
                f"{c['peak_mib']:,.0f}",
                f"{c['max_relative_error']:.1e}",
                f"{c['same_prediction']}/{c['images']}",
            ]
        )
    return table(
        [
            "Cut",
            "Depth",
            "Ring",
            "Online s, median [quartiles]",
            "Encode s",
            "Keygen s",
            "Rotation keys MiB",
            "Ciphertext in / out MiB",
            "Network s (modelled)",
            "Peak MiB",
            "Max relative error",
            "Same class",
        ],
        rows,
    )


def baseline_table(summary: dict[str, Any]) -> str:
    """Encrypted prefix against the three baselines."""
    plain, full = summary["plaintext"], summary["cost"][str(FULL_CUT)]["online_s"]
    rows = [
        ["Plaintext inference", "the image itself", f"{plain['full_s'] * 1000:.2f} ms", "1.000"]
    ]
    for cut in ARCHITECTURE.cuts:
        ssim = f"{summary['leakage']['cuts'][str(cut)]['worst']['mean']:.3f}"
        split_ms = plain["prefix_s"][str(cut)] * 1000
        seconds = summary["cost"][str(cut)]["online_s"]
        rows.append([f"Split inference, cut {cut}", f"a_{cut}", f"{split_ms:.2f} ms", ssim])
        rows.append([f"Encrypted prefix, cut {cut}", f"a_{cut}", f"{seconds:.2f} s", ssim])
    rows.append(["Full encryption (measured)", "nothing", f"{full:.2f} s", "none revealed"])
    return table(["Option", "Server sees", "Prefix compute per image", "Worst measured SSIM"], rows)


def prediction_table(summary: dict[str, Any]) -> str:
    rows = []
    for cut in range(1, FULL_CUT + 1):
        guess = summary["predictions"]["cuts"][str(cut)]
        actual = summary["cost"][str(cut)]
        measured = sum(layer["seconds"] for layer in actual["layers"])
        rows.append(
            [
                _cut_label(cut),
                f"{guess['predicted_evaluate_s']:.2f}",
                f"{measured:.2f}",
                f"{guess['predicted_peak_mib']:,.0f}",
                f"{actual['peak_mib']:,.0f}",
            ]
        )
    header = ["Cut", "Predicted server s", "Measured server s", "Predicted MiB", "Peak MiB"]
    return table(header, rows)


def reach_table(summary: dict[str, Any]) -> str:
    rows = [
        [
            _cut_label(cut),
            f"{r['calibration_max']:.1f}",
            f"{r['test_median']:.1f}",
            f"{r['test_max']:.1f}",
            f"{r['limit']:.0f}",
            f"{r['beyond_limit']} of {r['images']:,}",
        ]
        for cut, r in ((c, summary["reach"][str(c)]) for c in range(1, FULL_CUT + 1))
    ]
    header = ["Cut", "Largest on calibration images", "Median test image", "Largest test image"]
    return table([*header, "Limit", "Test images beyond it"], rows)


def flooding_table(summary: dict[str, Any]) -> str:
    rows = []
    for cut in ARCHITECTURE.cuts:
        safe, plain = summary["cost"][str(cut)], summary["cost_without_flooding"][str(cut)]
        rows.append(
            [
                str(cut),
                f"{safe['online_s']:.2f}",
                f"{plain['online_s']:.2f}",
                f"{safe['setup']['rotation_key_mib']:,.0f}",
                f"{plain['setup']['rotation_key_mib']:,.0f}",
            ]
        )
    return table(
        [
            "Cut",
            "Online s, flooding",
            "Online s, without",
            "Keys MiB, flooding",
            "Keys MiB, without",
        ],
        rows,
    )


def choice_table(summary: dict[str, Any]) -> str:
    rows = [
        [
            f"{row['limit']:.1f}",
            _cut_label(row["cut"]),
            f"{row['seconds']:.2f}",
            f"{row['speedup']:.1f}x",
        ]
        for row in summary["choices"]
    ]
    return table(["SSIM limit", "Cheapest cut", "Online s", "Faster than full encryption"], rows)


def savings_table(summary: dict[str, Any]) -> str:
    rows = [
        [
            str(row["cut"]),
            f"{row['speedup']:.1f}x",
            ", ".join(f"{ratio:.2f}x" for ratio in row["by_round"]),
        ]
        for row in summary["savings"]
    ]
    return table(["Cut", "Faster than full encryption, pooled", "Within each round"], rows)


def defence_table(summary: dict[str, Any]) -> str:
    rows = [
        [
            str(row["cut"]),
            row["defence"],
            f"{row['accuracy']:.2%}",
            "yes" if row["keeps_accuracy"] else "no",
            _interval(row["worst_ssim"]),
            row["attack"],
        ]
        for row in summary["defences"]["rows"]
    ]
    return table(
        ["Cut", "Defence", "Accuracy after tuning", "Within 2 points", "Worst SSIM", "Attack"], rows
    )


def check_table(summary: dict[str, Any]) -> str:
    rows = [
        [
            str(row["cut"]),
            row["defence"],
            _interval(row["small_budget"]),
            f"{_interval(row['full_budget'])} ({row['attack']})",
            _limit(row["limit_met"]),
            _interval(row["undefended"]),
            _limit(row["limit_met_undefended"]),
        ]
        for row in summary["defence_checks"]
    ]
    header = [
        "Cut",
        "Defence",
        "Smaller budget",
        "Full budget",
        "Lowest limit met",
        "No defence, full budget",
        "Lowest limit met, no defence",
    ]
    return table(header, rows)


def earliest_table(summary: dict[str, Any]) -> str:
    rows = [
        [
            f"{row['limit']:.1f}",
            str(row["undefended_cut"] or "none"),
            str(row["defended_cut"] or "none"),
            str(row["defence"] or "-"),
            f"{row['accuracy']:.2%}" if row["accuracy"] else "-",
        ]
        for row in summary["defences"]["earliest"]
    ]
    return table(
        ["SSIM limit", "Earliest cut, no defence", "Earliest cut, defended", "Defence", "Accuracy"],
        rows,
    )
