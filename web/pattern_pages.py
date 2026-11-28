from flask import render_template
from pymongo.errors import PyMongoError

from analytics_pages import display


def render_patterns(database, title, description):
    try:
        model = database.summaries.find_one({
            "_id": "fpgrowth_summary"
        })["data"]

        is_rules = title == "Association Rules"

        if is_rules:
            rows = list(
                database.association_rules.find({}).sort([
                    ("lift", -1),
                    ("confidence", -1),
                    ("_id", 1)
                ])
            )

            metrics = [
                ("Total Rules", len(rows)),
                ("Avg. Confidence", display(
                    model["average_confidence"], "percent"
                )),
                ("Max Lift", display(
                    model["max_lift"], "decimal"
                ))
            ]

        else:
            rows = list(
                database.frequent_itemsets.find({}).sort([
                    ("freq", -1),
                    ("_id", 1)
                ])
            )

            metrics = [
                ("Total Itemsets", len(rows)),
                ("Product Pairs", sum(
                    r["itemset_size"] == 2 for r in rows
                )),
                ("Min Support", display(
                    model["min_support"], "percent"
                ))
            ]

        return render_template(
            "patterns.html",
            title=title,
            description=description,
            rows=rows,
            metrics=metrics,
            model=model,
            is_rules=is_rules,
            display=display
        )

    except (PyMongoError, KeyError, TypeError):
        return render_template(
            "placeholder.html",
            title=title,
            description="Data penelitian belum dapat dimuat."
        ), 503
