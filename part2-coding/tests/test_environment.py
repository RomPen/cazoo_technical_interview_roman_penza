from pyspark.sql import SparkSession


def test_local_spark_session_runs(spark: SparkSession) -> None:
    frame = spark.createDataFrame([(1,), (2,), (3,)], ["id"])

    assert frame.agg({"id": "sum"}).collect()[0][0] == 6
