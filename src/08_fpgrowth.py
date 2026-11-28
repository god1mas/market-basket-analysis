import csv
import json
import math
from time import perf_counter
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml.fpm import FPGrowth

spark = (
    SparkSession.builder
    .appName("Market Basket - FP-Growth")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

SOURCE = (
    "hdfs://127.0.0.1:9000"
    "/market-basket-analysis/processed/market_baskets"
)

MIN_SUPPORT = 0.03
MIN_CONFIDENCE = 0.50
NUM_PARTITIONS = 4

OUTPUT = Path("results/fpgrowth")
OUTPUT.mkdir(parents=True, exist_ok=True)

baskets = spark.read.parquet(SOURCE).select("items").cache()

def export_csv(filename, rows, columns):
    with (OUTPUT / filename).open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for row in rows:
            writer.writerow({
                k: json.dumps(v) if isinstance(v, list) else v
                for k, v in row.items()
            })

try:
    total_baskets = baskets.count()
    assert total_baskets == 19773

    print("\n=== FP-GROWTH CONFIGURATION ===")
    print("Spark Version:", spark.version)
    print("Total Baskets:", total_baskets)
    print("Min Support:", MIN_SUPPORT)
    print("Min Confidence:", MIN_CONFIDENCE)
    print("Partitions:", NUM_PARTITIONS)
    print(
        "Minimum Itemset Frequency:",
        math.ceil(MIN_SUPPORT * total_baskets)
    )

    # 1. Train FP-Growth and materialize itemsets
    print("\n=== FP-GROWTH TRAINING ===", flush=True)

    start = perf_counter()

    model = FPGrowth(
        itemsCol="items",
        minSupport=MIN_SUPPORT,
        minConfidence=MIN_CONFIDENCE,
        numPartitions=NUM_PARTITIONS
    ).fit(baskets)

    itemsets = (
        model.freqItemsets
        .withColumn("items", F.sort_array("items"))
        .withColumn("itemset_size", F.size("items"))
        .withColumn(
            "support",
            F.col("freq") / F.lit(total_baskets)
        )
        .cache()
    )

    itemset_count = itemsets.count()
    training_seconds = perf_counter() - start

    print("Frequent Itemsets:", itemset_count)
    print("Training + Itemsets Time:", round(training_seconds, 4))
    print("FP-GROWTH TRAINING: PASS")

    # 2. Generate and materialize association rules
    print("\n=== ASSOCIATION RULE GENERATION ===", flush=True)

    start = perf_counter()

    rules = (
        model.associationRules
        .withColumn(
            "antecedent",
            F.sort_array("antecedent")
        )
        .withColumn(
            "consequent",
            F.sort_array("consequent")
        )
        .cache()
    )

    rule_count = rules.count()
    rule_seconds = perf_counter() - start

    print("Association Rules:", rule_count)
    print("Rule Generation Time:", round(rule_seconds, 4))

    # Bound driver-side collection
    if itemset_count > 100000 or rule_count > 100000:
        raise RuntimeError(
            "Too many results for safe local export."
        )

    itemset_rows = [
        row.asDict()
        for row in itemsets.orderBy(
            F.desc("freq"), "items"
        ).collect()
    ]

    freq_lookup = {
        tuple(row["items"]): row["freq"]
        for row in itemset_rows
    }

    rule_rows = []

    for row in rules.orderBy(
        F.desc("lift"),
        F.desc("confidence"),
        "antecedent",
        "consequent"
    ).toLocalIterator():

        antecedent = row["antecedent"]
        consequent = row["consequent"]

        union = tuple(sorted(set(antecedent + consequent)))

        frequency = freq_lookup[union]
        support = frequency / total_baskets

        rule_rows.append({
            "antecedent": antecedent,
            "consequent": consequent,
            "frequency": frequency,
            "support": support,
            "confidence": row["confidence"],
            "lift": row["lift"]
        })

    # 3. Basic verification
    assert itemset_count > 0
    assert rule_count > 0
    assert len(freq_lookup) == itemset_count

    for row in itemset_rows:
        assert row["support"] >= MIN_SUPPORT - 1e-10
        assert row["support"] <= 1

    for row in rule_rows:
        assert row["support"] >= MIN_SUPPORT - 1e-10
        assert row["confidence"] >= MIN_CONFIDENCE - 1e-10
        assert row["confidence"] <= 1 + 1e-10
        assert math.isfinite(row["lift"])
        assert row["lift"] > 0
        assert not set(row["antecedent"]).intersection(
            row["consequent"]
        )

    # Compare most popular product with Phase 5
    assert freq_lookup[("85123A",)] == 2265

    # 4. Display results
    print("\n=== TOP 10 FREQUENT ITEMSETS ===")

    itemsets.orderBy(
        F.desc("freq"), "items"
    ).show(10, truncate=False)

    print("\n=== TOP 10 PRODUCT COMBINATIONS ===")

    itemsets.filter(
        F.col("itemset_size") >= 2
    ).orderBy(
        F.desc("freq"), "items"
    ).show(10, truncate=False)

    print("\n=== TOP 10 ASSOCIATION RULES BY LIFT ===")

    for index, row in enumerate(rule_rows[:10], 1):
        print(
            f"{index}. {row['antecedent']} -> "
            f"{row['consequent']} | "
            f"Support={row['support']:.4f} | "
            f"Confidence={row['confidence']:.4f} | "
            f"Lift={row['lift']:.4f}"
        )

    # 5. Summary statistics
    size_distribution = {}

    for row in itemset_rows:
        size = str(row["itemset_size"])
        size_distribution[size] = size_distribution.get(size, 0) + 1

    summary = {
        "algorithm": "FP-Growth",
        "spark_version": spark.version,
        "total_baskets": total_baskets,
        "min_support": MIN_SUPPORT,
        "min_confidence": MIN_CONFIDENCE,
        "num_partitions": NUM_PARTITIONS,
        "frequent_itemsets": itemset_count,
        "association_rules": rule_count,
        "max_itemset_size": max(
            row["itemset_size"] for row in itemset_rows
        ),
        "itemset_size_distribution": size_distribution,
        "positive_lift_rules": sum(
            row["lift"] > 1 for row in rule_rows
        ),
        "average_confidence": sum(
            row["confidence"] for row in rule_rows
        ) / rule_count,
        "average_lift": sum(
            row["lift"] for row in rule_rows
        ) / rule_count,
        "max_lift": max(
            row["lift"] for row in rule_rows
        ),
        "training_seconds": round(training_seconds, 4),
        "rule_generation_seconds": round(rule_seconds, 4),
        "total_computation_seconds": round(
            training_seconds + rule_seconds, 4
        ),
        "source": SOURCE,
        "status": "PASS"
    }

    # 6. Export all results
    export_csv(
        "frequent_itemsets.csv",
        itemset_rows,
        ["items", "freq", "itemset_size", "support"]
    )

    export_csv(
        "association_rules.csv",
        rule_rows,
        [
            "antecedent", "consequent", "frequency",
            "support", "confidence", "lift"
        ]
    )

    for filename, data in [
        ("frequent_itemsets.json", itemset_rows),
        ("association_rules.json", rule_rows),
        ("fpgrowth_summary.json", summary)
    ]:
        (OUTPUT / filename).write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

    print("\n=== FP-GROWTH SUMMARY ===")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\n=== FP-GROWTH VERIFICATION ===")
    print("Support Threshold: PASS")
    print("Confidence Threshold: PASS")
    print("Lift Validity: PASS")
    print("EDA Frequency Consistency: PASS")
    print("CSV Export: PASS")
    print("JSON Export: PASS")
    print("FP-GROWTH IMPLEMENTATION: PASS")

    itemsets.unpersist()
    rules.unpersist()

finally:
    baskets.unpersist()
    spark.stop()
