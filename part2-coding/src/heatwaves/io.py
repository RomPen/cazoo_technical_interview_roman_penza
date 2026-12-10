"""Read and validate KNMI readings, and write wave tables."""

import csv
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DataType, DoubleType, StringType, TimestampNTZType, TimestampType

# Only the columns the pipeline uses are required; the rest of the file is ignored.
REQUIRED_COLUMNS: dict[str, tuple[DataType, ...]] = {
    "DTG": (TimestampNTZType(), TimestampType()),
    "LOCATION": (StringType(),),
    "TX_DRYB_10": (DoubleType(),),
    "TN_DRYB_10": (DoubleType(),),
}


class InvalidReadingsError(ValueError):
    """The input cannot be trusted to produce correct waves."""


def read_readings(spark: SparkSession, path: str) -> DataFrame:
    """Read the KNMI Parquet file and check it before any calculation runs.

    On Databricks this would read a bronze Delta table in Unity Catalog, and these checks would
    become expectations on the silver table.
    """
    readings = spark.read.parquet(path)
    validate_readings(readings)
    return readings.select(*REQUIRED_COLUMNS)


def validate_readings(readings: DataFrame) -> None:
    types = {field.name: field.dataType for field in readings.schema.fields}
    for column, allowed in REQUIRED_COLUMNS.items():
        if column not in types:
            raise InvalidReadingsError(f"Missing required column {column}")
        if types[column] not in allowed:
            raise InvalidReadingsError(f"Column {column} has type {types[column]}")

    checks = readings.agg(
        F.count_distinct("LOCATION").alias("stations"),
        F.count("*").alias("rows"),
        F.count_distinct("DTG").alias("timestamps"),
        F.count_if(F.col("DTG").isNull()).alias("null_timestamps"),
    ).first()
    assert checks is not None  # a global aggregate always returns one row

    if checks["stations"] != 1:
        # Waves are defined per station; mixing stations would merge their days.
        raise InvalidReadingsError(f"Expected one station, found {checks['stations']}")
    if checks["null_timestamps"]:
        raise InvalidReadingsError(f"{checks['null_timestamps']} readings have no timestamp")
    if checks["rows"] != checks["timestamps"]:
        duplicates = checks["rows"] - checks["timestamps"]
        raise InvalidReadingsError(f"{duplicates} readings share a timestamp with another")


def write_csv(frame: DataFrame, path: Path) -> None:
    """Write a small result as one CSV file.

    The wave tables have tens of rows, so collecting them is cheap. On Databricks these would be
    Delta tables written with saveAsTable, which Power BI can read directly.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(frame.columns)
        writer.writerows(tuple(row) for row in frame.collect())
