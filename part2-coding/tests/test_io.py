import csv
from datetime import date, datetime
from pathlib import Path

import pytest
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import (
    DoubleType,
    StringType,
    StructField,
    StructType,
    TimestampNTZType,
)

from heatwaves.io import InvalidReadingsError, validate_readings, write_csv

SCHEMA = StructType(
    [
        StructField("DTG", TimestampNTZType()),
        StructField("LOCATION", StringType()),
        StructField("TX_DRYB_10", DoubleType()),
        StructField("TN_DRYB_10", DoubleType()),
    ]
)

Row = tuple[datetime | None, str, float, float]
NOON = datetime(2020, 7, 1, 12, 0)
TEN_PAST = datetime(2020, 7, 1, 12, 10)


def readings(spark: SparkSession, rows: list[Row]) -> DataFrame:
    return spark.createDataFrame(rows, SCHEMA)


def test_valid_readings_pass(spark: SparkSession) -> None:
    validate_readings(
        readings(spark, [(NOON, "260_T_a", 20.0, 18.0), (TEN_PAST, "260_T_a", 21.0, 19.0)])
    )


def test_missing_column_is_rejected(spark: SparkSession) -> None:
    frame = readings(spark, [(NOON, "260_T_a", 20.0, 18.0)]).drop("TX_DRYB_10")

    with pytest.raises(InvalidReadingsError, match="Missing required column TX_DRYB_10"):
        validate_readings(frame)


def test_wrong_column_type_is_rejected(spark: SparkSession) -> None:
    frame = readings(spark, [(NOON, "260_T_a", 20.0, 18.0)])
    frame = frame.withColumn("TX_DRYB_10", frame["TX_DRYB_10"].cast("string"))

    with pytest.raises(InvalidReadingsError, match="TX_DRYB_10 has type"):
        validate_readings(frame)


def test_more_than_one_station_is_rejected(spark: SparkSession) -> None:
    frame = readings(spark, [(NOON, "260_T_a", 20.0, 18.0), (TEN_PAST, "370_T_a", 20.0, 18.0)])

    with pytest.raises(InvalidReadingsError, match="Expected one station, found 2"):
        validate_readings(frame)


def test_duplicate_timestamps_are_rejected(spark: SparkSession) -> None:
    frame = readings(spark, [(NOON, "260_T_a", 20.0, 18.0), (NOON, "260_T_a", 21.0, 18.0)])

    with pytest.raises(InvalidReadingsError, match="1 readings share a timestamp"):
        validate_readings(frame)


def test_missing_timestamps_are_rejected(spark: SparkSession) -> None:
    frame = readings(spark, [(NOON, "260_T_a", 20.0, 18.0), (None, "260_T_a", 21.0, 18.0)])

    with pytest.raises(InvalidReadingsError, match="1 readings have no timestamp"):
        validate_readings(frame)


def test_write_csv_writes_header_and_rows(spark: SparkSession, tmp_path: Path) -> None:
    frame = spark.createDataFrame(
        [(date(2020, 7, 1), 5, 31.5)], ["from_date", "duration_days", "max_temp"]
    )
    path = tmp_path / "nested" / "waves.csv"

    write_csv(frame, path)

    with path.open() as handle:
        assert list(csv.reader(handle)) == [
            ["from_date", "duration_days", "max_temp"],
            ["2020-07-01", "5", "31.5"],
        ]
