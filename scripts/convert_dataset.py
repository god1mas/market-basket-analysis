import csv
import time
from pathlib import Path
from datetime import datetime
from openpyxl import load_workbook

source = Path("data/raw/online_retail.xlsx")
destination = Path("data/raw/online_retail.csv")
temporary = destination.with_suffix(".csv.tmp")

expected_headers = (
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country"
)

start = time.perf_counter()

print("=== XLSX TO CSV CONVERSION ===")
print("Source:", source)
print("Destination:", destination)

workbook = load_workbook(
    source,
    read_only=True,
    data_only=True
)

row_count = 0

def convert_value(value):
    if value is None:
        return ""

    if isinstance(value, datetime):
        return value.isoformat(sep=" ")

    return value

try:
    sheet = workbook["Online Retail"]
    rows = sheet.iter_rows(values_only=True)

    headers = next(rows)
    assert headers == expected_headers

    with temporary.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.writer(file)
        writer.writerow(headers)

        for row in rows:
            assert len(row) == 8

            writer.writerow([
                convert_value(value)
                for value in row
            ])

            row_count += 1

            if row_count % 100000 == 0:
                print(f"Converted: {row_count:,} rows")

    assert row_count == 541909

    temporary.replace(destination)

finally:
    workbook.close()

elapsed = time.perf_counter() - start

print("\n=== CONVERSION RESULT ===")
print("Total Rows:", row_count)
print("Total Columns:", len(headers))
print("XLSX Size:", round(source.stat().st_size / 1024**2, 2), "MB")
print("CSV Size:", round(destination.stat().st_size / 1024**2, 2), "MB")
print("Execution Time:", round(elapsed, 2), "seconds")
print("DATASET CONVERSION: PASS")
