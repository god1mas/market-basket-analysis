import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("Market Basket - Data Profiling")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

path = "hdfs://127.0.0.1:9000/market-basket-analysis/raw/online_retail.csv"

df = (
    spark.read
    .option("header", "true")
    .option("inferSchema", "false")
    .option("encoding", "UTF-8")
    .option("escape", '"')
    .option("mode", "FAILFAST")
    .csv(path)
    .cache()
)

def count_if(condition):
    return F.sum(F.when(condition, 1).otherwise(0))

try:
    total = df.count()

    missing = df.agg(*[
        count_if(
            F.col(c).isNull() |
            (F.trim(F.col(c)) == "")
        ).alias(c)
        for c in df.columns
    ]).first().asDict()

    print("\n=== MISSING VALUES ===")

    for column, count in missing.items():
        print(f"{column:15}: {count}")

    print("Total Missing Cells:", sum(missing.values()))

    typed = (
        df
        .withColumn(
            "_quantity",
            F.expr("try_cast(Quantity AS INT)")
        )
        .withColumn(
            "_price",
            F.expr("try_cast(UnitPrice AS DECIMAL(18,6))")
        )
        .withColumn(
            "_date",
            F.expr("try_cast(InvoiceDate AS TIMESTAMP)")
        )
    )

    issues = typed.agg(
        count_if(
            F.upper(F.trim(F.col("InvoiceNo"))).startswith("C")
        ).alias("cancelled_rows"),

        count_if(
            F.col("_quantity") < 0
        ).alias("negative_quantity"),

        count_if(
            F.col("_quantity") == 0
        ).alias("zero_quantity"),

        count_if(
            F.col("_price") < 0
        ).alias("negative_price"),

        count_if(
            F.col("_price") == 0
        ).alias("zero_price"),

        count_if(
            F.col("Quantity").isNotNull() &
            F.col("_quantity").isNull()
        ).alias("invalid_quantity"),

        count_if(
            F.col("UnitPrice").isNotNull() &
            F.col("_price").isNull()
        ).alias("invalid_price"),

        count_if(
            F.col("InvoiceDate").isNotNull() &
            F.col("_date").isNull()
        ).alias("invalid_date")
    ).first().asDict()

    duplicates = total - df.distinct().count()

    print("\n=== DATA QUALITY ISSUES ===")
    print("Exact Duplicate Rows:", duplicates)

    for key, value in issues.items():
        print(f"{key}: {value}")

    print("\n=== DATASET OVERVIEW ===")

    overview = {
        "total_rows": total,
        "total_columns": len(df.columns),
        "unique_invoices": df.select("InvoiceNo").distinct().count(),
        "unique_stock_codes": df.select("StockCode").distinct().count(),
        "unique_customers": df.select("CustomerID").dropna().distinct().count(),
        "unique_countries": df.select("Country").distinct().count()
    }

    for key, value in overview.items():
        print(f"{key}: {value}")

    dates = typed.agg(
        F.min("_date").alias("start_date"),
        F.max("_date").alias("end_date")
    ).first().asDict()

    print("Start Date:", dates["start_date"])
    print("End Date:", dates["end_date"])

    print("\n=== PROFILING VERIFICATION ===")

    assert total == 541909
    assert len(df.columns) == 8

    report = {
        "overview": overview,
        "missing_values": missing,
        "total_missing_cells": sum(missing.values()),
        "duplicate_rows": duplicates,
        "quality_issues": issues,
        "date_range": dates
    }

    output = Path("results/eda/raw_data_profile.json")

    output.write_text(
        json.dumps(report, indent=4, default=str),
        encoding="utf-8"
    )

    print("Report:", output)
    print("DATA PROFILING: PASS")

finally:
    df.unpersist()
    spark.stop()
