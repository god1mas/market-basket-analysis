import json
import math
from pathlib import Path
from itertools import combinations
from collections import defaultdict

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

spark = (
    SparkSession.builder
    .appName("Market Basket - FP-Growth Verification")
    .master("local[4]")
    .config("spark.sql.shuffle.partitions", "4")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

BASE = "hdfs://127.0.0.1:9000/market-basket-analysis/processed"

OUTPUT = Path("results/fpgrowth")

def load_json(filename):
    return json.loads(
        (OUTPUT / filename).read_text(encoding="utf-8")
    )

def save_json(filename, data):
    (OUTPUT / filename).write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

def assert_close(actual, expected):
    assert math.isclose(
        actual, expected,
        rel_tol=1e-9,
        abs_tol=1e-10
    ), f"Metric mismatch: {actual} != {expected}"

try:
    summary = load_json("fpgrowth_summary.json")
    itemsets = load_json("frequent_itemsets.json")
    rules = load_json("association_rules.json")

    min_support = summary["min_support"]
    min_confidence = summary["min_confidence"]

    baskets = spark.read.parquet(
        f"{BASE}/market_baskets"
    )

    # Build an independent item-to-basket index
    index = defaultdict(set)
    total_baskets = 0

    for row in baskets.select(
        "InvoiceNo", "items"
    ).toLocalIterator():

        total_baskets += 1

        for item in row["items"]:
            index[item].add(row["InvoiceNo"])

    assert total_baskets == 19773

    def frequency(items):
        return len(set.intersection(
            *(index[item] for item in items)
        ))

    # 1. Verify all frequent itemsets
    min_frequency = math.ceil(
        total_baskets * min_support
    )

    verified_itemsets = {}

    for row in itemsets:
        items = tuple(sorted(row["items"]))
        actual_frequency = frequency(items)

        assert actual_frequency == row["freq"]
        assert actual_frequency >= min_frequency

        assert_close(
            row["support"],
            actual_frequency / total_baskets
        )

        verified_itemsets[items] = actual_frequency

    assert len(verified_itemsets) == len(itemsets)

    # 2. Verify frequent singletons and pairs
    frequent_singles = sorted([
        item for item, invoices in index.items()
        if len(invoices) >= min_frequency
    ])

    expected_singles = {
        (item,) for item in frequent_singles
    }

    actual_singles = {
        items for items in verified_itemsets
        if len(items) == 1
    }

    assert actual_singles == expected_singles

    expected_pairs = {
        pair
        for pair in combinations(frequent_singles, 2)
        if frequency(pair) >= min_frequency
    }

    actual_pairs = {
        items for items in verified_itemsets
        if len(items) == 2
    }

    assert actual_pairs == expected_pairs

    # Check whether any frequent triples were missed
    for triple in combinations(frequent_singles, 3):

        if all(
            pair in expected_pairs
            for pair in combinations(triple, 2)
        ):
            assert frequency(triple) < min_frequency

    assert max(map(len, verified_itemsets)) == 2

    print("\n=== ITEMSET VERIFICATION ===")
    print("Total Baskets:", total_baskets)
    print("Verified Itemsets:", len(verified_itemsets))
    print("Frequent Singletons:", len(expected_singles))
    print("Frequent Pairs:", len(expected_pairs))
    print("Frequency Consistency: PASS")
    print("Itemset Completeness: PASS")

    # 3. Create product name catalog
    retail = spark.read.parquet(
        f"{BASE}/online_retail_cleaned"
    )

    window = Window.partitionBy("StockCode").orderBy(
        F.desc("count"),
        F.asc("Description")
    )

    names = (
        retail.groupBy("StockCode", "Description")
        .count()
        .withColumn("rn", F.row_number().over(window))
        .filter(F.col("rn") == 1)
        .select("StockCode", "Description")
        .collect()
    )

    catalog = {
        row["StockCode"]: row["Description"]
        for row in names
    }

    assert len(catalog) == 3799

    # 4. Recalculate support, confidence, and lift
    enriched_rules = []
    verified_rules = set()

    for row in rules:
        antecedent = tuple(sorted(row["antecedent"]))
        consequent = tuple(sorted(row["consequent"]))

        assert len(consequent) == 1
        assert not set(antecedent).intersection(consequent)

        union = tuple(sorted(antecedent + consequent))

        freq_a = frequency(antecedent)
        freq_b = frequency(consequent)
        freq_ab = frequency(union)

        support = freq_ab / total_baskets
        confidence = freq_ab / freq_a
        lift = confidence / (freq_b / total_baskets)

        assert freq_ab == row["frequency"]

        assert_close(row["support"], support)
        assert_close(row["confidence"], confidence)
        assert_close(row["lift"], lift)

        assert support >= min_support - 1e-10
        assert confidence >= min_confidence - 1e-10

        verified_rules.add((antecedent, consequent))

        enriched_rules.append({
            **row,
            "antecedent_names": [
                catalog[item] for item in antecedent
            ],
            "consequent_names": [
                catalog[item] for item in consequent
            ],
            "antecedent_frequency": freq_a,
            "consequent_frequency": freq_b
        })

    # Verify completeness of association rules
    expected_rules = set()

    for pair in expected_pairs:
        for a, b in [pair, pair[::-1]]:
            confidence = frequency(pair) / frequency((a,))

            if confidence >= min_confidence:
                expected_rules.add(((a,), (b,)))

    assert verified_rules == expected_rules
    assert len(rules) == len(verified_rules)
    assert len(rules) == summary["association_rules"]

    print("\n=== ASSOCIATION RULE VERIFICATION ===")
    print("Verified Rules:", len(verified_rules))
    print("Support Calculation: PASS")
    print("Confidence Calculation: PASS")
    print("Lift Calculation: PASS")
    print("Rule Completeness: PASS")

    # 5. Enrich itemsets with product names
    enriched_itemsets = [
        {
            **row,
            "product_names": [
                catalog[item] for item in row["items"]
            ]
        }
        for row in itemsets
    ]

    save_json("product_catalog.json", catalog)

    save_json(
        "frequent_itemsets_enriched.json",
        enriched_itemsets
    )

    save_json(
        "association_rules_enriched.json",
        enriched_rules
    )

    report = {
        "total_baskets": total_baskets,
        "verified_itemsets": len(verified_itemsets),
        "verified_rules": len(verified_rules),
        "frequent_singletons": len(expected_singles),
        "frequent_pairs": len(expected_pairs),
        "product_catalog_size": len(catalog),
        "itemset_completeness": "PASS",
        "rule_completeness": "PASS",
        "support_verification": "PASS",
        "confidence_verification": "PASS",
        "lift_verification": "PASS",
        "status": "PASS"
    }

    save_json("fpgrowth_verification.json", report)

    print("\n=== TOP 3 VERIFIED RULES ===")

    for i, row in enumerate(enriched_rules[:3], 1):

        print(f"\nRule {i}")
        print("IF :", " + ".join(row["antecedent_names"]))
        print("THEN:", " + ".join(row["consequent_names"]))
        print(f"Support: {row['support']:.2%}")
        print(f"Confidence: {row['confidence']:.2%}")
        print(f"Lift: {row['lift']:.4f}")

    print("\nFP-GROWTH INDEPENDENT VERIFICATION: PASS")

finally:
    spark.stop()
