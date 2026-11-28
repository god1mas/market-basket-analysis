import sys
import pyspark
from pyspark.sql import SparkSession
from pyspark.mllib import __name__ as mllib_name
from pyspark.ml.fpm import FPGrowth

print("\n=== ENVIRONMENT INFORMATION ===")
print("Python:", sys.version.split()[0])
print("PySpark:", pyspark.__version__)

spark = (
    SparkSession.builder
    .appName("Market Basket Analysis - Environment Test")
    .master("local[4]")
    .config("spark.driver.memory", "2g")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    print("\n=== TEST 1: SPARK SESSION ===")
    print("Spark Version:", spark.version)
    print("Spark Master:", spark.sparkContext.master)
    assert spark.version == "3.5.6"
    print("SPARK SESSION: PASS")

    print("\n=== TEST 2: SPARK DATAFRAME ===")

    transactions = [
        (1, ["Bread", "Milk"]),
        (2, ["Bread", "Butter"]),
        (3, ["Bread", "Milk", "Butter"]),
        (4, ["Milk", "Butter"]),
        (5, ["Bread", "Milk"])
    ]

    df = spark.createDataFrame(
        transactions,
        ["transaction_id", "items"]
    )

    df.printSchema()
    df.show(truncate=False)

    assert df.count() == 5
    print("SPARK DATAFRAME: PASS")

    print("\n=== TEST 3: SPARK SQL ===")

    df.createOrReplaceTempView("transactions")

    result = spark.sql("""
        SELECT COUNT(*) AS total_transactions
        FROM transactions
    """)

    result.show()

    assert result.first()["total_transactions"] == 5
    print("SPARK SQL: PASS")

    print("\n=== TEST 4: FP-GROWTH ===")

    fp_growth = FPGrowth(
        itemsCol="items",
        minSupport=0.4,
        minConfidence=0.5
    )

    model = fp_growth.fit(df)

    print("\nFrequent Itemsets:")
    model.freqItemsets.show(truncate=False)

    print("\nAssociation Rules:")
    model.associationRules.show(truncate=False)

    itemset_count = model.freqItemsets.count()
    rule_count = model.associationRules.count()

    assert itemset_count == 6
    assert rule_count == 6

    print("Frequent Itemsets:", itemset_count)
    print("Association Rules:", rule_count)
    print("FP-GROWTH: PASS")

    print("\n================================")
    print("ALL SPARK ENVIRONMENT TESTS: PASS")
    print("================================")

finally:
    spark.stop()
