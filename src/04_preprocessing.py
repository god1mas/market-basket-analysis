import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("Market Basket - Data Preprocessing")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

SOURCE = (
    "hdfs://127.0.0.1:9000"
    "/market-basket-analysis/raw/online_retail.csv"
)

DESTINATION = (
    "hdfs://127.0.0.1:9000"
    "/market-basket-analysis/processed/online_retail_cleaned"
)

NON_PRODUCT_CODES = [
    "POST",
    "DOT",
    "M",
    "C2",
    "BANK CHARGES",
    "AMAZONFEE",
    "S",
    "B"
]

raw = (
    spark.read
    .option("header", "true")
    .option("escape", '"')
    .option("mode", "FAILFAST")
    .csv(SOURCE)
    .cache()
)

stages = []

def record_stage(name, before, after):
    stages.append({
        "stage": name,
        "before": before,
        "after": after,
        "removed": before - after
    })

    print(f"\n{name}")
    print(f"Before : {before:,}")
    print(f"After  : {after:,}")
    print(f"Removed: {before - after:,}")

try:
    print("=== DATA PREPROCESSING ===")

    total_raw = raw.count()
    assert total_raw == 541909

    print("Raw Rows:", total_raw)

    # 1. Remove exact duplicates
    df = raw.dropDuplicates()
    current = df.count()

    record_stage(
        "Remove Exact Duplicates",
        total_raw,
        current
    )

    # 2. Normalize and convert data types
    df = df.select(
        F.upper(F.trim("InvoiceNo")).alias("InvoiceNo"),
        F.upper(F.trim("StockCode")).alias("StockCode"),
        F.trim("Description").alias("Description"),
        F.expr("try_cast(Quantity AS INT)").alias("Quantity"),
        F.expr("try_cast(InvoiceDate AS TIMESTAMP)").alias("InvoiceDate"),
        F.expr("try_cast(UnitPrice AS DECIMAL(18,6))").alias("UnitPrice"),
        F.trim("CustomerID").alias("CustomerID"),
        F.trim("Country").alias("Country")
    )

    df = df.dropna(subset=[
        "InvoiceNo",
        "StockCode",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "Country"
    ]).filter(
        (F.col("InvoiceNo") != "") &
        (F.col("StockCode") != "")
    )

    after = df.count()
    record_stage("Validate Required Fields", current, after)
    current = after

    # 3. Remove cancelled transactions
    df = df.filter(
        ~F.col("InvoiceNo").startswith("C")
    )

    after = df.count()
    record_stage("Remove Cancellations", current, after)
    current = after

    # 4. Keep positive quantities
    df = df.filter(F.col("Quantity") > 0)

    after = df.count()
    record_stage("Filter Invalid Quantity", current, after)
    current = after

    # 5. Keep positive prices
    df = df.filter(F.col("UnitPrice") > 0)

    after = df.count()
    record_stage("Filter Invalid Price", current, after)
    current = after

    # 6. Remove non-product entries
    df = df.filter(
        (~F.col("StockCode").isin(NON_PRODUCT_CODES)) &
        (~F.col("StockCode").startswith("GIFT_"))
    )

    df = df.cache()

    total_clean = df.count()

    record_stage(
        "Remove Non-Product Entries",
        current,
        total_clean
    )

    removed = total_raw - total_clean
    retention = round(total_clean / total_raw * 100, 2)

    assert total_clean > 0
    assert removed == sum(s["removed"] for s in stages)

    print("\n=== CLEANED DATASET SCHEMA ===")
    df.printSchema()

    print("\n=== CLEANED DATA SAMPLE ===")
    df.show(5, truncate=25)

    print("\n=== CLEANING SUMMARY ===")
    print("Original Rows:", total_raw)
    print("Cleaned Rows:", total_clean)
    print("Removed Rows:", removed)
    print("Data Retention:", retention, "%")

    # 7. Save cleaned dataset to HDFS
    df.write.mode("errorifexists").parquet(DESTINATION)

    report = {
        "original_rows": total_raw,
        "cleaned_rows": total_clean,
        "removed_rows": removed,
        "retention_percent": retention,
        "cleaning_stages": stages,
        "excluded_stock_codes": NON_PRODUCT_CODES,
        "excluded_stock_prefixes": ["GIFT_"],
        "customer_id_required": False,
        "timestamp_timezone": "UTC",
        "raw_start_date": "2010-12-01 08:26:00",
        "raw_end_date": "2011-12-09 12:50:00",
        "output_path": DESTINATION
    }

    output = Path("results/eda/cleaning_summary.json")

    output.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n=== EXPORT RESULT ===")
    print("HDFS Output:", DESTINATION)
    print("Local Report:", output)
    print("DATA PREPROCESSING: PASS")

    df.unpersist()

finally:
    raw.unpersist()
    spark.stop()
