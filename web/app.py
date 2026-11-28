import os
from final_pages import render_final_pages
from pattern_pages import render_patterns
from analytics_pages import render_analytics

from flask import Flask, jsonify, render_template
from pymongo import MongoClient
from pymongo.errors import PyMongoError


def create_app():
    app = Flask(__name__)

    app.config.update(
        MONGO_URI=os.getenv(
            "MONGO_URI",
            "mongodb://127.0.0.1:27017"
        ),
        MONGO_DATABASE="market_basket_analysis"
    )

    client = MongoClient(
        app.config["MONGO_URI"],
        serverSelectionTimeoutMS=3000
    )

    database = client[app.config["MONGO_DATABASE"]]

    app.extensions["mongo_client"] = client
    app.extensions["mongo_database"] = database


    pages = [
        ("/", "Overview", "Research Overview",
         "Ringkasan hasil penelitian Market Basket Analysis pada dataset Online Retail.",
         "M3 3H10V10H3Z M14 3H21V10H14Z M3 14H10V21H3Z M14 14H21V21H14Z"),

        ("/exploratory-analysis", "Exploratory Analysis", "Exploratory Analysis",
         "Eksplorasi karakteristik transaksi menggunakan Apache Spark SQL.",
         "M3 3V21H21 M7 16V11 M12 16V7 M17 16V4"),

        ("/frequent-itemsets", "Frequent Itemsets", "Frequent Itemsets",
         "Kumpulan produk yang memenuhi batas minimum support.",
         "M12 3L22 8L12 13L2 8Z M2 12L12 17L22 12 M2 16L12 21L22 16"),

        ("/association-rules", "Association Rules", "Association Rules",
         "Analisis hubungan antarproduk berdasarkan support, confidence, dan lift.",
         "M6 6H18 M14 2L18 6L14 10 M18 18H6 M10 14L6 18L10 22"),

        ("/recommendation", "Recommendation", "Product Recommendation",
         "Rekomendasi produk berdasarkan pola pembelian bersama.",
         "M3 9H21L18 21H6Z M7 9L12 3L17 9"),

        ("/experiments", "Experiments", "Evaluation & Experiments",
         "Evaluasi pengaruh parameter dan skala data terhadap hasil FP-Growth.",
         "M9 3H15 M10 3V10L4 19Q3 21 6 21H18Q21 21 20 19L14 10V3 M7 16H17"),

        ("/about", "About Research", "About Research",
         "Informasi penelitian, metodologi, sumber dataset, dan anggota kelompok.",
         "M12 22A10 10 0 1 0 12 2A10 10 0 1 0 12 22 M12 11V17 M12 7V7.1")
    ]

    navigation = [
        {"path": p[0], "label": p[1], "icon": p[4]}
        for p in pages
    ]

    @app.context_processor
    def inject_navigation():
        return {"navigation": navigation}

    def create_page(title, description):
        def view():
            if title in ("Research Overview", "Exploratory Analysis"):
                return render_analytics(database, title, description)

            if title in ("Frequent Itemsets", "Association Rules"):
                return render_patterns(database, title, description)

            if title in ("Product Recommendation", "Evaluation & Experiments", "About Research"):
                return render_final_pages(database, title, description)


            return render_template(
                "placeholder.html",
                title=title,
                description=description
            )
        return view

    for index, (path, label, title, description, icon) in enumerate(pages):
        app.add_url_rule(
            path,
            endpoint="page_" + str(index),
            view_func=create_page(title, description),
            methods=["GET"]
        )

    @app.get("/api/health")
    def health():
        try:
            client.admin.command("ping")

            return jsonify({
                "application": "BasketInsight",
                "database": app.config["MONGO_DATABASE"],
                "connection": "connected",
                "status": "PASS"
            })

        except PyMongoError:
            return jsonify({
                "connection": "disconnected",
                "status": "FAIL"
            }), 503

    @app.get("/api/overview")
    def overview():
        try:
            documents = {}

            for key in [
                "eda_overview",
                "fpgrowth_summary",
                "cleaning_summary",
                "basket_summary"
            ]:
                document = database.summaries.find_one({
                    "_id": key
                })

                if document is None:
                    return jsonify({
                        "status": "FAIL",
                        "message": "Research data unavailable"
                    }), 503

                documents[key] = document["data"]

            return jsonify({
                "status": "PASS",
                "data": documents
            })

        except PyMongoError:
            return jsonify({
                "status": "FAIL",
                "message": "Database unavailable"
            }), 503

    return app


if __name__ == "__main__":
    app = create_app()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
