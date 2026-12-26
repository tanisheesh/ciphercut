"""Combine saved results into one table per question. Nothing is measured here."""

from __future__ import annotations

from statistics import median, quantiles
from typing import Any

from ciphercut.choose import CutPoint, choose_cut
from ciphercut.ckks import DecryptionMode
from ciphercut.config import ARCHITECTURE
from ciphercut.leakage import (
    BASELINE,
    RECONSTRUCTION_ATTACKS,
    depth_violations,
    weaker_than_average,
    worst_case,
)
from ciphercut.results import MissingResultError, ResultStore
from ciphercut.study import FULL_CUT, StudyPlan, cost_name, defence_name

LEAKAGE_LIMITS = (0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3)
# RQ4 calls accuracy "the same" when it is within this many points of the undefended model.
ACCURACY_MARGIN = 0.02


def summarise_cost(store: ResultStore, cut: int, mode: DecryptionMode) -> dict[str, Any]:
    """Pool every saved round of one cut."""
    rounds, number = [], 1
    while store.path(cost_name(cut, mode, number)).exists():
        rounds.append(store.load(cost_name(cut, mode, number)))
        number += 1
    if not rounds:
        raise MissingResultError(f"no saved cost for cut {cut} in {mode} mode; run 'cost' first")
    runs = [run for r in rounds for run in r["runs"]]
    online = [run["online_s"] for run in runs]
    spread = quantiles(online, n=4) if len(online) > 1 else [online[0]] * 3
    layers = [
        {
            "layer": index + 1,
            "seconds": median(
                run["layers"][index]["evaluate_s"] + run["layers"][index]["square_s"]
                for run in runs
            ),
            "rotations": runs[0]["layers"][index]["rotations"],
            "plain_mults": runs[0]["layers"][index]["plain_mults"],
        }
        for index in range(len(runs[0]["layers"]))
    ]
    client = median(run["encrypt_s"] + run["decrypt_s"] for run in runs)
    return {
        "cut": cut,
        "mode": str(mode),
        "images": len(runs),
        "online_s": median(online),
        "online_low_s": spread[0],
        "online_high_s": spread[2],
        "round_online_s": [median(run["online_s"] for run in r["runs"]) for r in rounds],
        "client_s": client,
        "encode_s": median(run["encode_s"] for run in runs),
        "keygen_s": median(r["setup"]["keygen_s"] for r in rounds),
        "network_s": rounds[0]["network_s"],
        "peak_mib": max(r["peak_mib"] for r in rounds),
        "max_relative_error": max(r["max_relative_error"] for r in rounds),
        "same_prediction": sum(r["same_prediction"] for r in rounds),
        "layers": layers,
        "setup": rounds[0]["setup"],
    }


def summarise_leakage(store: ResultStore) -> dict[str, Any]:
    reports = {cut: store.load(f"leakage/cut{cut}") for cut in ARCHITECTURE.cuts}
    rows = {}
    for cut, report in reports.items():
        reconstruction = report["reconstruction"]
        rows[str(cut)] = {
            "worst": worst_case(reports, cut),
            "attacks": {
                name: {key: reconstruction[name][key] for key in ("ssim", "psnr_db")}
                for name in (*RECONSTRUCTION_ATTACKS, BASELINE)
            },
            "attributes": report["attributes"],
            "activation_shape": report["activation_shape"],
        }
    return {
        "cuts": rows,
        "rises_with_depth": {a: depth_violations(reports, a) for a in RECONSTRUCTION_ATTACKS},
        "below_average_image": {a: weaker_than_average(reports, a) for a in RECONSTRUCTION_ATTACKS},
    }


def cut_points(leakage: dict[str, Any], costs: dict[int, dict[str, Any]]) -> list[CutPoint]:
    points = [
        CutPoint(cut, leakage["cuts"][str(cut)]["worst"]["high"], costs[cut]["online_s"])
        for cut in ARCHITECTURE.cuts
    ]
    return [*points, CutPoint(FULL_CUT, 0.0, costs[FULL_CUT]["online_s"], full_encryption=True)]


def choose_table(points: list[CutPoint]) -> list[dict[str, Any]]:
    """RQ3: the cheapest cut for each leakage limit and its saving over full encryption."""
    full = next(p for p in points if p.full_encryption)
    rows = []
    for limit in LEAKAGE_LIMITS:
        chosen = choose_cut(points, limit)
        rows.append(
            {
                "limit": limit,
                "cut": chosen.cut,
                "full_encryption": chosen.full_encryption,
                "seconds": chosen.seconds,
                "speedup": full.seconds / chosen.seconds,
            }
        )
    return rows


def savings_by_round(costs: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    """Speed-up over full encryption, pooled and within each round.

    Rounds ran at different times on a laptop, so one slow round can move the pooled ratio.
    """
    full = costs[FULL_CUT]
    rows = []
    for cut in ARCHITECTURE.cuts:
        cost = costs[cut]
        pairs = zip(full["round_online_s"], cost["round_online_s"], strict=False)
        rows.append(
            {
                "cut": cut,
                "speedup": full["online_s"] / cost["online_s"],
                "by_round": [whole / part for whole, part in pairs],
            }
        )
    return rows


def strongest(attacks: dict[str, Any]) -> tuple[str, dict[str, float]]:
    name = max(attacks, key=lambda attack: attacks[attack]["ssim"]["mean"])
    return name, attacks[name]["ssim"]


def lowest_limit(worst: dict[str, float]) -> float | None:
    """The strictest fixed limit that the upper end of the interval still meets."""
    return min((limit for limit in LEAKAGE_LIMITS if worst["high"] <= limit), default=None)


def full_budget_checks(
    store: ResultStore, plan: StudyPlan, leakage: dict[str, Any]
) -> list[dict[str, Any]]:
    """The deciding RQ4 cases under the smaller and the full attack budget."""
    rows = []
    for cut, defence in plan.full_budget_checks:
        undefended = leakage["cuts"][str(cut)]["worst"]
        small = store.load(defence_name(cut, defence))
        full = store.load(defence_name(cut, defence, full_budget=True))
        attack, worst = strongest(full["reconstruction"])
        rows.append(
            {
                "cut": cut,
                "defence": defence.name,
                "small_budget": strongest(small["reconstruction"])[1],
                "full_budget": worst,
                "attack": attack,
                "undefended": undefended,
                "limit_met": lowest_limit(worst),
                "limit_met_undefended": lowest_limit(undefended),
            }
        )
    return rows


def summarise_defences(store: ResultStore, plan: StudyPlan, base_accuracy: float) -> dict[str, Any]:
    """RQ4: for each limit, the earliest cut that meets it with and without a defence."""
    rows = []
    for cut in plan.defence_cuts:
        for defence in plan.defences:
            data = store.load(defence_name(cut, defence))
            attack, worst = strongest(data["reconstruction"])
            rows.append(
                {
                    "cut": cut,
                    "defence": defence.name,
                    "accuracy": data["accuracy"],
                    "accuracy_untuned": data["accuracy_untuned"],
                    "worst_ssim": worst,
                    "attack": attack,
                    "keeps_accuracy": data["accuracy"] >= base_accuracy - ACCURACY_MARGIN,
                }
            )
    # The server can always run its own layers forward, so a defended early cut leaks at
    # least as much as was measured for the same row; no envelope is taken across cuts here.
    earliest = []
    for limit in LEAKAGE_LIMITS:
        meets = [r for r in rows if r["worst_ssim"]["high"] <= limit and r["keeps_accuracy"]]
        plain = [r["cut"] for r in meets if r["defence"] == "none"]
        defended = [r for r in meets if r["defence"] != "none"]
        best = min(defended, key=lambda r: (r["cut"], -r["accuracy"]), default=None)
        earliest.append(
            {
                "limit": limit,
                "undefended_cut": min(plain, default=None),
                "defended_cut": best["cut"] if best else None,
                "defence": best["defence"] if best else None,
                "accuracy": best["accuracy"] if best else None,
            }
        )
    return {"rows": rows, "earliest": earliest, "accuracy_margin": ACCURACY_MARGIN}


def build_summary(store: ResultStore, plan: StudyPlan) -> dict[str, Any]:
    flooding = {c: summarise_cost(store, c, DecryptionMode.FLOODING) for c in ARCHITECTURE.cuts}
    standard = {
        c: summarise_cost(store, c, DecryptionMode.STANDARD) for c in (*ARCHITECTURE.cuts, FULL_CUT)
    }
    leakage = summarise_leakage(store)
    compared = {**flooding, FULL_CUT: standard[FULL_CUT]}
    points = cut_points(leakage, compared)
    models = {name: store.load(f"model/{name}") for name in ("polynomial", "relu")}
    accuracy = models["polynomial"]["test_accuracy"]
    return {
        "models": {
            name: {k: m[k] for k in ("test_accuracy", "val_accuracy", "epochs", "parameters")}
            for name, m in models.items()
        },
        "leakage": leakage,
        "cost": {str(c): row for c, row in compared.items()},
        "cost_without_flooding": {str(c): row for c, row in standard.items() if c != FULL_CUT},
        "plaintext": store.load("cost/plaintext"),
        "predictions": store.load("microbench"),
        "reach": store.load("reach")["cuts"],
        "choices": choose_table(points),
        "savings": savings_by_round(compared),
        "defences": summarise_defences(store, plan, accuracy),
        "defence_checks": full_budget_checks(store, plan, leakage),
    }
