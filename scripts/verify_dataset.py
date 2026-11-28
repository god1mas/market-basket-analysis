import csv
import hashlib
import time
from pathlib import Path
from datetime import datetime
from itertools import zip_longest
from openpyxl import load_workbook

xlsx_path = Path("data/raw/online_retail.xlsx")
csv_path = Path("data/raw/online_retail.csv")

expected_hash = (
    "43465a06f2ccf7c8b5bd2892bc7def"
    "b52f97487934fe93b16ae4c3936424676d"
)

def sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1048576), b""):
            digest.update(chunk)

    return digest.hexdigest()

def normalize(value):
    if value is None:
        return ""

    if isinstance(value, datetime):
        return value.isoformat(sep=" ")

    return str(value)

start = time.perf_counter()

xlsx_hash = sha256(xlsx_path)
csv_hash = sha256(csv_path)

print("=== SOURCE FILE INTEGRITY ===")
print("XLSX SHA256:", xlsx_hash)
print("CSV SHA256 :", csv_hash)

assert xlsx_hash == expected_hash
print("ORIGINAL XLSX: PASS")

workbook = load_workbook(
    xlsx_path,
    read_only=True,
    data_only=True
)

total_rows = 0
matched_rows = 0
mismatched_rows = 0
missing_values = 0
multiline_rows = 0

try:
    xlsx_rows = workbook["Online Retail"].iter_rows(
        values_only=True
    )

    with csv_path.open(
        "r", encoding="utf-8", newline=""
    ) as file:

        csv_rows = csv.reader(file)

        xlsx_headers = next(xlsx_rows)
        csv_headers = next(csv_rows)

        assert list(xlsx_headers) == csv_headers
        assert len(csv_headers) == 8

        print("\n=== ROW-BY-ROW VERIFICATION ===")

        for original, converted in zip_longest(
            xlsx_rows, csv_rows
        ):
            total_rows += 1

            if original is None or converted is None:
                mismatched_rows += 1
                continue

            normalized = [normalize(v) for v in original]

            missing_values += sum(v is None for v in original)

            if any("\n" in v or "\r" in v for v in normalized):
                multiline_rows += 1

            if normalized == converted:
                matched_rows += 1
            else:
                mismatched_rows += 1

                if mismatched_rows <= 5:
                    print("Mismatch at row:", total_rows)

            if total_rows % 100000 == 0:
                print(f"Verified: {total_rows:,} rows")

finally:
    workbook.close()

elapsed = time.perf_counter() - start

print("\n=== VERIFICATION RESULT ===")
print("Total Rows:", total_rows)
print("Matched Rows:", matched_rows)
print("Mismatched Rows:", mismatched_rows)
print("Missing Values:", missing_values)
print("Multiline Rows:", multiline_rows)
print("Total Columns:", len(csv_headers))
print("Execution Time:", round(elapsed, 2), "seconds")

assert total_rows == 541909
assert matched_rows == 541909
assert mismatched_rows == 0

print("DATASET INTEGRITY: PASS")
