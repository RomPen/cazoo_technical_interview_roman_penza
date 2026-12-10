"""Aggregate KNMI 10-minute readings into one row per day."""

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

READINGS_PER_DAY = 144  # one reading every 10 minutes

# A day's max or min is only trusted when at least this share of its 10-minute readings is present.
# Below it, the value is null, so the day cannot be part of a wave and breaks any run it sits in.
# Lower it to accept patchier days (risking an understated max or overstated min); raise it to be
# stricter. Override per run with the `min_coverage` argument.
DEFAULT_MIN_COVERAGE = 0.8


def measurement_date(dtg: Column) -> Column:
    """The KNMI day a reading belongs to.

    DTG is in UTC and marks the end of its 10-minute interval, so the 00:00 reading covers
    23:50-24:00 and belongs to the previous day. KNMI defines a day as 00-24 UTC.
    """
    return F.to_date(dtg - F.expr("INTERVAL 10 MINUTES"))


def daily_temperatures(
    readings: DataFrame, min_coverage: float = DEFAULT_MIN_COVERAGE
) -> DataFrame:
    """One row per day: date, max_temp, min_temp and how many readings each is based on.

    max_temp is the highest 10-minute maximum (TX_DRYB_10) and min_temp the lowest 10-minute
    minimum (TN_DRYB_10). Nulls are ignored. Days absent from the input are absent here too.
    """
    if not 0.0 <= min_coverage <= 1.0:
        raise ValueError(f"min_coverage must be between 0 and 1, got {min_coverage}")

    min_readings = min_coverage * READINGS_PER_DAY
    daily = readings.groupBy(measurement_date(F.col("DTG")).alias("date")).agg(
        F.max("TX_DRYB_10").alias("max_temp"),
        F.min("TN_DRYB_10").alias("min_temp"),
        F.count("TX_DRYB_10").alias("max_readings"),
        F.count("TN_DRYB_10").alias("min_readings"),
    )
    return daily.select(
        "date",
        F.when(F.col("max_readings") >= min_readings, F.col("max_temp")).alias("max_temp"),
        F.when(F.col("min_readings") >= min_readings, F.col("min_temp")).alias("min_temp"),
        "max_readings",
        "min_readings",
    )
