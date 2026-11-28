<div align="center">

<img src="web/static/images/logo.svg" width="88" alt="BasketInsight Logo">

# BasketInsight

**Market Basket Analytics**

Projek Akhir Big Data - Kelompok 4 Teknik Informatika UNESA

![Python](https://img.shields.io/badge/Python-3.11-3776AB)
![Hadoop](https://img.shields.io/badge/Hadoop-HDFS-FFCC00)
![Spark](https://img.shields.io/badge/Apache_Spark-3.5.6-E25A1C)
![MongoDB](https://img.shields.io/badge/MongoDB-9.0-47A248)
![Flask](https://img.shields.io/badge/Flask-Backend-000000)

</div>

## Overview

BasketInsight merupakan platform analisis pola pembelian konsumen
menggunakan algoritma FP-Growth berbasis Apache Spark dan Hadoop HDFS
pada dataset Online Retail.

Project ini mencakup penyimpanan data, preprocessing, exploratory data
analysis, association rule mining, evaluasi parameter, eksperimen skala
dataset, serta penyajian hasil melalui dashboard interaktif.

## Research Results

| Metric | Result |
|---|---:|
| Raw Data Rows | 541,909 |
| Cleaned Data Rows | 522,540 |
| Data Retention | 96.43% |
| Total Transactions | 19,773 |
| Unique Products | 3,799 |
| Countries | 38 |
| Frequent Itemsets | 143 |
| Association Rules | 14 |
| Minimum Support | 3% |
| Minimum Confidence | 50% |
| Experiment Configurations | 10 |
| Measured Experiment Runs | 30 |

## System Architecture

```mermaid
flowchart TD
    A[Online Retail Dataset] --> B[Hadoop HDFS]
    B --> C[Apache Spark]
    C --> D[Preprocessing]
    D --> E[Exploratory Data Analysis]
    D --> F[Market Basket Transformation]
    F --> G[FP-Growth - Spark MLlib]
    G --> H[Association Rules]
    G --> I[Evaluation and Experiments]
    E --> J[CSV and JSON Results]
    H --> J
    I --> J
    J --> K[MongoDB]
    K --> L[Flask Web Application]
    L --> M[BasketInsight Dashboard]
```

## Features

- Research Overview
- Exploratory Data Analysis
- Frequent Itemsets Explorer
- Association Rules Explorer
- Product Recommendation
- Parameter and Dataset Scale Experiments
- Research Documentation

## Technology Stack

| Component | Technology |
|---|---|
| Distributed Storage | Apache Hadoop HDFS |
| Data Processing | Apache Spark |
| Machine Learning | Spark MLlib FP-Growth |
| Serving Database | MongoDB |
| Backend | Flask and PyMongo |
| Frontend | HTML, CSS, JavaScript, Jinja2 |
| Interactive Charts | Chart.js |
| Research Visualization | Matplotlib |
| Testing | Python unittest |

## Research Visualizations

### Monthly Transactions

![Monthly Transactions](results/figures/03-monthly-transactions.png)

### Minimum Support Experiments

![Support Experiments](results/figures/07-support-experiments.png)

### Dataset Scalability

![Scalability Experiments](results/figures/09-scalability-experiments.png)

## Association Rule Example

**Pink Regency Teacup and Saucer**
→ **Green Regency Teacup and Saucer**

| Metric | Value |
|---|---:|
| Frequency | 632 |
| Support | 3.20% |
| Confidence | 82.61% |
| Lift | 16.13 |

Association rules menunjukkan hubungan statistik antarproduk,
bukan hubungan sebab-akibat.

## Project Structure

```text
market-basket-analysis/
├── config/       # Hadoop configuration
├── data/         # Dataset documentation
├── docs/         # Research documentation (local)
├── results/      # Analysis results and figures
├── scripts/      # Dataset and MongoDB utilities
├── src/          # Spark processing and FP-Growth
├── tests/        # Integration verification
└── web/          # BasketInsight web application
```

## Getting Started

### Run the Dashboard on Windows

Prerequisites:

- Python 3.11
- MongoDB Server
- MongoDB Shell (mongosh)
- Git

Clone the repository:

```bash
git clone https://github.com/god1mas/market-basket-analysis.git
cd market-basket-analysis
```

Pastikan MongoDB berjalan pada localhost port 27017.

Import the research results:

```powershell
mongosh "mongodb://127.0.0.1:27017/market_basket_analysis" --file scripts/import_mongodb.js
```

Verify MongoDB data:

```powershell
mongosh "mongodb://127.0.0.1:27017/market_basket_analysis" --file scripts/verify_mongodb.js
```

Install the web application:

```powershell
cd web
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 in your browser.

Dashboard dapat dijalankan menggunakan hasil penelitian yang telah
diekspor tanpa menjalankan ulang Spark dan Hadoop.

### Run Tests

From the web directory:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Dataset

- Dataset: Online Retail
- Repository: UCI Machine Learning Repository
- Creator: Daqing Chen
- Period: December 2010 - December 2011
- License: Creative Commons Attribution 4.0 International
- DOI: https://doi.org/10.24432/C5BW33
- Source: https://archive.ics.uci.edu/dataset/352/online+retail

Dataset mentah tidak disertakan dalam repository.
Lihat [dataset documentation](data/README.md) untuk informasi lebih lanjut.

## Research Limitations

- Analisis menggunakan data historis dari satu retailer.
- Association rules tidak menunjukkan hubungan kausal.
- Eksperimen skala dataset dilakukan pada lingkungan lokal single-node.
- Rekomendasi terbatas pada aturan asosiasi yang dihasilkan model baseline.
- Waktu komputasi dapat berbeda sesuai perangkat dan konfigurasi.

## Research Team

**Kelompok 4 - S1 Teknik Informatika**

Universitas Negeri Surabaya

| No | Name |
|---|---|
| 1 | Dimas Abdus Syukur |
| 2 | Ziyad Zakirah Zain |
| 3 | M Takhlis Griska Rafi |
| 4 | Pniel Alfrado Salakay |

---

Developed for the Big Data Final Project.
