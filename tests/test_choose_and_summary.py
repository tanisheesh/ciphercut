from __future__ import annotations

from pathlib import Path

import pytest

from ciphercut.choose import CutPoint, choose_cut
from ciphercut.ckks import DecryptionMode
from ciphercut.leakage import depth_violations, worst_case
from ciphercut.report import author_footer, write_report
from ciphercut.results import MissingResultError, ResultStore
from ciphercut.study import FULL_CUT, StudyPlan
from ciphercut.summary import build_summary, lowest_limit, savings_by_round, summarise_cost
from ciphercut.tables import table
from tests.fake_study import fill, leakage_report

POINTS = [
    CutPoint(1, 0.9, 1.0),
    CutPoint(2, 0.6, 3.0),
    CutPoint(3, 0.5, 2.0),
    CutPoint(4, 0.0, 9.0, full_encryption=True),
]


def test_choose_takes_the_cheapest_allowed_cut() -> None:
    assert choose_cut(POINTS, 0.95).cut == 1
    # Cut 3 is deeper than cut 2 but was measured to be cheaper.
    assert choose_cut(POINTS, 0.7).cut == 3


def test_choose_falls_back_to_full_encryption() -> None:
    assert choose_cut(POINTS, 0.1).full_encryption


@pytest.mark.parametrize("limit", [-0.1, 1.1])
def test_choose_rejects_limits_outside_the_metric(limit: float) -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        choose_cut(POINTS, limit)


def test_choose_without_a_match_fails() -> None:
    with pytest.raises(ValueError, match="no measured option"):
        choose_cut(POINTS[:1], 0.5)


def test_worst_case_uses_attacks_from_deeper_cuts() -> None:
    reports = {1: leakage_report(1, 0.5, 0.4, 0.45), 2: leakage_report(2, 0.7, 0.3, 0.6)}
    worst = worst_case(reports, 1)
    assert (worst["mean"], worst["attack"], worst["source_cut"]) == (0.7, "decoder", 2)
    assert depth_violations(reports, "decoder") == [2]
    assert depth_violations(reports, "inversion") == []
    with pytest.raises(KeyError):
        worst_case(reports, 3)


def test_summary_joins_every_stage(tmp_path: Path) -> None:
    summary = build_summary(fill(tmp_path), StudyPlan())
    by_limit = {row["limit"]: row for row in summary["choices"]}
    assert by_limit[0.9]["cut"] == 1
    assert by_limit[0.9]["speedup"] == pytest.approx(FULL_CUT)
    assert by_limit[0.3]["cut"] == 5
    earliest = {row["limit"]: row for row in summary["defences"]["earliest"]}
    assert earliest[0.8]["undefended_cut"] == earliest[0.8]["defended_cut"] == 1
    check = summary["defence_checks"][0]
    assert check["cut"] == 3
    assert check["small_budget"]["mean"] == pytest.approx(0.45)
    assert check["full_budget"]["mean"] == pytest.approx(0.6)
    assert check["undefended"]["mean"] == pytest.approx(0.57)


def test_lowest_limit_uses_the_upper_end_of_the_interval() -> None:
    assert lowest_limit({"mean": 0.775, "low": 0.76, "high": 0.78}) == 0.8
    # The mean is below 0.9 but the interval is not.
    assert lowest_limit({"mean": 0.895, "low": 0.888, "high": 0.902}) is None
    assert lowest_limit({"mean": 0.89, "low": 0.88, "high": 0.9}) == 0.9
    assert lowest_limit({"mean": 0.1, "low": 0.1, "high": 0.1}) == 0.3


def test_a_missing_full_budget_check_is_reported(tmp_path: Path) -> None:
    store = fill(tmp_path)
    store.path("defence/cut3_noise_0.5_full_budget").unlink()
    with pytest.raises(MissingResultError, match="full_budget"):
        build_summary(store, StudyPlan())


def test_savings_show_a_slow_round() -> None:
    costs = {cut: {"online_s": 5.0, "round_online_s": [5.0, 5.0, 5.0]} for cut in range(1, 6)}
    costs[FULL_CUT] = {"online_s": 6.0, "round_online_s": [15.0, 6.0, 5.5]}
    row = savings_by_round(costs)[4]
    assert row["cut"] == 5
    assert row["speedup"] == pytest.approx(1.2)
    assert row["by_round"] == pytest.approx([3.0, 1.2, 1.1])


def test_savings_compare_only_rounds_that_both_have() -> None:
    costs = {cut: {"online_s": 2.0, "round_online_s": [2.0]} for cut in range(1, 6)}
    costs[FULL_CUT] = {"online_s": 4.0, "round_online_s": [4.0, 9.0]}
    assert savings_by_round(costs)[0]["by_round"] == [2.0]


def test_savings_need_full_encryption() -> None:
    with pytest.raises(KeyError):
        savings_by_round({cut: {"online_s": 1.0, "round_online_s": [1.0]} for cut in range(1, 6)})


def test_missing_cost_is_reported(tmp_path: Path) -> None:
    with pytest.raises(MissingResultError, match="cut 2"):
        summarise_cost(ResultStore(tmp_path), 2, DecryptionMode.FLOODING)


def test_report_writes_tables_figures_and_footer(tmp_path: Path) -> None:
    store, docs = fill(tmp_path / "results"), tmp_path / "docs"
    (tmp_path / "README.md").write_text("intro\n\n---\n\nAUTHOR\n", encoding="utf-8")
    written = write_report(store, docs)
    text = (docs / "RESULTS.md").read_text(encoding="utf-8")
    assert text.rstrip().endswith("AUTHOR")
    assert "Full encryption (measured)" in text
    names = {path.name for path in written}
    assert {"combined.png", "attacks.png", "cost.png", "defences.png", "summary.json"} <= names


def test_footer_is_optional(tmp_path: Path) -> None:
    assert author_footer(tmp_path / "README.md") == ""


def test_table_rejects_ragged_rows() -> None:
    with pytest.raises(ValueError, match="one cell per column"):
        table(["a", "b"], [["1"]])
