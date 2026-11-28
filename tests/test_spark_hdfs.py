import json
from pathlib import Path
from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("Market Basket - HDFS Integration Test")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    hdfs_path = (
        "hdfs://127.0.0.1:9000"
        "/market-basket-analysis/tests/test.txt"
    )

    print("\n=== SPARK HDFS INTEGRATION ===")
    print("Spark Version:", spark.version)
    print("Source:", hdfs_path)

    df = spark.read.text(hdfs_path)

    df.show(truncate=False)

    line_count = df.count()

    assert line_count == 5

    word_count = (
        df.rdd
        .flatMap(lambda row: row.value.split())
        .count()
    )

    assert word_count == 18

    print("Total Lines:", line_count)
    print("Total Words:", word_count)
    print("SPARK HDFS READ: PASS")

    result = {
        "_id": "environment_integration",
        "source": hdfs_path,
        "spark_version": spark.version,
        "total_lines": line_count,
        "total_words": word_count,
        "status": "PASS"
    }

    output = Path("tests/hdfs/integration-result.json")

    output.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    print("\n=== JSON EXPORT ===")
    print(result)
    print("JSON EXPORT: PASS")

finally:
    spark.stop()
