"""Run the whole pipeline on the real file and compare its CSVs with KNMI's live website.

Excluded from `make test` and CI; run it with `make integration`. It needs the data file and
internet access, and skips with a warning when either is missing.
"""

import csv
import warnings
from datetime import date
from pathlib import Path
from urllib.error import URLError

import pytest
from knmi_site import COLDWAVES_URL, HEATWAVES_URL, Wave, fetch_waves
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from heatwaves.cli import run
from heatwaves.daily import DEFAULT_MIN_COVERAGE, measurement_date

DATA = Path(__file__).resolve().parents[2] / "data" / "knmi.parquet"

pytestmark = pytest.mark.integration


def skip_with_warning(message: str) -> None:
    warnings.warn(message, stacklevel=2)
    pytest.skip(message)


def read_csv_waves(path: Path) -> list[Wave]:
    with path.open(newline="") as handle:
        rows = list(csv.reader(handle))[1:]  # skip the header
    return [
        (date.fromisoformat(a), date.fromisoformat(b), int(c), int(d), float(e))
        for a, b, c, d, e in rows
    ]


def test_pipeline_output_matches_knmi_website(spark: SparkSession, tmp_path: Path) -> None:
    if not DATA.exists():
        skip_with_warning(f"Integration test not run: {DATA} is missing.")
    try:
        published_heat = fetch_waves(HEATWAVES_URL)
        published_cold = fetch_waves(COLDWAVES_URL)
    except (URLError, TimeoutError) as error:
        skip_with_warning(
            f"Integration test not run: could not reach KNMI's website ({error}). "
            "The pipeline output was not compared with the published lists."
        )

    run(spark, str(DATA), tmp_path, DEFAULT_MIN_COVERAGE)

    # KNMI's lists start in 1901 and keep growing, so compare only waves that lie entirely
    # within the days the data covers.
    span = (
        spark.read.parquet(str(DATA))
        .agg(
            F.min(measurement_date(F.col("DTG"))).alias("first"),
            F.max(measurement_date(F.col("DTG"))).alias("last"),
        )
        .first()
    )
    assert span is not None
    first, last = span["first"], span["last"]

    def in_range(waves: list[Wave]) -> list[Wave]:
        return [wave for wave in waves if first <= wave[0] and wave[1] <= last]

    assert read_csv_waves(tmp_path / "heatwaves.csv") == in_range(published_heat)
    assert read_csv_waves(tmp_path / "coldwaves.csv") == in_range(published_cold)
