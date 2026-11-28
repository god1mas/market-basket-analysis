const fs = require("fs");
const target = db.getSiblingDB("market_basket_analysis");

function readJSON(path) {
    return JSON.parse(fs.readFileSync(path, "utf8"));
}

function check(condition, message) {
    if (!condition) {
        throw new Error(message);
    }
}

function canonical(value) {
    if (Array.isArray(value)) {
        return value.map(canonical);
    }

    if (value !== null && typeof value === "object") {
        return Object.fromEntries(
            Object.keys(value).sort().map(
                key => [key, canonical(value[key])]
            )
        );
    }

    return value;
}

function equal(a, b) {
    return JSON.stringify(canonical(
        EJSON.serialize(a, { relaxed: true })
    )) === JSON.stringify(canonical(
        EJSON.serialize(b, { relaxed: true })
    ));
}

const eda = readJSON("results/eda/eda_results.json");

const parameters = readJSON(
    "results/experiments/parameter_experiments.json"
);

const scalability = readJSON(
    "results/experiments/scalability_experiments.json"
);

const itemsets = readJSON(
    "results/fpgrowth/frequent_itemsets_enriched.json"
);

const rules = readJSON(
    "results/fpgrowth/association_rules_enriched.json"
);

const catalog = readJSON(
    "results/fpgrowth/product_catalog.json"
);

const summaryFiles = {
    raw_data_profile:
        "results/eda/raw_data_profile.json",
    cleaned_data_profile:
        "results/eda/cleaned_data_profile.json",
    cleaning_summary:
        "results/eda/cleaning_summary.json",
    eda_overview:
        "results/eda/eda_results.json",
    basket_summary:
        "results/fpgrowth/basket_summary.json",
    fpgrowth_summary:
        "results/fpgrowth/fpgrowth_summary.json",
    fpgrowth_verification:
        "results/fpgrowth/fpgrowth_verification.json",
    experiment_verification:
        "results/experiments/experiment_verification.json",
    figure_manifest:
        "results/figures/figure_manifest.json"
};

const expected = {
    summaries: Object.entries(summaryFiles).map(
        ([name, path]) => ({
            _id: name,
            data: name === "eda_overview"
                ? eda.overview
                : readJSON(path)
        })
    ),

    eda_results: Object.entries(eda.analyses).map(
        ([name, rows]) => ({
            _id: name,
            rows: rows
        })
    ),

    frequent_itemsets: itemsets.map(row => ({
        _id: JSON.stringify(row.items),
        ...row
    })),

    association_rules: rules.map(row => ({
        _id: JSON.stringify([
            row.antecedent,
            row.consequent
        ]),
        ...row
    })),

    product_catalog: Object.entries(catalog).map(
        ([code, name]) => ({
            _id: code,
            stock_code: code,
            product_name: name
        })
    ),

    experiments: [
        ...parameters.summary.map(row => ({
            _id: row.experiment_id,
            experiment_type: "parameter",
            ...row
        })),
        ...scalability.summary.map(row => ({
            _id: row.experiment_id,
            experiment_type: "scalability",
            ...row
        }))
    ],

    experiment_runs: [
        ...parameters.raw_results.map(row => ({
            _id: `${row.experiment_id}-${row.repetition}`,
            experiment_type: "parameter",
            ...row
        })),
        ...scalability.raw_results.map(row => ({
            _id: `${row.experiment_id}-${row.repetition}`,
            experiment_type: "scalability",
            ...row
        }))
    ]
};

print("=== MONGODB READ VERIFICATION ===");

let verified = 0;

for (const [name, documents] of Object.entries(expected)) {

    const actual = target.getCollection(name)
        .find({})
        .toArray();

    check(
        actual.length === documents.length,
        "Count mismatch: " + name
    );

    const lookup = new Map(
        actual.map(doc => [doc._id, doc])
    );

    for (const doc of documents) {
        check(
            lookup.has(doc._id),
            "Missing document: " + doc._id
        );

        check(
            equal(doc, lookup.get(doc._id)),
            "Content mismatch: " + name + "/" + doc._id
        );

        verified++;
    }

    print(
        name.padEnd(23) +
        ": " + actual.length + " verified | PASS"
    );
}

print("\n=== DASHBOARD QUERY VERIFICATION ===");

// 1. Dashboard overview
const overview = target.summaries.findOne({
    _id: "eda_overview"
}).data;

check(
    overview.total_transactions === 19773,
    "Overview mismatch"
);

print("Dashboard Overview: PASS");

// 2. EDA query
const products = target.eda_results.findOne({
    _id: "top_products"
}).rows;

check(
    products.length === 10 &&
    products[0].StockCode === "85123A",
    "Top products mismatch"
);

print("EDA Results Query: PASS");

// 3. Frequent itemset query
const pairs = target.frequent_itemsets
    .find({ itemset_size: 2 })
    .sort({ freq: -1 })
    .toArray();

check(
    pairs.length === 10 &&
    pairs[0].freq === 825,
    "Frequent itemset mismatch"
);

print("Frequent Itemsets Query: PASS");

// 4. Association rules query
const strongest = target.association_rules
    .find({})
    .sort({ lift: -1 })
    .limit(1)
    .toArray()[0];

check(
    Math.abs(strongest.lift - 16.125706985657047)
        < 1e-9,
    "Association rule mismatch"
);

print("Association Rules Query: PASS");

// 5. Product search
const product = target.product_catalog.findOne({
    _id: "22698"
});

check(
    product.product_name ===
    "PINK REGENCY TEACUP AND SAUCER",
    "Product search mismatch"
);

print("Product Catalog Query: PASS");

// 6. Recommendation query
const recommendations = target.association_rules
    .find({ antecedent: "22698" })
    .sort({ confidence: -1 })
    .toArray();

check(
    recommendations.length > 0 &&
    recommendations[0].consequent.includes("22697"),
    "Recommendation query mismatch"
);

print("Product Recommendation Query: PASS");

// 7. Experiment queries
check(
    target.experiments.countDocuments({
        experiment_type: "parameter"
    }) === 6,
    "Parameter experiments mismatch"
);

check(
    target.experiments.countDocuments({
        experiment_type: "scalability"
    }) === 4,
    "Scalability experiments mismatch"
);

check(
    target.experiment_runs.countDocuments({}) === 30,
    "Experiment runs mismatch"
);

print("Experiment Queries: PASS");

print("\n=== SAMPLE PRODUCT RECOMMENDATION ===");

print("Selected Product: " + product.product_name);

for (const rule of recommendations) {
    print(
        "Recommended: " +
        rule.consequent_names.join(" + ") +
        " | Confidence: " +
        (rule.confidence * 100).toFixed(2) + "%" +
        " | Lift: " + rule.lift.toFixed(4)
    );
}

check(verified === 4010, "Total verification mismatch");

print("\n=== MONGODB VERIFICATION SUMMARY ===");
print("Verified Collections: 7/7");
print("Verified Documents: " + verified);
print("Source Content Consistency: PASS");
print("Dashboard Queries: PASS");
print("Recommendation Query: PASS");
print("MONGODB INTEGRATION: PASS");
