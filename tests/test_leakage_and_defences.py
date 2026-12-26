from __future__ import annotations

from pathlib import Path

import pytest
import torch

from ciphercut.data import Split
from ciphercut.defences import Defence, Release, evaluate_defence
from ciphercut.leakage import AttackBudget, attack_cut, weaker_than_average
from ciphercut.model import CutNet
from ciphercut.reach import measure_reach
from tests.fake_study import leakage_report

BUDGET = AttackBudget(1, 64, 1, 5, 8)


@pytest.fixture(scope="module")
def splits() -> dict[str, Split]:
    generator = torch.Generator().manual_seed(3)

    def split(count: int) -> Split:
        return Split(
            torch.rand(count, 3, 32, 32, generator=generator),
            torch.randint(0, 10, (count,), generator=generator),
        )

    return {"train": split(64), "test": split(40)}


def test_attack_report_has_every_attack(tiny_model: CutNet, splits: dict[str, Split]) -> None:
    report, _, outputs = attack_cut(tiny_model, 1, splits, BUDGET)
    assert set(report["reconstruction"]) == {"average_image", "decoder", "inversion", "combined"}
    assert report["reconstruction"]["decoder"]["ssim"]["count"] == 8
    assert report["attributes"]["class"]["model_output"]["count"] == 40
    assert outputs["combined"].shape == (8, 3, 32, 32)


def test_noise_is_fresh_and_channels_are_dropped(tiny_model: CutNet, images: torch.Tensor) -> None:
    noisy = Release(tiny_model, 1, Defence("noise", 1.0), images)
    assert not torch.equal(noisy(images), noisy(images))
    kept = Release(tiny_model, 1, Defence("keep", 0.25), images)
    varies = kept(images).flatten(2).std(dim=(0, 2)) > 1e-5
    assert int(varies.sum()) == 1
    last = Release(tiny_model, 2, Defence("keep", 0.5), images)
    assert int(last.mask.sum()) == 4


def test_no_defence_releases_the_exact_activation(tiny_model: CutNet, images: torch.Tensor) -> None:
    release = Release(tiny_model, 1, Defence("none", 0), images)
    with torch.no_grad():
        torch.testing.assert_close(release(images), tiny_model.prefix(images, 1))


@pytest.mark.parametrize(("kind", "strength"), [("blur", 1.0), ("noise", 0.0), ("keep", 1.0)])
def test_invalid_defences_are_rejected(kind: str, strength: float) -> None:
    with pytest.raises(ValueError, match=r"defence|strength|share"):
        Defence(kind, strength)


def test_tuning_never_changes_the_encrypted_prefix(
    tiny_model: CutNet, splits: dict[str, Split]
) -> None:
    before = {k: v.clone() for k, v in tiny_model.state_dict().items()}
    report = evaluate_defence(tiny_model, 1, Defence("noise", 0.5), splits, BUDGET, 1)
    assert 0 <= report["accuracy"] <= 1
    assert set(report["reconstruction"]) == {"decoder", "combined"}
    for name, value in tiny_model.state_dict().items():
        assert torch.equal(before[name], value)


def test_a_defence_run_can_resume(
    tiny_model: CutNet, splits: dict[str, Split], tmp_path: Path
) -> None:
    noise, partial, lines = Defence("noise", 0.5), tmp_path / "partial.pt", list[str]()
    first = evaluate_defence(tiny_model, 1, noise, splits, BUDGET, 1, resume=partial)
    again = evaluate_defence(
        tiny_model, 1, noise, splits, BUDGET, 1, log=lines.append, resume=partial
    )
    assert lines == ["decoder resumes after epoch 1/1"]
    assert again["reconstruction"] == first["reconstruction"]


def test_noise_size_ignores_a_few_extreme_images(
    tiny_model: CutNet, images: torch.Tensor, monkeypatch: pytest.MonkeyPatch
) -> None:
    public = images.repeat(8, 1, 1, 1)
    calm = Release(tiny_model, 1, Defence("noise", 1.0), public).deviation
    prefix = tiny_model.prefix

    def with_an_outlier(x: torch.Tensor, cut: int) -> torch.Tensor:
        result = prefix(x, cut).clone()
        result[0] *= 1000
        return result

    monkeypatch.setattr(tiny_model, "prefix", with_an_outlier)
    wild = Release(tiny_model, 1, Defence("noise", 1.0), public).deviation
    assert float((wild / calm).max()) < 2


def test_an_attack_below_the_average_image_is_flagged() -> None:
    reports = {4: leakage_report(4, 0.8, 0.5, 0.9), 5: leakage_report(5, 0.05, 0.095, 0.3)}
    assert weaker_than_average(reports, "decoder") == [5]
    assert weaker_than_average(reports, "inversion") == []


def test_reach_counts_images_beyond_the_limit(
    tiny_model: CutNet, splits: dict[str, Split], monkeypatch: pytest.MonkeyPatch
) -> None:
    normal = measure_reach(tiny_model, 1, splits["train"], splits["test"])
    assert normal["beyond_limit"] == 0
    assert normal["limit"] == pytest.approx(16 * normal["calibration_max"])
    prefix = tiny_model.prefix

    def with_an_outlier(x: torch.Tensor, cut: int) -> torch.Tensor:
        result = prefix(x, cut).clone()
        if len(x) == len(splits["test"]):
            result[3] *= 1000
        return result

    monkeypatch.setattr(tiny_model, "prefix", with_an_outlier)
    assert measure_reach(tiny_model, 1, splits["train"], splits["test"])["beyond_limit"] == 1


def test_reach_needs_images(tiny_model: CutNet, splits: dict[str, Split]) -> None:
    with pytest.raises(ValueError, match="at least one"):
        measure_reach(tiny_model, 1, splits["train"].take(0), splits["test"])
