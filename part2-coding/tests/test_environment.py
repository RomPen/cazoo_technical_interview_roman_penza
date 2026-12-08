from pyspark.sql import SparkSession


def test_local_spark_session_runs() -> None:
    spark = SparkSession.builder.master("local[1]").appName("environment-check").getOrCreate()
    try:
        frame = spark.createDataFrame([(1,), (2,), (3,)], ["id"])

        assert frame.agg({"id": "sum"}).collect()[0][0] == 6
    finally:
        spark.stop()
