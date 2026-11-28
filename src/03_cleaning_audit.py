from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("Market Basket - Cleaning Audit")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    path = "hdfs://127.0.0.1:9000/market-basket-analysis/raw/online_retail.csv"

    df = (
        spark.read
        .option("header", "true")
        .option("escape", '"')
        .option("mode", "FAILFAST")
        .csv(path)
    )

    valid_purchase = df.filter(
        (~F.upper(F.trim(F.col("InvoiceNo"))).startswith("C")) &
        (F.col("Quantity").cast("int") > 0) &
        (F.col("UnitPrice").cast("decimal(18,6)") > 0)
    )

    print("\n=== NON-STANDARD STOCK CODES ===")

    (
        valid_purchase
        .filter(
            ~F.upper(F.trim(F.col("StockCode")))
            .rlike("^[0-9]{5}[A-Z]*$")
        )
        .groupBy("StockCode")
        .agg(
            F.count("*").alias("rows"),
            F.first("Description", ignorenulls=True)
            .alias("description")
        )
        .orderBy(F.desc("rows"))
        .show(100, truncate=False)
    )

    print("\n=== MISSING VALUES IN VALID PURCHASES ===")

    valid_purchase.agg(
        F.sum(
            F.when(F.col("Description").isNull(), 1)
            .otherwise(0)
        ).alias("missing_description"),

        F.sum(
            F.when(F.col("CustomerID").isNull(), 1)
            .otherwise(0)
        ).alias("missing_customer_id")
    ).show()

    print("\n=== DATE RANGE VERIFICATION ===")

    df.agg(
        F.min("InvoiceDate").alias("raw_start_date"),
        F.max("InvoiceDate").alias("raw_end_date"),

        F.date_format(
            F.min(F.to_timestamp("InvoiceDate")),
            "yyyy-MM-dd HH:mm:ss"
        ).alias("spark_start_date"),

        F.date_format(
            F.max(F.to_timestamp("InvoiceDate")),
            "yyyy-MM-dd HH:mm:ss"
        ).alias("spark_end_date")
    ).show(truncate=False)

    print("CLEANING AUDIT: COMPLETE")

finally:
    spark.stop()
