from __future__ import annotations

from pathlib import Path

import pytest

from ciphercut.cli import main
from tests.fake_study import fill


def test_choose_prints_a_cut_from_saved_results(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fill(tmp_path)
    assert main(["--results", str(tmp_path), "choose", "--max-leakage", "0.75"]) == 0
    output = capsys.readouterr().out
    assert output.startswith("cut 2:")
    assert "lower bound" in output


def test_choose_falls_back_to_full_encryption(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fill(tmp_path)
    assert main(["--results", str(tmp_path), "choose", "--max-leakage", "0.05"]) == 0
    assert capsys.readouterr().out.startswith("full encryption")


def test_choose_without_results_exits_with_a_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--results", str(tmp_path), "choose", "--max-leakage", "0.5"]) == 2
    assert "no saved" in capsys.readouterr().err


def test_leak_rejects_a_cut_outside_the_network(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--results", str(tmp_path), "leak", "--cut", "9", "--quick"]) == 2
    assert "cut must be between 1 and 5" in capsys.readouterr().err


def test_missing_checkpoint_is_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ciphercut.training import load_model

    monkeypatch.setenv("CIPHERCUT_HOME", str(tmp_path))
    with pytest.raises(FileNotFoundError, match="ciphercut train"):
        load_model()


def test_unknown_command_is_rejected() -> None:
    with pytest.raises(SystemExit):
        main(["encrypt-everything"])
