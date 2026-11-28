from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("Market Basket Analysis - Dataset Reading")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    path = (
        "hdfs://127.0.0.1:9000"
        "/market-basket-analysis/raw/online_retail.csv"
    )

    df = (
        spark.read
        .option("header", "true")
        .option("inferSchema", "false")
        .option("encoding", "UTF-8")
        .option("escape", '"')
        .option("mode", "FAILFAST")
        .csv(path)
    )

    expected_columns = [
        "InvoiceNo", "StockCode", "Description",
        "Quantity", "InvoiceDate", "UnitPrice",
        "CustomerID", "Country"
    ]

    print("\n=== SPARK DATASET INFORMATION ===")
    print("Spark Version:", spark.version)
    print("Hadoop Client:", spark._jvm.org.apache.hadoop.util.VersionInfo.getVersion())
    print("Source:", path)
    print("Partitions:", df.rdd.getNumPartitions())

    print("\n=== DATASET SCHEMA ===")
    df.printSchema()

    print("\n=== SAMPLE DATA ===")
    df.show(5, truncate=25)

    total_rows = df.count()
    total_columns = len(df.columns)

    print("\n=== DATASET VERIFICATION ===")
    print("Total Rows:", total_rows)
    print("Total Columns:", total_columns)

    assert total_rows == 541909
    assert total_columns == 8
    assert df.columns == expected_columns

    print("SPARK HDFS DATASET READ: PASS")

finally:
    spark.stop()
