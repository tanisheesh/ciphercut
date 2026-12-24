"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from ciphercut import __version__
from ciphercut.results import MissingResultError, ResultStore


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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ciphercut", description=__doc__)
    parser.add_argument("--version", action="version", version=f"ciphercut {__version__}")
    parser.add_argument("--results", type=Path, default=Path("results"), help="result folder")
    commands = parser.add_subparsers(dest="command", required=True)
    train = commands.add_parser("train", help="train the polynomial network and its ReLU twin")
    train.add_argument("--epochs", type=int, default=30)
    train.add_argument("--force", action="store_true", help="retrain even if a result exists")
    train.set_defaults(run=_train)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.run(args))
    except (MissingResultError, FileNotFoundError, ValueError) as error:
        print(f"ciphercut: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
