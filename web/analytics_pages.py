from decimal import Decimal

from flask import render_template
from pymongo.errors import PyMongoError


def display(value, kind="number"):
    if kind == "currency":
        return f"£{Decimal(str(value)):,.2f}"

    if kind == "percent":
        return f"{float(value):.2%}"

    if kind == "decimal":
        return f"{float(value):,.2f}"

    if isinstance(value, int):
        return f"{value:,}"

    return value


def render_analytics(database, title, description):
    try:
        def summary(key):
            return database.summaries.find_one(
                {"_id": key}
            )["data"]

        def analysis(key):
            return database.eda_results.find_one(
                {"_id": key}
            )["rows"]

        overview = summary("eda_overview")
        model = summary("fpgrowth_summary")
        cleaning = summary("cleaning_summary")

        monthly = analysis("monthly_transactions")
        products = analysis("top_products")

        if title == "Research Overview":
            strongest = database.association_rules.find_one(
                {},
                sort=[
                    ("lift", -1),
                    ("confidence", -1),
                    ("_id", 1)
                ]
            )

            metrics = [
                ("Total Transactions", overview["total_transactions"]),
                ("Unique Products", overview["total_products"]),
                ("Frequent Itemsets", model["frequent_itemsets"]),
                ("Association Rules", model["association_rules"])
            ]

            return render_template(
                "overview.html",
                title=title,
                description=description,
                metrics=metrics,
                overview=overview,
                model=model,
                cleaning=cleaning,
                monthly=monthly,
                products=products[:5],
                strongest=strongest,
                display=display
            )

        countries = analysis("country_transactions")
        baskets = analysis("basket_distribution")
        revenue = analysis("top_revenue_products")

        sections = [
            {
                "id": "top-products",
                "title": "Top Products",
                "description": "Produk berdasarkan jumlah invoice yang mengandung produk tersebut.",
                "rows": products,
                "columns": [
                    ("StockCode", "Stock Code", "text"),
                    ("Description", "Product", "text"),
                    ("transaction_count", "Transactions", "number"),
                    ("units_sold", "Units Sold", "number")
                ],
                "insight": (
                    products[0]["Description"] +
                    " menempati posisi pertama dengan " +
                    display(products[0]["transaction_count"]) +
                    " transaksi."
                ),
                "type": "horizontal",
                "label": "Description",
                "value": "transaction_count"
            },
            {
                "id": "monthly-transactions",
                "title": "Monthly Transactions",
                "description": "Perubahan jumlah transaksi selama periode dataset.",
                "rows": monthly,
                "columns": [
                    ("month", "Month", "text"),
                    ("transactions", "Transactions", "number"),
                    ("units_sold", "Units Sold", "number"),
                    ("revenue", "Sales Value", "currency")
                ],
                "insight": (
                    "Puncak transaksi terjadi pada " +
                    max(monthly, key=lambda r: r["transactions"])["month"] +
                    ". Desember 2011 hanya mencakup data hingga tanggal 9."
                ),
                "type": "line",
                "label": "month",
                "value": "transactions"
            },
            {
                "id": "country-transactions",
                "title": "Transactions by Country",
                "description": "Distribusi transaksi berdasarkan negara.",
                "rows": countries,
                "columns": [
                    ("Country", "Country", "text"),
                    ("transactions", "Transactions", "number"),
                    ("units_sold", "Units Sold", "number"),
                    ("revenue", "Sales Value", "currency")
                ],
                "insight": (
                    countries[0]["Country"] +
                    " memiliki jumlah transaksi tertinggi. "
                    "Grafik menampilkan 10 negara teratas, "
                    "sedangkan tabel mencakup seluruh negara."
                ),
                "type": "horizontal",
                "label": "Country",
                "value": "transactions",
                "limit": 10
            },
            {
                "id": "basket-distribution",
                "title": "Basket Size Distribution",
                "description": "Distribusi jumlah produk unik dalam setiap transaksi.",
                "rows": baskets,
                "columns": [
                    ("basket_size", "Basket Size", "text"),
                    ("transactions", "Transactions", "number")
                ],
                "insight": (
                    "Kelompok ukuran keranjang " +
                    max(baskets, key=lambda r: r["transactions"])["basket_size"] +
                    " produk unik memiliki jumlah transaksi tertinggi."
                ),
                "type": "bar",
                "label": "basket_size",
                "value": "transactions"
            },
            {
                "id": "top-revenue-products",
                "title": "Top Products by Sales Value",
                "description": "Produk berdasarkan nilai Quantity dikalikan UnitPrice.",
                "rows": revenue,
                "columns": [
                    ("StockCode", "Stock Code", "text"),
                    ("Description", "Product", "text"),
                    ("units_sold", "Units Sold", "number"),
                    ("revenue", "Sales Value", "currency")
                ],
                "insight": (
                    revenue[0]["Description"] +
                    " memiliki nilai penjualan tertinggi sebesar " +
                    display(revenue[0]["revenue"], "currency") +
                    ". Nilai tersebut bukan laba bersih."
                ),
                "type": "horizontal",
                "label": "Description",
                "value": "revenue",
                "currency": True
            }
        ]

        return render_template(
            "exploratory_analysis.html",
            title=title,
            description=description,
            sections=sections,
            display=display
        )

    except (PyMongoError, KeyError, TypeError):
        return render_template(
            "placeholder.html",
            title=title,
            description="Data penelitian belum dapat dimuat. Periksa koneksi database."
        ), 503
