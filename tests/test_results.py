from __future__ import annotations

from pathlib import Path

import pytest

from ciphercut.results import MissingResultError, ResultStore


def test_saved_result_round_trips_with_environment(tmp_path: Path) -> None:
    store = ResultStore(tmp_path)
    store.save("cost/cut1", {"cut": 1}, {"seconds": 1.5})
    assert store.load("cost/cut1") == {"seconds": 1.5}
    assert {"openfhe", "cpu", "seed"} <= set(store.record("cost/cut1")["environment"])
    assert not list(tmp_path.rglob("*.tmp"))


def test_resume_only_when_settings_match(tmp_path: Path) -> None:
    store = ResultStore(tmp_path)
    assert not store.has("a", {"epochs": 1})
    store.save("a", {"epochs": 1, "cuts": (1, 2)}, {})
    assert store.has("a", {"epochs": 1, "cuts": (1, 2)})
    assert not store.has("a", {"epochs": 2, "cuts": (1, 2)})


def test_missing_result_is_reported(tmp_path: Path) -> None:
    with pytest.raises(MissingResultError, match="leakage/cut9"):
        ResultStore(tmp_path).load("leakage/cut9")
