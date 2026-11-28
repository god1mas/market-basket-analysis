import csv
import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("Market Basket - Basket Transformation")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

SOURCE = (
    "hdfs://127.0.0.1:9000"
    "/market-basket-analysis/processed/online_retail_cleaned"
)

DESTINATION = (
    "hdfs://127.0.0.1:9000"
    "/market-basket-analysis/processed/market_baskets"
)

OUTPUT = Path("results/fpgrowth")
OUTPUT.mkdir(parents=True, exist_ok=True)

df = spark.read.parquet(SOURCE)

try:
    print("\n=== BASKET TRANSFORMATION ===")

    total_rows = df.count()
    unique_pairs = (
        df.select("InvoiceNo", "StockCode")
        .distinct()
        .count()
    )

    baskets = (
        df.groupBy("InvoiceNo")
        .agg(
            F.sort_array(
                F.collect_set("StockCode")
            ).alias("items")
        )
        .withColumn(
            "basket_size", F.size("items")
        )
        .cache()
    )

    total_baskets = baskets.count()

    print("Input Rows:", total_rows)
    print("Unique Invoice-Product Pairs:", unique_pairs)
    print("Total Baskets:", total_baskets)

    print("\n=== BASKET SCHEMA ===")
    baskets.printSchema()

    print("\n=== SAMPLE BASKETS ===")

    baskets.orderBy("InvoiceNo").show(
        5, truncate=65
    )

    # Export basket dataset to HDFS
    baskets.write.mode("errorifexists").parquet(
        DESTINATION
    )

    # Read exported dataset for verification
    verified = spark.read.parquet(DESTINATION).cache()

    stats = verified.agg(
        F.count("*").alias("total_baskets"),
        F.countDistinct("InvoiceNo").alias("unique_invoices"),
        F.min("basket_size").alias("min_basket_size"),
        F.max("basket_size").alias("max_basket_size"),
        F.avg("basket_size").alias("avg_basket_size"),
        F.sum("basket_size").alias("total_items"),
        F.percentile_approx(
            "basket_size", [0.5, 0.95, 0.99], 10000
        ).alias("size_percentiles"),
        F.sum(
            F.when(F.col("basket_size") == 1, 1)
            .otherwise(0)
        ).alias("single_item_baskets"),
        F.sum(
            F.when(F.col("basket_size") >= 2, 1)
            .otherwise(0)
        ).alias("multi_item_baskets")
    ).first().asDict()

    stats["avg_basket_size"] = round(
        stats["avg_basket_size"], 4
    )

    print("\n=== BASKET STATISTICS ===")

    for key, value in stats.items():
        print(f"{key}: {value}")

    invalid_baskets = verified.filter(
        F.col("InvoiceNo").isNull() |
        F.col("items").isNull() |
        (F.size("items") <= 0) |
        (F.size("items") != F.col("basket_size")) |
        (
            F.size("items") !=
            F.size(F.array_distinct("items"))
        ) |
        F.exists(
            "items",
            lambda x: x.isNull() | (F.trim(x) == "")
        )
    ).count()

    # Compare basket distribution with Phase 5
    distribution = verified.withColumn(
        "group_id",
        F.when(F.col("basket_size") == 1, 1)
        .when(F.col("basket_size") <= 5, 2)
        .when(F.col("basket_size") <= 10, 3)
        .when(F.col("basket_size") <= 20, 4)
        .when(F.col("basket_size") <= 50, 5)
        .otherwise(6)
    ).groupBy("group_id").count().collect()

    actual_distribution = {
        row["group_id"]: row["count"]
        for row in distribution
    }

    with open(
        "results/eda/basket_distribution.csv",
        encoding="utf-8"
    ) as file:
        expected_distribution = {
            int(row["group_id"]): int(row["transactions"])
            for row in csv.DictReader(file)
        }

    # Verification
    assert total_rows == 522540
    assert total_baskets == 19773

    assert (
        stats["total_baskets"] ==
        stats["unique_invoices"] ==
        total_baskets
    )

    assert stats["total_items"] == unique_pairs
    assert invalid_baskets == 0
    assert actual_distribution == expected_distribution

    assert (
        stats["single_item_baskets"] +
        stats["multi_item_baskets"] ==
        total_baskets
    )

    report = {
        "input_rows": total_rows,
        "unique_invoice_product_pairs": unique_pairs,
        "basket_statistics": stats,
        "invalid_baskets": invalid_baskets,
        "basket_distribution": actual_distribution,
        "single_item_baskets_included": True,
        "source": SOURCE,
        "output_path": DESTINATION,
        "status": "PASS"
    }

    report_path = OUTPUT / "basket_summary.json"

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n=== BASKET VERIFICATION ===")
    print("Invalid Baskets:", invalid_baskets)
    print("Unique Invoice Verification: PASS")
    print("Unique Item Verification: PASS")
    print("EDA Distribution Consistency: PASS")
    print("HDFS Parquet Export: PASS")
    print("Report:", report_path)
    print("MARKET BASKET TRANSFORMATION: PASS")

    verified.unpersist()
    baskets.unpersist()

finally:
    spark.stop()
