"""Find heatwaves and coldwaves in daily temperatures, as KNMI defines them."""

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

MIN_WAVE_DAYS = 5
MIN_EXTREME_DAYS = 3

SUMMER_DAY_C = 25.0  # heatwave days: max >= 25.0
TROPICAL_DAY_C = 30.0  # tropical days: max >= 30.0
ICE_DAY_C = 0.0  # coldwave days: max < 0.0
HIGH_FROST_DAY_C = -10.0  # high frost days: min < -10.0


def heatwaves(daily: DataFrame) -> DataFrame:
    """At least 5 consecutive days with max >= 25.0, of which at least 3 have max >= 30.0."""
    return _find_waves(
        daily,
        qualifies=F.col("max_temp") >= SUMMER_DAY_C,
        extreme_day=F.col("max_temp") >= TROPICAL_DAY_C,
        extreme_value=F.max("max_temp"),
        extreme_days_name="tropical_days",
        extreme_value_name="max_temp",
    )


def coldwaves(daily: DataFrame) -> DataFrame:
    """At least 5 consecutive days with max < 0.0, of which at least 3 have min < -10.0."""
    return _find_waves(
        daily,
        qualifies=F.col("max_temp") < ICE_DAY_C,
        extreme_day=F.col("min_temp") < HIGH_FROST_DAY_C,
        extreme_value=F.min("min_temp"),
        extreme_days_name="high_frost_days",
        extreme_value_name="min_temp",
    )


def _find_waves(
    daily: DataFrame,
    qualifies: Column,
    extreme_day: Column,
    extreme_value: Column,
    extreme_days_name: str,
    extreme_value_name: str,
) -> DataFrame:
    # Days with a null temperature, or missing from the input, never qualify, so they break a run.
    days = daily.filter(qualifies)

    # Consecutive dates minus their position in the sorted list give the same value, so that
    # value identifies a run ("gaps and islands").
    # A single station fits in one partition. With many stations on Databricks, this would be
    # Window.partitionBy("station").orderBy("date") so the work spreads across the cluster.
    position = F.row_number().over(Window.orderBy("date"))
    runs = days.withColumn("run_id", F.date_sub(F.col("date"), position))

    waves = runs.groupBy("run_id").agg(
        F.min("date").alias("from_date"),
        F.max("date").alias("to_date"),
        F.count("*").alias("duration_days"),
        F.count_if(extreme_day).alias(extreme_days_name),
        extreme_value.alias(extreme_value_name),
    )
    return (
        waves.filter(
            (F.col("duration_days") >= MIN_WAVE_DAYS)
            & (F.col(extreme_days_name) >= MIN_EXTREME_DAYS)
        )
        .select("from_date", "to_date", "duration_days", extreme_days_name, extreme_value_name)
        .orderBy("from_date")
    )
