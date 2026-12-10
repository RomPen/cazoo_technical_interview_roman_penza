"""Command-line entry point: find heatwaves and coldwaves in a KNMI Parquet file."""

import argparse
import logging
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from heatwaves.daily import DEFAULT_MIN_COVERAGE, daily_temperatures
from heatwaves.io import read_readings, write_csv
from heatwaves.waves import coldwaves, heatwaves

log = logging.getLogger("heatwaves")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="data/knmi.parquet", help="KNMI 10-minute Parquet file")
    parser.add_argument("--output", default="data/output", help="directory for the CSV results")
    parser.add_argument(
        "--min-coverage",
        type=float,
        default=DEFAULT_MIN_COVERAGE,
        help=(
            "share of a day's 144 readings needed to trust its max and min (default "
            f"{DEFAULT_MIN_COVERAGE}); days below it break any wave they sit in"
        ),
    )
    return parser.parse_args(argv)


def build_spark() -> SparkSession:
    # KNMI timestamps are UTC; pinning the session time zone keeps results independent of the
    # machine. On Databricks the job cluster provides the session and this config.
    spark = (
        SparkSession.builder.appName("heatwaves")
        .master("local[*]")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def report_gaps(daily: DataFrame) -> None:
    """Log the days that cannot be part of a wave, so a reader knows where a run may be cut."""
    span = daily.agg(F.min("date").alias("first"), F.max("date").alias("last")).first()
    assert span is not None  # a global aggregate always returns one row
    expected_days = (span["last"] - span["first"]).days + 1
    missing = expected_days - daily.count()
    if missing:
        log.warning("%d days between %s and %s have no readings", missing, *span)

    low = daily.filter(F.col("max_temp").isNull() | F.col("min_temp").isNull())
    dates = [row["date"].isoformat() for row in low.orderBy("date").collect()]
    if dates:
        log.warning("%d days are below minimum coverage: %s", len(dates), ", ".join(dates))


def run(spark: SparkSession, input_path: str, output: Path, min_coverage: float) -> None:
    readings = read_readings(spark, input_path)
    daily = daily_temperatures(readings, min_coverage).cache()
    report_gaps(daily)

    for name, waves in (("heatwaves", heatwaves(daily)), ("coldwaves", coldwaves(daily))):
        print(f"\n{name.capitalize()}")
        waves.show(truncate=False)
        write_csv(waves, output / f"{name}.csv")
    log.info("Wrote results to %s", output.resolve())


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    log.setLevel(logging.INFO)
    args = parse_args(argv)
    spark = build_spark()
    try:
        run(spark, args.input, Path(args.output), args.min_coverage)
    finally:
        spark.stop()
