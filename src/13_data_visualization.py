import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from PIL import Image

OUTPUT = Path("results/figures")
OUTPUT.mkdir(parents=True, exist_ok=True)

BLUE = "#2563EB"
GREEN = "#059669"
ORANGE = "#D97706"
DARK = "#1E293B"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "text.color": DARK,
    "axes.labelcolor": DARK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300
})

generated = []

def load(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )

def number(value):
    return f"{value:,.0f}".replace(",", ".")

def wrap(value, width=35):
    return textwrap.fill(value, width)

def save(fig, filename):
    path = OUTPUT / filename

    fig.tight_layout()
    fig.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)
    generated.append(path)

    print(f"Generated: {filename}")

def horizontal_bar(
    labels, values, title, xlabel,
    filename, color=BLUE, currency=False,
    decimals=0
):
    fig, ax = plt.subplots(
        figsize=(10, max(4.5, len(labels) * 0.65))
    )

    bars = ax.barh(
        labels, values,
        color=color,
        height=0.65
    )

    ax.invert_yaxis()
    ax.set_title(title, pad=18)
    ax.set_xlabel(xlabel)
    ax.set_xlim(0, max(values) * 1.30)

    ax.grid(axis="x", alpha=0.15)
    ax.set_axisbelow(True)

    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda x, _: number(x))
    )

    for bar, value in zip(bars, values):

        if currency:
            label = f"£{value:,.0f}"
        elif decimals:
            label = f"{value:.{decimals}f}"
        else:
            label = number(value)

        ax.annotate(
            label,
            (
                bar.get_width(),
                bar.get_y() + bar.get_height() / 2
            ),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=9
        )

    save(fig, filename)

eda = load("results/eda/eda_results.json")
cleaning = load("results/eda/cleaning_summary.json")

parameter = load(
    "results/experiments/parameter_experiments.json"
)["summary"]

scalability = load(
    "results/experiments/scalability_experiments.json"
)["summary"]

rules = load(
    "results/fpgrowth/association_rules_enriched.json"
)

analyses = eda["analyses"]

print("=== RESEARCH FIGURE GENERATION ===")

# 01. Data cleaning
stage_names = {
    "Remove Exact Duplicates": "Duplikasi identik",
    "Validate Required Fields": "Kolom wajib tidak valid",
    "Remove Cancellations": "Pembatalan transaksi",
    "Filter Invalid Quantity": "Kuantitas tidak valid",
    "Filter Invalid Price": "Harga tidak valid",
    "Remove Non-Product Entries": "Entri nonproduk"
}

stages = cleaning["cleaning_stages"]

horizontal_bar(
    [stage_names[r["stage"]] for r in stages],
    [r["removed"] for r in stages],
    "Jumlah Baris yang Dihapus pada Preprocessing",
    "Jumlah baris",
    "01-data-cleaning.png",
    ORANGE
)

# 02. Popular products
products = analyses["top_products"]

horizontal_bar(
    [wrap(r["Description"]) for r in products],
    [r["transaction_count"] for r in products],
    "10 Produk dengan Frekuensi Transaksi Tertinggi",
    "Jumlah transaksi",
    "02-top-products.png"
)

# 03. Monthly transaction trends
monthly = analyses["monthly_transactions"]

fig, ax = plt.subplots(figsize=(11, 5))

months = [r["month"] for r in monthly]
transactions = [r["transactions"] for r in monthly]

ax.plot(
    months[:-1], transactions[:-1],
    marker="o", linewidth=2.2, color=BLUE
)

ax.plot(
    months[-2:], transactions[-2:],
    marker="o", linestyle="--", color=ORANGE
)

ax.set_title("Tren Transaksi Bulanan")
ax.set_xlabel("Bulan")
ax.set_ylabel("Jumlah transaksi")
ax.tick_params(axis="x", rotation=45)
ax.grid(axis="y", alpha=0.2)
ax.set_ylim(bottom=0)

ax.annotate(
    "2.751",
    (months[-2], transactions[-2]),
    xytext=(0, 9),
    textcoords="offset points",
    ha="center"
)

fig.text(
    0.5, 0.01,
    "Desember 2011 hanya mencakup data hingga tanggal 9.",
    ha="center",
    fontsize=9
)

fig.subplots_adjust(bottom=0.22)

save(fig, "03-monthly-transactions.png")

# 04. Country distribution
countries = analyses["country_transactions"][:10]

horizontal_bar(
    [r["Country"] for r in countries],
    [r["transactions"] for r in countries],
    "10 Negara dengan Transaksi Tertinggi",
    "Jumlah transaksi",
    "04-country-transactions.png"
)

# 05. Basket size distribution
baskets = analyses["basket_distribution"]

fig, ax = plt.subplots(figsize=(9, 5))

values = [r["transactions"] for r in baskets]

bars = ax.bar(
    [r["basket_size"] for r in baskets],
    values,
    color=BLUE,
    width=0.65
)

ax.set_title("Distribusi Ukuran Keranjang Transaksi")
ax.set_xlabel("Jumlah produk unik per keranjang")
ax.set_ylabel("Jumlah transaksi")
ax.set_ylim(0, max(values) * 1.18)
ax.grid(axis="y", alpha=0.2)
ax.set_axisbelow(True)

for bar, value in zip(bars, values):
    ax.annotate(
        number(value),
        (bar.get_x() + bar.get_width()/2, value),
        xytext=(0, 5),
        textcoords="offset points",
        ha="center"
    )

save(fig, "05-basket-distribution.png")

# 06. Products by revenue
revenue = analyses["top_revenue_products"]

horizontal_bar(
    [wrap(r["Description"]) for r in revenue],
    [float(r["revenue"]) for r in revenue],
    "10 Produk dengan Nilai Penjualan Tertinggi",
    "Nilai penjualan (GBP)",
    "06-top-revenue-products.png",
    GREEN,
    currency=True
)

# 07. Minimum support experiments
support = sorted(
    [
        r for r in parameter
        if r["min_confidence"] == 0.5
    ],
    key=lambda r: r["min_support"]
)

x = [r["min_support"] * 100 for r in support]

fig, axes = plt.subplots(
    1, 3, figsize=(13, 4.5)
)

metrics = [
    ("frequent_itemsets", "Frequent itemsets", BLUE),
    ("association_rules", "Association rules", GREEN),
    ("median_total_seconds", "Median waktu (detik)", ORANGE)
]

for ax, (key, label, color) in zip(axes, metrics):

    values = [r[key] for r in support]

    ax.plot(
        x, values,
        marker="o",
        linewidth=2,
        color=color
    )

    ax.set_xlabel("Minimum support (%)")
    ax.set_ylabel(label)
    ax.set_xticks(x)
    ax.set_ylim(0, max(values) * 1.22)
    ax.grid(alpha=0.2)

    for a, b in zip(x, values):
        ax.annotate(
            f"{b:.2f}" if key.endswith("seconds")
            else number(b),
            (a, b),
            xytext=(0, 7),
            textcoords="offset points",
            ha="center",
            fontsize=9
        )

fig.suptitle(
    "Pengaruh Minimum Support (Confidence 50%)",
    fontsize=15,
    fontweight="bold"
)

save(fig, "07-support-experiments.png")

# 08. Minimum confidence experiments
confidence = sorted(
    [
        r for r in parameter
        if r["min_support"] == 0.03
    ],
    key=lambda r: r["min_confidence"]
)

fig, ax = plt.subplots(figsize=(8, 5))

values = [r["association_rules"] for r in confidence]

bars = ax.bar(
    [f"{r['min_confidence']:.0%}" for r in confidence],
    values,
    color=GREEN,
    width=0.55
)

ax.set_title("Pengaruh Minimum Confidence")
ax.set_xlabel("Minimum confidence")
ax.set_ylabel("Jumlah association rules")
ax.set_ylim(0, max(values) * 1.25)
ax.grid(axis="y", alpha=0.2)
ax.set_axisbelow(True)

for bar, value in zip(bars, values):
    ax.annotate(
        str(value),
        (bar.get_x() + bar.get_width()/2, value),
        xytext=(0, 5),
        textcoords="offset points",
        ha="center"
    )

ax.text(
    0.98, 0.95,
    "Support: 3%\nFrequent itemsets: 143 (tetap)",
    transform=ax.transAxes,
    ha="right",
    va="top",
    fontsize=9
)

save(fig, "08-confidence-experiments.png")

# 09. Dataset scalability
fig, ax = plt.subplots(figsize=(9, 5))

x = [r["total_baskets"] for r in scalability]
y = [r["median_total_seconds"] for r in scalability]

lower = [
    max(0, r["median_total_seconds"] - r["min_total_seconds"])
    for r in scalability
]

upper = [
    max(0, r["max_total_seconds"] - r["median_total_seconds"])
    for r in scalability
]

ax.errorbar(
    x, y,
    yerr=[lower, upper],
    marker="o",
    linewidth=2,
    capsize=5,
    color=BLUE
)

ax.set_title("Pengaruh Skala Dataset terhadap Waktu Komputasi")
ax.set_xlabel("Jumlah keranjang transaksi")
ax.set_ylabel("Median waktu (detik)")
ax.set_xticks(x)
ax.xaxis.set_major_formatter(
    FuncFormatter(lambda x, _: number(x))
)

ax.set_ylim(0, max(y) * 1.3)
ax.grid(alpha=0.2)

for a, b in zip(x, y):
    ax.annotate(
        f"{b:.4f}",
        (a, b),
        xytext=(0, 14),
        textcoords="offset points",
        ha="center"
    )

ax.text(
    0.02, 0.95,
    "3 repetisi; error bar: minimum–maksimum",
    transform=ax.transAxes,
    fontsize=9,
    va="top"
)

save(fig, "09-scalability-experiments.png")

# 10. Association rules
top_rules = sorted(
    rules,
    key=lambda r: r["lift"],
    reverse=True
)[:10]

horizontal_bar(
    [
        " + ".join(r["antecedent"]) +
        " → " +
        " + ".join(r["consequent"])
        for r in top_rules
    ],
    [r["lift"] for r in top_rules],
    "10 Association Rules dengan Lift Tertinggi",
    "Lift",
    "10-top-association-rules.png",
    GREEN,
    decimals=2
)

# Verify generated PNG files
print("\n=== FIGURE VERIFICATION ===")

manifest = []

assert len(generated) == 10

for path in generated:

    assert path.is_file()
    assert path.stat().st_size > 0

    with Image.open(path) as image:
        image.verify()

    with Image.open(path) as image:

        width, height = image.size
        dpi = image.info.get("dpi", (0, 0))

        assert image.format == "PNG"
        assert width >= 1000
        assert height >= 700
        assert abs(dpi[0] - 300) < 1
        assert abs(dpi[1] - 300) < 1

        manifest.append({
            "filename": path.name,
            "width": width,
            "height": height,
            "dpi": round(dpi[0]),
            "size_bytes": path.stat().st_size
        })

        print(
            f"{path.name}: "
            f"{width}x{height} | 300 DPI | PASS"
        )

(OUTPUT / "figure_manifest.json").write_text(
    json.dumps({
        "total_figures": len(manifest),
        "figures": manifest,
        "status": "PASS"
    }, indent=4),
    encoding="utf-8"
)

print("\n=== VISUALIZATION SUMMARY ===")
print("Generated Figures: 10/10")
print("PNG Integrity: PASS")
print("Resolution Verification: PASS")
print("Output Directory:", OUTPUT)
print("DATA VISUALIZATION: PASS")
