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
    .appName("Market Basket - Scalability Experiments")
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

MIN_SUPPORT = 0.03
MIN_CONFIDENCE = 0.50
REPETITIONS = 3
SEED = 42

SCALES = [
    ("S1", 25),
    ("S2", 50),
    ("S3", 75),
    ("S4", 100)
]

datasets = {}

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

def run_experiment(experiment_id, scale, repetition):
    baskets, basket_count = datasets[experiment_id]

    itemsets = None
    rules = None

    try:
        start = perf_counter()

        model = FPGrowth(
            itemsCol="items",
            minSupport=MIN_SUPPORT,
            minConfidence=MIN_CONFIDENCE,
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
            F.min("confidence").alias("minimum_confidence")
        ).first().asDict()

        assert itemset_count > 0

        assert (
            itemset_stats["minimum_frequency"] >=
            math.ceil(MIN_SUPPORT * basket_count)
        )

        if rule_count > 0:
            assert (
                rule_stats["minimum_confidence"] >=
                MIN_CONFIDENCE - 1e-10
            )

        return {
            "experiment_id": experiment_id,
            "repetition": repetition,
            "dataset_percent": scale,
            "total_baskets": basket_count,
            "min_support": MIN_SUPPORT,
            "min_confidence": MIN_CONFIDENCE,
            "frequent_itemsets": itemset_count,
            "association_rules": rule_count,
            "max_itemset_size": itemset_stats[
                "max_itemset_size"
            ],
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
    full = spark.read.parquet(SOURCE)

    full_count = full.count()
    assert full_count == 19773

    # Deterministic nested sampling
    ranked = full.withColumn(
        "_sample_hash",
        F.xxhash64("InvoiceNo", F.lit(SEED))
    ).orderBy("_sample_hash", "InvoiceNo")

    print("\n=== DATASET SCALE PREPARATION ===")

    for experiment_id, scale in SCALES:

        target = full_count * scale // 100

        sample = (
            ranked.limit(target)
            .repartition(4, "InvoiceNo")
            .select("items")
            .cache()
        )

        actual = sample.count()

        assert actual == target

        datasets[experiment_id] = (sample, actual)

        print(
            f"{experiment_id} | "
            f"Scale={scale}% | "
            f"Baskets={actual}"
        )

    print("\n=== EXPERIMENT CONFIGURATION ===")
    print("Min Support:", MIN_SUPPORT)
    print("Min Confidence:", MIN_CONFIDENCE)
    print("Repetitions:", REPETITIONS)
    print("Sampling Seed:", SEED)
    print("Total Measured Runs:", 12)

    # Warm-up, excluded from measured results
    print("\n=== WARM-UP ===", flush=True)

    run_experiment("S4", 100, 0)

    print("Warm-up: COMPLETE")

    # Run randomized experiments
    raw_results = []
    rng = random.Random(SEED)

    print("\n=== SCALABILITY EXPERIMENTS ===")

    for repetition in range(1, REPETITIONS + 1):

        order = SCALES.copy()
        rng.shuffle(order)

        for experiment_id, scale in order:

            print(
                f"\nRunning {experiment_id} | "
                f"Scale={scale}% | "
                f"Repetition={repetition}",
                flush=True
            )

            result = run_experiment(
                experiment_id, scale, repetition
            )

            raw_results.append(result)

            save_csv(
                "scalability_experiments_raw.csv",
                raw_results
            )

            print(
                f"Baskets={result['total_baskets']} | "
                f"Itemsets={result['frequent_itemsets']} | "
                f"Rules={result['association_rules']} | "
                f"Time={result['total_seconds']:.4f}s",
                flush=True
            )

    # Aggregate results
    summary = []

    for experiment_id, scale in SCALES:

        group = [
            row for row in raw_results
            if row["experiment_id"] == experiment_id
        ]

        assert len(group) == REPETITIONS

        for key in [
            "total_baskets",
            "frequent_itemsets",
            "association_rules",
            "max_itemset_size"
        ]:
            assert len({row[key] for row in group}) == 1

        first = group[0]

        summary.append({
            "experiment_id": experiment_id,
            "dataset_percent": scale,
            "total_baskets": first["total_baskets"],
            "min_support": MIN_SUPPORT,
            "min_confidence": MIN_CONFIDENCE,
            "repetitions": REPETITIONS,
            "frequent_itemsets": first["frequent_itemsets"],
            "association_rules": first["association_rules"],
            "max_itemset_size": first["max_itemset_size"],
            "avg_confidence": first["avg_confidence"],
            "avg_lift": first["avg_lift"],
            "max_lift": first["max_lift"],
            "median_training_seconds": round(median(
                r["training_seconds"] for r in group
            ), 4),
            "median_rule_seconds": round(median(
                r["rule_seconds"] for r in group
            ), 4),
            "median_total_seconds": round(median(
                r["total_seconds"] for r in group
            ), 4),
            "min_total_seconds": round(min(
                r["total_seconds"] for r in group
            ), 4),
            "max_total_seconds": round(max(
                r["total_seconds"] for r in group
            ), 4)
        })

    # Verification
    assert len(raw_results) == 12

    assert [
        row["total_baskets"] for row in summary
    ] == [4943, 9886, 14829, 19773]

    baseline = summary[-1]

    assert baseline["frequent_itemsets"] == 143
    assert baseline["association_rules"] == 14

    print("\n=== SCALABILITY EXPERIMENT SUMMARY ===")

    print(
        f"{'ID':<5}{'Scale':<9}{'Baskets':<10}"
        f"{'Itemsets':<10}{'Rules':<9}"
        f"{'Median(s)':<12}"
    )

    for row in summary:
        print(
            f"{row['experiment_id']:<5}"
            f"{str(row['dataset_percent']) + '%':<9}"
            f"{row['total_baskets']:<10}"
            f"{row['frequent_itemsets']:<10}"
            f"{row['association_rules']:<9}"
            f"{row['median_total_seconds']:<12.4f}"
        )

    save_csv(
        "scalability_experiments_summary.csv",
        summary
    )

    save_json(
        "scalability_experiments.json",
        {
            "algorithm": "FP-Growth",
            "spark_version": spark.version,
            "sampling_method": "deterministic_nested_hash",
            "seed": SEED,
            "num_partitions": 4,
            "repetitions": REPETITIONS,
            "warmup_runs": 1,
            "measured_runs": len(raw_results),
            "raw_results": raw_results,
            "summary": summary,
            "status": "PASS"
        }
    )

    print("\n=== SCALABILITY VERIFICATION ===")
    print("Completed Runs: 12/12")
    print("Dataset Size Verification: PASS")
    print("Repeated Run Consistency: PASS")
    print("Full Dataset Baseline: PASS")
    print("CSV Export: PASS")
    print("JSON Export: PASS")
    print("SCALABILITY EXPERIMENTS: PASS")

finally:
    for sample, _ in datasets.values():
        sample.unpersist()

    spark.stop()
