import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("Market Basket - Preprocessing Verification")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

path = (
    "hdfs://127.0.0.1:9000"
    "/market-basket-analysis/processed/online_retail_cleaned"
)

df = spark.read.parquet(path).cache()

def count_if(condition):
    return F.sum(F.when(condition, 1).otherwise(0))

try:
    summary = json.loads(
        Path("results/eda/cleaning_summary.json").read_text()
    )

    total = df.count()

    checks = df.agg(
        count_if(
            F.col("InvoiceNo").startswith("C")
        ).alias("cancelled_rows"),

        count_if(
            F.col("Quantity").isNull() |
            (F.col("Quantity") <= 0)
        ).alias("invalid_quantity"),

        count_if(
            F.col("UnitPrice").isNull() |
            (F.col("UnitPrice") <= 0)
        ).alias("invalid_price"),

        count_if(
            F.col("StockCode").isin(
                summary["excluded_stock_codes"]
            ) |
            F.col("StockCode").startswith("GIFT_")
        ).alias("non_product_entries"),

        count_if(
            F.col("InvoiceNo").isNull() |
            F.col("StockCode").isNull() |
            F.col("InvoiceDate").isNull() |
            F.col("Country").isNull() |
            (F.trim("InvoiceNo") == "") |
            (F.trim("StockCode") == "")
        ).alias("invalid_required_fields")

    ).first().asDict()

    print("\n=== BEFORE AND AFTER CLEANING ===")
    print("Original Rows:", summary["original_rows"])
    print("Cleaned Rows:", total)
    print("Removed Rows:", summary["removed_rows"])
    print("Data Retention:", summary["retention_percent"], "%")

    print("\n=== CLEANED DATA QUALITY ===")

    for key, value in checks.items():
        print(f"{key}: {value}")
        assert value == 0, f"Failed: {key}"

    stats = df.agg(
        F.countDistinct("InvoiceNo").alias("unique_invoices"),
        F.countDistinct("StockCode").alias("unique_products"),
        F.countDistinct("CustomerID").alias("unique_customers"),
        F.countDistinct("Country").alias("unique_countries"),
        count_if(
            F.col("CustomerID").isNull()
        ).alias("missing_customer_id"),
        count_if(
            F.col("Description").isNull() |
            (F.trim("Description") == "")
        ).alias("missing_description"),
        F.date_format(
            F.min("InvoiceDate"),
            "yyyy-MM-dd HH:mm:ss"
        ).alias("start_date"),
        F.date_format(
            F.max("InvoiceDate"),
            "yyyy-MM-dd HH:mm:ss"
        ).alias("end_date")
    ).first().asDict()

    print("\n=== CLEANED DATASET OVERVIEW ===")

    for key, value in stats.items():
        print(f"{key}: {value}")

    assert total == summary["cleaned_rows"] == 522540
    assert len(df.columns) == 8
    assert summary["original_rows"] - total == summary["removed_rows"]

    expected_types = {
        "InvoiceNo": "string",
        "StockCode": "string",
        "Description": "string",
        "Quantity": "int",
        "InvoiceDate": "timestamp",
        "UnitPrice": "decimal(18,6)",
        "CustomerID": "string",
        "Country": "string"
    }

    actual_types = {
        field.name: field.dataType.simpleString()
        for field in df.schema.fields
    }

    assert actual_types == expected_types

    report = {
        "total_rows": total,
        "total_columns": len(df.columns),
        "quality_checks": checks,
        "overview": stats,
        "schema": actual_types,
        "source": path,
        "status": "PASS"
    }

    output = Path("results/eda/cleaned_data_profile.json")

    output.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nReport:", output)
    print("PREPROCESSING VERIFICATION: PASS")

finally:
    df.unpersist()
    spark.stop()
