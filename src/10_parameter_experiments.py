import csv
import json
import math
import random

from pathlib import Path
from time import perf_counter
from statistics import median

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml.fpm import FPGrowth

spark = (
    SparkSession.builder
    .appName("Market Basket - Parameter Experiments")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

SOURCE = (
    "hdfs://127.0.0.1:9000"
    "/market-basket-analysis/processed/market_baskets"
)

OUTPUT = Path("results/experiments")
OUTPUT.mkdir(parents=True, exist_ok=True)

REPETITIONS = 3
SEED = 42

CONFIGS = [
    ("E1", 0.01, 0.50),
    ("E2", 0.02, 0.50),
    ("E3", 0.03, 0.50),
    ("E4", 0.05, 0.50),
    ("E5", 0.03, 0.30),
    ("E6", 0.03, 0.70)
]

baskets = spark.read.parquet(SOURCE).select("items").cache()

def save_csv(filename, rows):
    with (OUTPUT / filename).open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)

def save_json(filename, data):
    (OUTPUT / filename).write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )

def run_experiment(
    experiment_id, support, confidence, repetition
):
    itemsets = None
    rules = None

    try:
        start = perf_counter()

        model = FPGrowth(
            itemsCol="items",
            minSupport=support,
            minConfidence=confidence,
            numPartitions=4
        ).fit(baskets)

        itemsets = model.freqItemsets.cache()
        itemset_count = itemsets.count()

        training_time = perf_counter() - start

        start = perf_counter()

        rules = model.associationRules.cache()
        rule_count = rules.count()

        rule_time = perf_counter() - start

        itemset_stats = itemsets.agg(
            F.max(F.size("items")).alias("max_itemset_size"),
            F.min("freq").alias("minimum_frequency")
        ).first().asDict()

        rule_stats = rules.agg(
            F.avg("confidence").alias("avg_confidence"),
            F.avg("lift").alias("avg_lift"),
            F.max("lift").alias("max_lift"),
            F.min("confidence").alias("minimum_confidence"),
            F.sum(
                F.when(F.col("lift") > 1, 1).otherwise(0)
            ).alias("positive_lift_rules")
        ).first().asDict()

        assert itemset_count > 0

        assert (
            itemset_stats["minimum_frequency"] >=
            math.ceil(support * total_baskets)
        )

        if rule_count > 0:
            assert (
                rule_stats["minimum_confidence"] >=
                confidence - 1e-10
            )

        return {
            "experiment_id": experiment_id,
            "repetition": repetition,
            "total_baskets": total_baskets,
            "min_support": support,
            "min_confidence": confidence,
            "frequent_itemsets": itemset_count,
            "association_rules": rule_count,
            "max_itemset_size": itemset_stats[
                "max_itemset_size"
            ],
            "positive_lift_rules": (
                rule_stats["positive_lift_rules"] or 0
            ),
            "avg_confidence": rule_stats["avg_confidence"],
            "avg_lift": rule_stats["avg_lift"],
            "max_lift": rule_stats["max_lift"],
            "training_seconds": round(training_time, 6),
            "rule_seconds": round(rule_time, 6),
            "total_seconds": round(
                training_time + rule_time, 6
            )
        }

    finally:
        if itemsets is not None:
            itemsets.unpersist(blocking=True)

        if rules is not None:
            rules.unpersist(blocking=True)

try:
    total_baskets = baskets.count()
    assert total_baskets == 19773

    print("\n=== EXPERIMENT CONFIGURATION ===")
    print("Total Baskets:", total_baskets)
    print("Configurations:", len(CONFIGS))
    print("Repetitions:", REPETITIONS)
    print("Total Measured Runs:", len(CONFIGS) * REPETITIONS)
    print("Spark Version:", spark.version)

    # JVM and Spark warm-up
    print("\n=== WARM-UP ===", flush=True)

    run_experiment("WARMUP", 0.03, 0.50, 0)

    print("Warm-up: COMPLETE")

    # Parameter experiments
    raw_results = []
    rng = random.Random(SEED)

    print("\n=== PARAMETER EXPERIMENTS ===")

    for repetition in range(1, REPETITIONS + 1):

        order = CONFIGS.copy()
        rng.shuffle(order)

        for experiment_id, support, confidence in order:

            print(
                f"\nRunning {experiment_id} | "
                f"Repetition {repetition} | "
                f"Support={support} | "
                f"Confidence={confidence}",
                flush=True
            )

            result = run_experiment(
                experiment_id,
                support,
                confidence,
                repetition
            )

            raw_results.append(result)

            # Preserve completed runs
            save_csv(
                "parameter_experiments_raw.csv",
                raw_results
            )

            print(
                f"Itemsets={result['frequent_itemsets']} | "
                f"Rules={result['association_rules']} | "
                f"Time={result['total_seconds']:.4f}s",
                flush=True
            )

    # Aggregate repeated runs
    summary = []

    for experiment_id, support, confidence in CONFIGS:

        group = [
            row for row in raw_results
            if row["experiment_id"] == experiment_id
        ]

        assert len(group) == REPETITIONS

        for key in [
            "frequent_itemsets",
            "association_rules",
            "max_itemset_size",
            "positive_lift_rules"
        ]:
            assert len({row[key] for row in group}) == 1

        first = group[0]

        summary.append({
            "experiment_id": experiment_id,
            "min_support": support,
            "min_confidence": confidence,
            "total_baskets": total_baskets,
            "repetitions": REPETITIONS,
            "frequent_itemsets": first["frequent_itemsets"],
            "association_rules": first["association_rules"],
            "max_itemset_size": first["max_itemset_size"],
            "positive_lift_rules": first["positive_lift_rules"],
            "avg_confidence": first["avg_confidence"],
            "avg_lift": first["avg_lift"],
            "max_lift": first["max_lift"],
            "median_training_seconds": round(median(
                row["training_seconds"] for row in group
            ), 4),
            "median_rule_seconds": round(median(
                row["rule_seconds"] for row in group
            ), 4),
            "median_total_seconds": round(median(
                row["total_seconds"] for row in group
            ), 4),
            "min_total_seconds": round(min(
                row["total_seconds"] for row in group
            ), 4),
            "max_total_seconds": round(max(
                row["total_seconds"] for row in group
            ), 4)
        })

    # Verify experiment consistency
    by_id = {
        row["experiment_id"]: row for row in summary
    }

    assert len(raw_results) == 18

    assert by_id["E3"]["frequent_itemsets"] == 143
    assert by_id["E3"]["association_rules"] == 14

    support_group = ["E1", "E2", "E3", "E4"]

    for key in ["frequent_itemsets", "association_rules"]:

        counts = [
            by_id[e][key] for e in support_group
        ]

        assert counts == sorted(counts, reverse=True)

    assert (
        by_id["E5"]["frequent_itemsets"] ==
        by_id["E3"]["frequent_itemsets"] ==
        by_id["E6"]["frequent_itemsets"]
    )

    assert (
        by_id["E5"]["association_rules"] >=
        by_id["E3"]["association_rules"] >=
        by_id["E6"]["association_rules"]
    )

    print("\n=== PARAMETER EXPERIMENT SUMMARY ===")

    print(
        f"{'ID':<5}{'Support':<10}{'Confidence':<12}"
        f"{'Itemsets':<10}{'Rules':<10}"
        f"{'Median(s)':<12}"
    )

    for row in summary:
        print(
            f"{row['experiment_id']:<5}"
            f"{row['min_support']:<10.2f}"
            f"{row['min_confidence']:<12.2f}"
            f"{row['frequent_itemsets']:<10}"
            f"{row['association_rules']:<10}"
            f"{row['median_total_seconds']:<12.4f}"
        )

    save_csv(
        "parameter_experiments_summary.csv",
        summary
    )

    save_json(
        "parameter_experiments.json",
        {
            "algorithm": "FP-Growth",
            "spark_version": spark.version,
            "repetitions": REPETITIONS,
            "seed": SEED,
            "num_partitions": 4,
            "warmup_runs": 1,
            "measured_runs": len(raw_results),
            "raw_results": raw_results,
            "summary": summary,
            "status": "PASS"
        }
    )

    print("\n=== EXPERIMENT VERIFICATION ===")
    print("Completed Runs: 18/18")
    print("Baseline Consistency: PASS")
    print("Repeated Run Consistency: PASS")
    print("Support Effect Verification: PASS")
    print("Confidence Effect Verification: PASS")
    print("CSV Export: PASS")
    print("JSON Export: PASS")
    print("PARAMETER EXPERIMENTS: PASS")

finally:
    baskets.unpersist()
    spark.stop()
