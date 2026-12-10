from datetime import date, timedelta

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import DateType, DoubleType, StructField, StructType

from heatwaves.waves import coldwaves, heatwaves

SCHEMA = StructType(
    [
        StructField("date", DateType()),
        StructField("max_temp", DoubleType()),
        StructField("min_temp", DoubleType()),
    ]
)

Day = tuple[date, float | None, float | None]


def consecutive(
    start: date, maxes: list[float | None], mins: list[float | None] | None = None
) -> list[Day]:
    """One day per max temperature, starting at `start`. Mins default to 10 below the max."""
    if mins is None:
        mins = [None if m is None else m - 10 for m in maxes]
    pairs = zip(maxes, mins, strict=True)
    return [(start + timedelta(days=i), mx, mn) for i, (mx, mn) in enumerate(pairs)]


def frame(spark: SparkSession, days: list[Day]) -> DataFrame:
    return spark.createDataFrame(days, SCHEMA)


def as_tuples(waves: DataFrame) -> list[tuple[object, ...]]:
    return [tuple(row) for row in waves.collect()]


JULY = date(2020, 7, 1)
JANUARY = date(2021, 1, 1)


def test_heatwave_reports_brief_columns(spark: SparkSession) -> None:
    days = consecutive(JULY, [26.0, 31.0, 32.5, 30.0, 27.0, 25.5])

    waves = heatwaves(frame(spark, days))

    assert waves.columns == ["from_date", "to_date", "duration_days", "tropical_days", "max_temp"]
    assert as_tuples(waves) == [(JULY, date(2020, 7, 6), 6, 3, 32.5)]


def test_heatwave_thresholds_are_inclusive(spark: SparkSession) -> None:
    days = consecutive(JULY, [25.0, 25.0, 30.0, 30.0, 30.0])

    assert as_tuples(heatwaves(frame(spark, days))) == [(JULY, date(2020, 7, 5), 5, 3, 30.0)]


def test_day_just_below_25_breaks_the_run(spark: SparkSession) -> None:
    days = consecutive(JULY, [31.0, 31.0, 31.0, 24.9, 31.0, 31.0])

    assert heatwaves(frame(spark, days)).count() == 0


def test_four_days_is_not_a_heatwave(spark: SparkSession) -> None:
    days = consecutive(JULY, [31.0, 31.0, 31.0, 31.0])

    assert heatwaves(frame(spark, days)).count() == 0


def test_two_tropical_days_is_not_a_heatwave(spark: SparkSession) -> None:
    days = consecutive(JULY, [26.0, 30.0, 29.9, 30.0, 26.0, 26.0])

    assert heatwaves(frame(spark, days)).count() == 0


def test_missing_day_breaks_the_run(spark: SparkSession) -> None:
    before = consecutive(JULY, [31.0, 31.0, 31.0])
    after = consecutive(JULY + timedelta(days=4), [31.0, 31.0, 31.0])  # 4 July is absent

    assert heatwaves(frame(spark, before + after)).count() == 0


def test_day_without_temperature_breaks_the_run(spark: SparkSession) -> None:
    days = consecutive(JULY, [31.0, 31.0, 31.0, None, 31.0, 31.0, 31.0])

    assert heatwaves(frame(spark, days)).count() == 0


def test_separate_heatwaves_are_reported_in_order(spark: SparkSession) -> None:
    first = consecutive(JULY, [31.0] * 5)
    second = consecutive(date(2020, 8, 1), [26.0, 33.0, 34.0, 35.0, 26.0])

    assert as_tuples(heatwaves(frame(spark, second + first))) == [
        (JULY, date(2020, 7, 5), 5, 5, 31.0),
        (date(2020, 8, 1), date(2020, 8, 5), 5, 3, 35.0),
    ]


def test_coldwave_reports_brief_columns(spark: SparkSession) -> None:
    days = consecutive(
        JANUARY,
        maxes=[-1.0, -2.0, -3.0, -2.5, -0.5],
        mins=[-8.0, -11.0, -14.2, -12.0, -6.0],
    )

    waves = coldwaves(frame(spark, days))

    assert waves.columns == ["from_date", "to_date", "duration_days", "high_frost_days", "min_temp"]
    assert as_tuples(waves) == [(JANUARY, date(2021, 1, 5), 5, 3, -14.2)]


def test_coldwave_thresholds_are_exclusive(spark: SparkSession) -> None:
    max_at_zero = consecutive(JANUARY, [-1.0, -1.0, 0.0, -1.0, -1.0], [-12.0] * 5)
    min_at_minus_ten = consecutive(JANUARY, [-1.0] * 5, [-11.0, -11.0, -10.0, -10.0, -10.0])

    assert coldwaves(frame(spark, max_at_zero)).count() == 0
    assert coldwaves(frame(spark, min_at_minus_ten)).count() == 0
