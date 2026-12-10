from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from heatwaves import dashboard
from heatwaves.dashboard import load_table

HEAT_CSV = (
    "from_date,to_date,duration_days,tropical_days,max_temp\n"
    "2019-07-22,2019-07-27,6,4,37.5\n"
    "2020-08-05,2020-08-17,13,9,34.6\n"
)
COLD_CSV = "from_date,to_date,duration_days,high_frost_days,min_temp\n"


def render(output: Path, monkeypatch: pytest.MonkeyPatch) -> AppTest:
    monkeypatch.setenv("HEATWAVES_OUTPUT", str(output))
    return AppTest.from_file(dashboard.__file__).run()


def test_dashboard_shows_summary_metrics(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "heatwaves.csv").write_text(HEAT_CSV)
    (tmp_path / "coldwaves.csv").write_text(COLD_CSV)

    app = render(tmp_path, monkeypatch)

    assert not app.exception
    assert {m.label: m.value for m in app.metric} == {
        "Heatwaves": "2",
        "Longest heatwave": "13 days",
        "Hottest day": "37.5 °C",
        "Coldwaves": "0",
    }


def test_dashboard_asks_for_pipeline_run_without_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = render(tmp_path, monkeypatch)

    assert "make pipeline" in app.error[0].value


def test_load_table_restores_numeric_columns(tmp_path: Path) -> None:
    path = tmp_path / "heatwaves.csv"
    path.write_text(
        "from_date,to_date,duration_days,tropical_days,max_temp\n2019-07-22,2019-07-27,6,4,37.5\n"
    )

    assert load_table(path) == [
        {
            "from_date": "2019-07-22",
            "to_date": "2019-07-27",
            "duration_days": 6,
            "tropical_days": 4,
            "max_temp": 37.5,
        }
    ]


def test_load_table_with_header_only_is_empty(tmp_path: Path) -> None:
    path = tmp_path / "coldwaves.csv"
    path.write_text("from_date,to_date,duration_days,high_frost_days,min_temp\n")

    assert load_table(path) == []
