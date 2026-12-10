import csv
from datetime import datetime, timedelta
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.types import (
    DoubleType,
    StringType,
    StructField,
    StructType,
    TimestampNTZType,
)

from heatwaves.cli import parse_args, run
from heatwaves.daily import DEFAULT_MIN_COVERAGE

SCHEMA = StructType(
    [
        StructField("DTG", TimestampNTZType()),
        StructField("LOCATION", StringType()),
        StructField("TX_DRYB_10", DoubleType()),
        StructField("TN_DRYB_10", DoubleType()),
    ]
)


def test_defaults_point_at_local_data() -> None:
    args = parse_args([])

    assert (args.input, args.output) == ("data/knmi.parquet", "data/output")
    assert args.min_coverage == DEFAULT_MIN_COVERAGE


def test_run_writes_both_wave_tables(spark: SparkSession, tmp_path: Path) -> None:
    # Six full days in July 2020: three tropical (31.0) and three summer (26.0) days.
    maxes = [26.0, 31.0, 31.0, 31.0, 26.0, 26.0]
    start = datetime(2020, 7, 1)
    rows = [
        (start + timedelta(days=day, minutes=10 * (i + 1)), "260_T_a", tx, tx - 10)
        for day, tx in enumerate(maxes)
        for i in range(144)
    ]
    source = tmp_path / "readings.parquet"
    spark.createDataFrame(rows, SCHEMA).write.parquet(str(source))
    output = tmp_path / "output"

    run(spark, str(source), output, min_coverage=DEFAULT_MIN_COVERAGE)

    with (output / "heatwaves.csv").open() as handle:
        assert list(csv.reader(handle)) == [
            ["from_date", "to_date", "duration_days", "tropical_days", "max_temp"],
            ["2020-07-01", "2020-07-06", "6", "3", "31.0"],
        ]
    with (output / "coldwaves.csv").open() as handle:
        assert list(csv.reader(handle)) == [
            ["from_date", "to_date", "duration_days", "high_frost_days", "min_temp"],
        ]
