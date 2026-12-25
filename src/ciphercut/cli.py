"""Measure what an encrypted neural-network prefix costs and what it still leaks."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from ciphercut import __version__
from ciphercut.ckks import DecryptionMode
from ciphercut.config import ARCHITECTURE
from ciphercut.guard import InsufficientMemoryError
from ciphercut.leakage import QUICK_BUDGET
from ciphercut.prefix import ToleranceError
from ciphercut.results import MissingResultError, ResultStore
from ciphercut.study import FULL_CUT, StudyPlan

NOTE = "Measured leakage under these attacks: a lower bound, not proof of privacy."


def _train(args: argparse.Namespace) -> int:
    from ciphercut.training import save_model, train_model

    store = ResultStore(args.results)
    for relu in (False, True):
        name = f"model/{'relu' if relu else 'polynomial'}"
        config = {"epochs": args.epochs, "relu": relu}
        if store.has(name, config) and not args.force:
            print(f"{name}: already trained")
            continue
        model, report = train_model(relu, args.epochs)
        save_model(model)
        store.save(name, config, report)
        print(f"{name}: test accuracy {report['test_accuracy']:.4f}")
    return 0


def _leak(args: argparse.Namespace) -> int:
    from ciphercut.leakage import worst_case
    from ciphercut.study import run_leakage

    store = ResultStore(args.results)
    run_leakage(store, args.cut, QUICK_BUDGET if args.quick else StudyPlan().budget, args.force)
    report = store.load(f"leakage/cut{args.cut}")
    for name, score in report["reconstruction"].items():
        print(
            f"  {name:14} SSIM {score['ssim']['mean']:.3f}  PSNR {score['psnr_db']['mean']:.1f} dB"
        )
    worst = worst_case({args.cut: report}, args.cut)
    print(f"worst case at this cut: SSIM {worst['mean']:.3f} ({worst['attack']})")
    print(NOTE)
    return 0


def _cost(args: argparse.Namespace) -> int:
    from ciphercut.study import run_cost
    from ciphercut.summary import summarise_cost

    store, mode = ResultStore(args.results), DecryptionMode(args.mode)
    run_cost(store, args.cut, mode, args.round, args.images, args.force)
    row = summarise_cost(store, args.cut, mode)
    setup = row["setup"]
    print(f"  online time       {row['online_s']:.2f} s per image (median of {row['images']})")
    print(f"  weight encoding   {row['encode_s']:.2f} s, once")
    print(f"  key generation    {row['keygen_s']:.2f} s, {setup['rotation_key_mib']:.0f} MiB")
    print(
        f"  ciphertext in/out {setup['input_ciphertext_mib']:.2f} / "
        f"{setup['output_ciphertext_mib']:.2f} MiB"
    )
    print(f"  peak memory       {row['peak_mib']:.0f} MiB")
    print(f"  relative error    {row['max_relative_error']:.1e}")
    return 0


def _choose(args: argparse.Namespace) -> int:
    from ciphercut.choose import choose_cut
    from ciphercut.summary import (
        cut_points,
        savings_by_round,
        summarise_cost,
        summarise_leakage,
    )

    store = ResultStore(args.results)
    costs = {cut: summarise_cost(store, cut, DecryptionMode.FLOODING) for cut in ARCHITECTURE.cuts}
    costs[FULL_CUT] = summarise_cost(store, FULL_CUT, DecryptionMode.STANDARD)
    points = cut_points(summarise_leakage(store), costs)
    chosen = choose_cut(points, args.max_leakage)
    if chosen.full_encryption:
        print(f"full encryption: {chosen.seconds:.2f} s per image")
        print(f"No measured cut both stays under SSIM {args.max_leakage:g} and costs less.")
    else:
        saving = next(row for row in savings_by_round(costs) if row["cut"] == chosen.cut)
        low, high = min(saving["by_round"]), max(saving["by_round"])
        print(
            f"cut {chosen.cut}: {chosen.seconds:.2f} s per image, {saving['speedup']:.1f}x faster "
            f"than full encryption ({low:.1f}x to {high:.1f}x by round)"
        )
        print(f"upper end of the worst attack's 95% interval: SSIM {chosen.leakage:.3f}")
    print(NOTE)
    return 0


def _experiment(args: argparse.Namespace) -> int:
    from ciphercut.study import run_experiment

    run_experiment(ResultStore(args.results), StudyPlan())
    return 0


def _report(args: argparse.Namespace) -> int:
    from ciphercut.report import write_report

    for path in write_report(ResultStore(args.results), args.docs):
        print(path)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ciphercut", description=__doc__)
    parser.add_argument("--version", action="version", version=f"ciphercut {__version__}")
    parser.add_argument("--results", type=Path, default=Path("results"), help="result folder")
    commands = parser.add_subparsers(dest="command", required=True)

    train = commands.add_parser("train", help="train the polynomial network and its ReLU twin")
    train.add_argument("--epochs", type=int, default=30)
    train.set_defaults(run=_train)

    leak = commands.add_parser("leak", help="run all attacks on one activation")
    leak.add_argument("--cut", type=int, required=True, help=f"1 to {ARCHITECTURE.blocks}")
    leak.add_argument("--quick", action="store_true", help="tiny attacker, for a demo only")
    leak.set_defaults(run=_leak)

    cost = commands.add_parser("cost", help="run one encrypted prefix and time it")
    cost.add_argument("--cut", type=int, required=True, help=f"{FULL_CUT} is full encryption")
    cost.add_argument("--mode", choices=[m.value for m in DecryptionMode], default="flooding")
    cost.add_argument("--images", type=int, default=4)
    cost.add_argument("--round", type=int, default=1)
    cost.set_defaults(run=_cost)
    for command in (train, leak, cost):
        command.add_argument("--force", action="store_true", help="ignore a saved result")

    choose = commands.add_parser("choose", help="cheapest cut under a leakage limit")
    choose.add_argument("--max-leakage", type=float, required=True, help="SSIM limit, 0 to 1")
    choose.set_defaults(run=_choose)

    experiment = commands.add_parser("experiment", help="run or resume the full study")
    experiment.set_defaults(run=_experiment)
    report = commands.add_parser("report", help="write docs/RESULTS.md and the figures")
    report.add_argument("--docs", type=Path, default=Path("docs"))
    report.set_defaults(run=_report)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.run(args))
    except (
        FileNotFoundError,
        InsufficientMemoryError,
        MissingResultError,
        ToleranceError,
        ValueError,
    ) as error:
        print(f"ciphercut: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
