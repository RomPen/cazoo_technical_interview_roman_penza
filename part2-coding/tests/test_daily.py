from datetime import date, datetime, timedelta

import pytest
from pyspark.sql import DataFrame, Row, SparkSession
from pyspark.sql.types import DoubleType, StructField, StructType, TimestampNTZType

from heatwaves.daily import READINGS_PER_DAY, daily_temperatures

SCHEMA = StructType(
    [
        StructField("DTG", TimestampNTZType()),
        StructField("TX_DRYB_10", DoubleType()),
        StructField("TN_DRYB_10", DoubleType()),
    ]
)

Reading = tuple[datetime, float | None, float | None]


def full_day(
    day: date, tx: float = 20.0, tn: float = 10.0, count: int = READINGS_PER_DAY
) -> list[Reading]:
    """`count` readings stamped 00:10 to 00:00 the next day, as KNMI stamps them."""
    start = datetime(day.year, day.month, day.day)
    return [(start + timedelta(minutes=10 * (i + 1)), tx, tn) for i in range(count)]


def run(spark: SparkSession, rows: list[Reading], min_coverage: float = 0.0) -> dict[date, Row]:
    frame: DataFrame = spark.createDataFrame(rows, SCHEMA)
    return {row["date"]: row for row in daily_temperatures(frame, min_coverage).collect()}


def test_midnight_reading_belongs_to_previous_day(spark: SparkSession) -> None:
    rows: list[Reading] = [
        (datetime(2020, 7, 1, 23, 50), 20.0, 15.0),
        (datetime(2020, 7, 2, 0, 0), 31.0, 14.0),
        (datetime(2020, 7, 2, 0, 10), 25.0, 16.0),
    ]

    days = run(spark, rows)

    assert days[date(2020, 7, 1)]["max_temp"] == 31.0
    assert days[date(2020, 7, 1)]["min_temp"] == 14.0
    assert days[date(2020, 7, 2)]["max_temp"] == 25.0


def test_uses_highest_maximum_and_lowest_minimum(spark: SparkSession) -> None:
    rows: list[Reading] = [
        (datetime(2020, 7, 1, 12, 0), 28.4, 26.0),
        (datetime(2020, 7, 1, 12, 10), 29.1, 27.2),
        (datetime(2020, 7, 1, 4, 0), 14.0, 12.3),
    ]

    day = run(spark, rows)[date(2020, 7, 1)]

    assert day["max_temp"] == 29.1
    assert day["min_temp"] == 12.3


def test_nulls_are_excluded(spark: SparkSession) -> None:
    rows: list[Reading] = [
        (datetime(2020, 7, 1, 12, 0), None, None),
        (datetime(2020, 7, 1, 12, 10), 26.0, None),
        (datetime(2020, 7, 1, 12, 20), None, 18.0),
    ]

    day = run(spark, rows)[date(2020, 7, 1)]

    assert (day["max_temp"], day["min_temp"]) == (26.0, 18.0)
    assert (day["max_readings"], day["min_readings"]) == (1, 1)


def test_day_with_only_nulls_has_no_temperatures(spark: SparkSession) -> None:
    rows = full_day(date(2015, 1, 28))
    rows = [(dtg, None, None) for dtg, _, _ in rows]

    day = run(spark, rows)[date(2015, 1, 28)]

    assert day["max_temp"] is None
    assert day["min_temp"] is None


def test_day_below_min_coverage_has_no_temperatures(spark: SparkSession) -> None:
    rows = full_day(date(2020, 7, 1), count=115)  # 115 / 144 is just under 80%

    day = run(spark, rows, min_coverage=0.8)[date(2020, 7, 1)]

    assert day["max_temp"] is None
    assert day["max_readings"] == 115


def test_day_just_above_min_coverage_is_kept(spark: SparkSession) -> None:
    rows = full_day(date(2020, 7, 1), count=116)  # 116 / 144 is just over 80%

    day = run(spark, rows, min_coverage=0.8)[date(2020, 7, 1)]

    assert day["max_temp"] == 20.0


def test_min_coverage_must_be_a_share(spark: SparkSession) -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        run(spark, full_day(date(2020, 7, 1)), min_coverage=80)
