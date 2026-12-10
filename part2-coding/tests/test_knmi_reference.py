"""Compare results on the real data with KNMI's own published lists for De Bilt.

Sources (checked December 2026):
https://www.knmi.nl/nederland-nu/klimatologie/lijsten/hittegolven
https://www.knmi.nl/nederland-nu/klimatologie/lijsten/koudegolven

KNMI also lists heatwaves in 2025 (from 28 June and 11 August). The data ends on 1 March 2025, so
they are out of range. The data file is not in git, so this test skips when it is absent (in CI).
"""

from datetime import date
from pathlib import Path

import pytest
from pyspark.sql import SparkSession

from heatwaves.daily import daily_temperatures
from heatwaves.io import read_readings
from heatwaves.waves import coldwaves, heatwaves

DATA = Path(__file__).resolve().parents[1] / "data" / "knmi.parquet"

pytestmark = pytest.mark.skipif(not DATA.exists(), reason=f"{DATA} not present")

KNMI_HEATWAVES = [
    (date(2003, 7, 31), date(2003, 8, 13), 14, 7, 35.0),
    (date(2004, 8, 2), date(2004, 8, 11), 10, 3, 32.5),
    (date(2005, 6, 18), date(2005, 6, 24), 7, 3, 32.8),
    (date(2006, 6, 30), date(2006, 7, 6), 7, 3, 32.0),
    (date(2006, 7, 15), date(2006, 7, 30), 16, 8, 35.7),
    (date(2013, 7, 21), date(2013, 7, 27), 7, 3, 32.6),
    (date(2015, 6, 30), date(2015, 7, 5), 6, 3, 33.1),
    (date(2018, 7, 15), date(2018, 7, 27), 13, 4, 35.7),
    (date(2018, 7, 29), date(2018, 8, 7), 10, 4, 33.9),
    (date(2019, 7, 22), date(2019, 7, 27), 6, 4, 37.5),
    (date(2019, 8, 23), date(2019, 8, 28), 6, 3, 32.8),
    (date(2020, 8, 5), date(2020, 8, 17), 13, 9, 34.6),
    (date(2022, 8, 9), date(2022, 8, 16), 8, 5, 32.3),
]

KNMI_COLDWAVES = [
    (date(2012, 1, 30), date(2012, 2, 8), 10, 5, -18.9),
]


def test_matches_knmi_published_waves(spark: SparkSession) -> None:
    daily = daily_temperatures(read_readings(spark, str(DATA))).cache()

    assert [tuple(row) for row in heatwaves(daily).collect()] == KNMI_HEATWAVES
    assert [tuple(row) for row in coldwaves(daily).collect()] == KNMI_COLDWAVES
