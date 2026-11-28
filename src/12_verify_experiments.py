import csv
import json
import math

from pathlib import Path
from statistics import median

OUTPUT = Path("results/experiments")

reports = {}

for name, expected_runs, expected_configs in [
    ("parameter", 18, 6),
    ("scalability", 12, 4)
]:
    data = json.loads(
        (OUTPUT / f"{name}_experiments.json")
        .read_text(encoding="utf-8")
    )

    raw = data["raw_results"]
    summary = data["summary"]

    assert data["status"] == "PASS"
    assert len(raw) == expected_runs
    assert len(summary) == expected_configs

    for config in summary:

        group = [
            row for row in raw
            if row["experiment_id"] ==
            config["experiment_id"]
        ]

        assert len(group) == 3

        assert {
            row["repetition"] for row in group
        } == {1, 2, 3}

        for key in [
            "frequent_itemsets",
            "association_rules",
            "total_baskets"
        ]:
            assert all(
                row[key] == config[key]
                for row in group
            )

        actual_median = median(
            row["total_seconds"]
            for row in group
        )

        assert math.isclose(
            actual_median,
            config["median_total_seconds"],
            abs_tol=0.0001
        )

    # Verify CSV exports
    for kind, expected in [
        ("raw", expected_runs),
        ("summary", expected_configs)
    ]:
        with (
            OUTPUT / f"{name}_experiments_{kind}.csv"
        ).open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
            assert len(rows) == expected

    reports[name] = data

    print(f"\n=== {name.upper()} VERIFICATION ===")
    print("Configurations:", expected_configs)
    print("Completed Runs:", expected_runs)
    print("Median Calculation: PASS")
    print("Repeated Run Consistency: PASS")
    print("CSV and JSON Row Counts: PASS")

parameter_baseline = next(
    r for r in reports["parameter"]["summary"]
    if r["experiment_id"] == "E3"
)

scale_baseline = next(
    r for r in reports["scalability"]["summary"]
    if r["experiment_id"] == "S4"
)

for baseline in [parameter_baseline, scale_baseline]:
    assert baseline["total_baskets"] == 19773
    assert baseline["frequent_itemsets"] == 143
    assert baseline["association_rules"] == 14
    assert baseline["min_support"] == 0.03
    assert baseline["min_confidence"] == 0.50

report = {
    "total_configurations": 10,
    "total_measured_runs": 30,
    "total_warmup_runs": 2,
    "parameter_summary": reports["parameter"]["summary"],
    "scalability_summary": reports["scalability"]["summary"],
    "baseline_consistency": "PASS",
    "status": "PASS"
}

(OUTPUT / "experiment_verification.json").write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("\n=== FINAL EXPERIMENT VERIFICATION ===")
print("Total Configurations: 10")
print("Total Measured Runs: 30/30")
print("Cross-Experiment Baseline: PASS")
print("Median Calculation: PASS")
print("Export Verification: PASS")
print("EVALUATION AND EXPERIMENTS: PASS")
