import csv
import json
from pathlib import Path
from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("Market Basket - Exploratory Data Analysis")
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

OUTPUT = Path("results/eda")
OUTPUT.mkdir(parents=True, exist_ok=True)

df = spark.read.parquet(SOURCE).cache()

results = {}

def run_analysis(key, title, query, display_rows=10):
    print(f"\n=== {title} ===")

    result = spark.sql(query)

    rows = [row.asDict() for row in result.collect()]

    result.show(display_rows, truncate=35)

    results[key] = rows

    with (OUTPUT / f"{key}.csv").open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=result.columns
        )
        writer.writeheader()
        writer.writerows(rows)

    return rows

try:
    total_rows = df.count()
    assert total_rows == 522540

    df.createOrReplaceTempView("retail")

    # Select the most frequent description for each product
    spark.sql("""
        CREATE OR REPLACE TEMP VIEW product_names AS
        SELECT StockCode, Description
        FROM (
            SELECT
                StockCode,
                Description,
                ROW_NUMBER() OVER (
                    PARTITION BY StockCode
                    ORDER BY COUNT(*) DESC, Description ASC
                ) AS rn
            FROM retail
            GROUP BY StockCode, Description
        )
        WHERE rn = 1
    """)

    # A1: Most frequently purchased products
    run_analysis(
        "top_products",
        "A1 - TOP 10 POPULAR PRODUCTS",
        """
        SELECT
            r.StockCode,
            p.Description,
            COUNT(DISTINCT r.InvoiceNo) AS transaction_count,
            SUM(r.Quantity) AS units_sold
        FROM retail r
        JOIN product_names p
            ON r.StockCode = p.StockCode
        GROUP BY r.StockCode, p.Description
        ORDER BY transaction_count DESC, r.StockCode
        LIMIT 10
        """
    )

    # A2: Monthly transaction trends
    monthly = run_analysis(
        "monthly_transactions",
        "A2 - MONTHLY TRANSACTION TRENDS",
        """
        SELECT
            DATE_FORMAT(InvoiceDate, 'yyyy-MM') AS month,
            COUNT(DISTINCT InvoiceNo) AS transactions,
            COUNT(*) AS transaction_rows,
            SUM(Quantity) AS units_sold,
            SUM(Quantity * UnitPrice) AS revenue
        FROM retail
        GROUP BY DATE_FORMAT(InvoiceDate, 'yyyy-MM')
        ORDER BY month
        """,
        20
    )

    # A3: Transactions by country
    countries = run_analysis(
        "country_transactions",
        "A3 - TRANSACTIONS BY COUNTRY",
        """
        SELECT
            Country,
            COUNT(DISTINCT InvoiceNo) AS transactions,
            COUNT(*) AS transaction_rows,
            SUM(Quantity) AS units_sold,
            SUM(Quantity * UnitPrice) AS revenue
        FROM retail
        GROUP BY Country
        ORDER BY transactions DESC, Country
        """
    )

    # A4: Basket size distribution
    baskets = run_analysis(
        "basket_distribution",
        "A4 - BASKET SIZE DISTRIBUTION",
        """
        WITH basket_sizes AS (
            SELECT
                InvoiceNo,
                COUNT(DISTINCT StockCode) AS basket_size
            FROM retail
            GROUP BY InvoiceNo
        ),
        grouped AS (
            SELECT
                CASE
                    WHEN basket_size = 1 THEN 1
                    WHEN basket_size <= 5 THEN 2
                    WHEN basket_size <= 10 THEN 3
                    WHEN basket_size <= 20 THEN 4
                    WHEN basket_size <= 50 THEN 5
                    ELSE 6
                END AS group_id
            FROM basket_sizes
        )
        SELECT
            group_id,
            CASE group_id
                WHEN 1 THEN '1'
                WHEN 2 THEN '2-5'
                WHEN 3 THEN '6-10'
                WHEN 4 THEN '11-20'
                WHEN 5 THEN '21-50'
                ELSE '51+'
            END AS basket_size,
            COUNT(*) AS transactions
        FROM grouped
        GROUP BY group_id
        ORDER BY group_id
        """
    )

    # A5: Products with highest sales revenue
    run_analysis(
        "top_revenue_products",
        "A5 - TOP 10 REVENUE PRODUCTS",
        """
        SELECT
            r.StockCode,
            p.Description,
            SUM(r.Quantity) AS units_sold,
            SUM(r.Quantity * r.UnitPrice) AS revenue
        FROM retail r
        JOIN product_names p
            ON r.StockCode = p.StockCode
        GROUP BY r.StockCode, p.Description
        ORDER BY revenue DESC, r.StockCode
        LIMIT 10
        """
    )

    # Overall statistics
    overview = spark.sql("""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT InvoiceNo) AS total_transactions,
            COUNT(DISTINCT StockCode) AS total_products,
            COUNT(DISTINCT CustomerID) AS known_customers,
            COUNT(DISTINCT Country) AS total_countries,
            SUM(Quantity) AS total_units_sold,
            SUM(Quantity * UnitPrice) AS total_revenue
        FROM retail
    """).first().asDict()

    print("\n=== EDA OVERVIEW ===")

    for key, value in overview.items():
        print(f"{key}: {value}")

    # Verify consistency between analyses
    assert len(results) == 5
    assert len(results["top_products"]) == 10
    assert len(results["top_revenue_products"]) == 10
    assert len(monthly) == 13
    assert len(countries) == 38

    assert sum(
        r["transactions"] for r in baskets
    ) == overview["total_transactions"] == 19773

    assert sum(
        r["transaction_rows"] for r in monthly
    ) == total_rows

    assert sum(
        r["transaction_rows"] for r in countries
    ) == total_rows

    assert sum(
        r["revenue"] for r in monthly
    ) == overview["total_revenue"]

    assert sum(
        r["revenue"] for r in countries
    ) == overview["total_revenue"]

    report = {
        "overview": overview,
        "analyses": results,
        "source": SOURCE,
        "currency": "GBP",
        "status": "PASS"
    }

    (OUTPUT / "eda_results.json").write_text(
        json.dumps(report, indent=4, default=str),
        encoding="utf-8"
    )

    print("\n=== EDA VERIFICATION ===")
    print("Completed Analyses: 5/5")
    print("Transaction Consistency: PASS")
    print("Row Count Consistency: PASS")
    print("Revenue Consistency: PASS")
    print("CSV Export: PASS")
    print("JSON Export: PASS")
    print("EXPLORATORY DATA ANALYSIS: PASS")

finally:
    df.unpersist()
    spark.stop()
