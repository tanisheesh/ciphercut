"""The full experiment as small, resumable units of work."""

from __future__ import annotations

import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from functools import partial
from typing import Any

import psutil
import torch

from ciphercut.ckks import DecryptionMode
from ciphercut.config import ARCHITECTURE, SEED, checkpoint_dir
from ciphercut.defences import Defence
from ciphercut.leakage import AttackBudget
from ciphercut.results import ResultStore

FULL_CUT = ARCHITECTURE.blocks + 1
GALLERY_IMAGES = 6


@dataclass(frozen=True)
class StudyPlan:
    """Fixed in docs/PROTOCOL.md before the main run."""

    budget: AttackBudget = field(default_factory=AttackBudget)
    defence_budget: AttackBudget = field(
        default_factory=lambda: AttackBudget(
            decoder_epochs=3, decoder_images=20000, inversion_steps=500
        )
    )
    defence_tune_epochs: int = 3
    defence_cuts: tuple[int, ...] = tuple(ARCHITECTURE.cuts)
    defences: tuple[Defence, ...] = field(
        default=(
            Defence("none", 0),
            Defence("noise", 0.5),
            Defence("noise", 1.0),
            Defence("noise", 2.0),
            Defence("keep", 0.5),
            Defence("keep", 0.25),
            Defence("keep", 0.125),
        )
    )
    # The two cases that decide RQ4, repeated with the full attack budget.
    full_budget_checks: tuple[tuple[int, Defence], ...] = (
        (3, Defence("noise", 0.5)),
        (4, Defence("noise", 0.5)),
    )
    cost_rounds: int = 3
    images_per_round: int = 4


def cost_name(cut: int, mode: DecryptionMode, round_number: int) -> str:
    return f"cost/cut{cut}_{mode}_round{round_number}"


def cost_config(cut: int, mode: DecryptionMode, round_number: int, images: int) -> dict[str, Any]:
    return {"cut": cut, "mode": str(mode), "round": round_number, "images": images}


def wait_for_quiet(limit_percent: float = 25.0, patience_s: float = 600.0) -> float:
    """Wait until other processes leave the CPU mostly idle; return the last reading.

    Timings are still taken after ``patience_s``. The reading is stored with them.
    """
    deadline = time.monotonic() + patience_s
    while True:
        busy = float(psutil.cpu_percent(interval=2.0))
        if busy <= limit_percent or time.monotonic() > deadline:
            return busy
        time.sleep(5)


def run_leakage(store: ResultStore, cut: int, budget: AttackBudget, force: bool = False) -> None:
    from ciphercut.data import load_splits
    from ciphercut.leakage import attack_cut
    from ciphercut.training import load_model

    name, config = f"leakage/cut{cut}", budget.as_config(ARCHITECTURE.check_cut(cut))
    if store.has(name, config) and not force:
        print(f"{name}: already done")
        return
    splits = load_splits()
    saved = checkpoint_dir() / f"decoder_cut{cut}_partial.pt"
    report, decoder, outputs = attack_cut(
        load_model(),
        cut,
        splits,
        budget,
        log=partial(_progress, f"cut {cut}"),
        resume=saved,
    )
    torch.save(decoder.state_dict(), checkpoint_dir() / f"decoder_cut{cut}.pt")
    gallery = {key: value[:GALLERY_IMAGES].clone() for key, value in outputs.items()}
    gallery["original"] = splits["test"].images[:GALLERY_IMAGES].clone()
    torch.save(gallery, checkpoint_dir() / f"gallery_cut{cut}.pt")
    store.save(name, config, report)
    saved.unlink(missing_ok=True)
    print(f"{name}: done in {report['total_seconds']:.0f} s", flush=True)


def _progress(name: str, line: str) -> None:
    print(f"{name}: {line}", flush=True)


def defence_name(cut: int, defence: Defence, full_budget: bool = False) -> str:
    return f"defence/cut{cut}_{defence.name}" + ("_full_budget" if full_budget else "")


def run_defences(store: ResultStore, plan: StudyPlan, force: bool = False) -> None:
    from ciphercut.data import load_splits
    from ciphercut.defences import evaluate_defence
    from ciphercut.training import load_model

    cases = [(cut, defence, False) for cut in plan.defence_cuts for defence in plan.defences]
    cases += [(cut, defence, True) for cut, defence in plan.full_budget_checks]
    for cut, defence, full_budget in cases:
        name = defence_name(cut, defence, full_budget)
        budget = plan.budget if full_budget else plan.defence_budget
        config = {
            **budget.as_config(cut),
            "defence": asdict(defence),
            "tune_epochs": plan.defence_tune_epochs,
        }
        if store.has(name, config) and not force:
            continue
        saved = checkpoint_dir() / f"{name.replace('/', '_')}_partial.pt"
        start = time.perf_counter()
        report = evaluate_defence(
            load_model(),
            cut,
            defence,
            load_splits(),
            budget,
            plan.defence_tune_epochs,
            log=partial(_progress, name) if full_budget else None,
            resume=saved if full_budget else None,
        )
        report["total_seconds"] = time.perf_counter() - start
        store.save(name, config, report)
        saved.unlink(missing_ok=True)
        print(f"{name}: done in {report['total_seconds']:.0f} s", flush=True)


def run_cost(
    store: ResultStore,
    cut: int,
    mode: DecryptionMode,
    round_number: int = 1,
    images: int = 4,
    force: bool = False,
) -> None:
    """One cut in this process. Each round uses different test images."""
    from ciphercut.cost import CALIBRATION_IMAGES, measure_cost
    from ciphercut.data import load_first
    from ciphercut.training import load_model

    if cut != FULL_CUT:
        ARCHITECTURE.check_cut(cut)
    name, config = cost_name(cut, mode, round_number), cost_config(cut, mode, round_number, images)
    if store.has(name, config) and not force:
        print(f"{name}: already done")
        return
    first = (round_number - 1) * images
    splits = load_first(CALIBRATION_IMAGES, first + images)
    busy = wait_for_quiet()
    report = measure_cost(load_model(), cut, splits, mode, images, first)
    report["cpu_busy_percent_before"] = busy
    store.save(name, config, report)
    print(f"{name}: {report['median_online_s']:.2f} s per image", flush=True)


def run_cost_rounds(store: ResultStore, plan: StudyPlan) -> None:
    """Interleave cuts across rounds, one process each, so peak memory is per cut.

    Full encryption sends nothing back to the server, so it needs no noise flooding.
    """
    for round_number in range(1, plan.cost_rounds + 1):
        for cut in (*ARCHITECTURE.cuts, FULL_CUT):
            modes = [DecryptionMode.STANDARD]
            if cut != FULL_CUT:
                modes.insert(0, DecryptionMode.FLOODING)
            for mode in modes:
                config = cost_config(cut, mode, round_number, plan.images_per_round)
                if store.has(cost_name(cut, mode, round_number), config):
                    continue
                command = [
                    *(sys.executable, "-m", "ciphercut.cli", "--results", str(store.root)),
                    *("cost", "--cut", str(cut), "--mode", str(mode)),
                    *("--round", str(round_number), "--images", str(plan.images_per_round)),
                ]
                subprocess.run(command, check=True)


def run_plaintext_cost(store: ResultStore, force: bool = False) -> None:
    from ciphercut.cost import measure_plaintext
    from ciphercut.data import load_first
    from ciphercut.training import load_model

    config = {"seed": SEED}
    if store.has("cost/plaintext", config) and not force:
        return
    busy = wait_for_quiet()
    report = measure_plaintext(load_model(), load_first(1, 1))
    store.save("cost/plaintext", config, {**report, "cpu_busy_percent_before": busy})
    print("cost/plaintext: done", flush=True)


def run_microbenchmarks(store: ResultStore, force: bool = False) -> None:
    from ciphercut.cost import CALIBRATION_IMAGES
    from ciphercut.data import load_first
    from ciphercut.folding import build_program
    from ciphercut.microbench import run_microbenchmark
    from ciphercut.training import load_model

    config = {"seed": SEED}
    if store.has("microbench", config) and not force:
        print("microbench: already done")
        return
    model, calibration = load_model(), load_first(CALIBRATION_IMAGES, 1)["train"].images
    programs = {cut: build_program(model, cut, calibration) for cut in range(1, FULL_CUT + 1)}
    busy = wait_for_quiet()
    report = run_microbenchmark(programs, ARCHITECTURE.slots, FULL_CUT)
    store.save("microbench", config, {**report, "cpu_busy_percent_before": busy})
    for cut, row in report["cuts"].items():
        print(f"cut {cut}: predicted {row['predicted_evaluate_s']:.2f} s", flush=True)


def run_reach(store: ResultStore, force: bool = False) -> None:
    from ciphercut.cost import CALIBRATION_IMAGES
    from ciphercut.data import load_splits
    from ciphercut.reach import measure_reach
    from ciphercut.training import load_model

    config = {"calibration_images": CALIBRATION_IMAGES}
    if store.has("reach", config) and not force:
        return
    model, splits = load_model(), load_splits()
    calibration = splits["train"].take(CALIBRATION_IMAGES)
    cuts = {
        str(cut): measure_reach(model, cut, calibration, splits["test"])
        for cut in range(1, FULL_CUT + 1)
    }
    store.save("reach", config, {"cuts": cuts})
    print("reach: done", flush=True)


def run_experiment(store: ResultStore, plan: StudyPlan) -> None:
    """Everything after training. Finished units are skipped, so it can be restarted."""
    run_microbenchmarks(store)
    run_plaintext_cost(store)
    run_cost_rounds(store, plan)
    run_reach(store)
    for cut in ARCHITECTURE.cuts:
        run_leakage(store, cut, plan.budget)
    run_defences(store, plan)
