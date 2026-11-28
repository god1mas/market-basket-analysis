# Online Retail Dataset

## Source Information

- Dataset: Online Retail
- Creator: Daqing Chen
- Publisher: UCI Machine Learning Repository
- Publication Year: 2015
- DOI: 10.24432/C5BW33
- License: Creative Commons Attribution 4.0 (CC BY 4.0)
- Source: https://archive.ics.uci.edu/dataset/352/online+retail
- Download Date: 2026-11-28
- Transaction Period: 2010-12-01 to 2011-12-09

## Dataset Description

The dataset contains transaction records from a UK-based
online retail company.

Each row represents a product entry within a transaction,
not necessarily a unique transaction.

## Dataset Characteristics

- Total rows: 541909
- Total columns: 8
- Missing cells: 136534
- Multiline rows: 0
- Currency: GBP

The UCI metadata reports no missing values, but the local
inspection identified 136534 missing cells.

## Data Dictionary

| Column | Description | Planned Spark Type |
|---|---|---|
| InvoiceNo | Transaction identifier | String |
| StockCode | Product identifier | String |
| Description | Product description | String |
| Quantity | Product quantity | Integer |
| InvoiceDate | Transaction date and time | Timestamp |
| UnitPrice | Unit price in GBP | Decimal |
| CustomerID | Customer identifier | String |
| Country | Customer country | String |

## Dataset Files

- raw/online_retail.xlsx - Original dataset
- raw/online_retail.csv - Converted dataset

## Conversion

- Tool: Python and OpenPyXL
- XLSX size: 22.62 MiB
- CSV size: 45.55 MiB
- Conversion time: 23.8 seconds
- Rows removed: 0
- Columns removed: 0
- Encoding: UTF-8
- Datetime format: ISO format with space separator
- Missing values: Represented as empty CSV fields
- Status: PASS

## Integrity Verification

- Verified rows: 541909
- Matched rows: 541909
- Mismatched rows: 0
- Verification time: 27.61 seconds
- Status: PASS

### XLSX SHA-256

43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d

### CSV SHA-256

50e9f56b0ee4bd0662a397c68295f48945972135f57322cd5208f4f809eb67ac

## Research Application

The dataset will be used for Market Basket Analysis
using Hadoop HDFS, Apache Spark, and MLlib FP-Growth.

## Citation

Chen, D. (2015). Online Retail [Dataset].
UCI Machine Learning Repository.
https://doi.org/10.24432/C5BW33
