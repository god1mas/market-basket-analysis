from pathlib import Path
from openpyxl import load_workbook

path = Path("data/raw/online_retail.xlsx")

assert path.is_file(), "Dataset not found"

workbook = load_workbook(
    path,
    read_only=True,
    data_only=True
)

try:
    sheet = workbook.active

    print("=== DATASET INFORMATION ===")
    print("File:", path.name)
    print("Worksheets:", workbook.sheetnames)
    print("Active Sheet:", sheet.title)
    print("Total Rows:", sheet.max_row - 1)
    print("Total Columns:", sheet.max_column)

    rows = sheet.iter_rows(values_only=True)
    headers = next(rows)
    sample = [next(rows) for _ in range(5)]

    print("\n=== COLUMN INFORMATION ===")

    for index, name in enumerate(headers):
        value = sample[0][index]

        print(
            f"{index + 1}. {name}: "
            f"{type(value).__name__}"
        )

    print("\n=== FIRST 5 ROWS ===")

    for index, row in enumerate(sample, start=1):
        print(f"\nRow {index}")

        for name, value in zip(headers, row):
            print(f"  {name}: {value}")

    expected_columns = (
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "CustomerID",
        "Country"
    )

    assert sheet.max_row - 1 == 541909
    assert sheet.max_column == 8
    assert headers == expected_columns

    print("\n=== VERIFICATION ===")
    print("DATASET INSPECTION: PASS")

finally:
    workbook.close()
