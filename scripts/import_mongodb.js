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

// 1. Research summaries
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

const summaries = Object.entries(summaryFiles).map(
    ([name, path]) => ({
        _id: name,
        data: name === "eda_overview"
            ? eda.overview
            : readJSON(path)
    })
);

// 2. EDA results
const edaResults = Object.entries(eda.analyses).map(
    ([name, rows]) => ({
        _id: name,
        rows: rows
    })
);

// 3. Frequent itemsets
const frequentItemsets = itemsets.map(row => ({
    _id: JSON.stringify(row.items),
    ...row
}));

// 4. Association rules
const associationRules = rules.map(row => ({
    _id: JSON.stringify([
        row.antecedent,
        row.consequent
    ]),
    ...row
}));

// 5. Product catalog
const productCatalog = Object.entries(catalog).map(
    ([code, name]) => ({
        _id: code,
        stock_code: code,
        product_name: name
    })
);

// 6. Experiment summaries
const experiments = [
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
];

// 7. Individual experiment runs
const experimentRuns = [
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
];

const collections = {
    summaries: summaries,
    eda_results: edaResults,
    frequent_itemsets: frequentItemsets,
    association_rules: associationRules,
    product_catalog: productCatalog,
    experiments: experiments,
    experiment_runs: experimentRuns
};

const expected = {
    summaries: 9,
    eda_results: 5,
    frequent_itemsets: 143,
    association_rules: 14,
    product_catalog: 3799,
    experiments: 10,
    experiment_runs: 30
};

print("=== MONGODB CONNECTION ===");

check(
    target.runCommand({ ping: 1 }).ok === 1,
    "MongoDB connection failed"
);

print("Database: " + target.getName());
print("Server Version: " + target.version());
print("Connection: PASS");

// Validate all input files before writing
print("\n=== SOURCE VALIDATION ===");

for (const [name, documents] of Object.entries(collections)) {

    check(
        documents.length === expected[name],
        "Unexpected source count: " + name
    );

    check(
        new Set(documents.map(d => d._id)).size
            === documents.length,
        "Duplicate source IDs: " + name
    );

    print(name + ": PASS");
}

// Import using batch upserts
print("\n=== COLLECTION IMPORT ===");

for (const [name, documents] of Object.entries(collections)) {

    const collection = target.getCollection(name);

    for (let i = 0; i < documents.length; i += 500) {

        const batch = documents.slice(i, i + 500);

        collection.bulkWrite(
            batch.map(doc => ({
                replaceOne: {
                    filter: { _id: doc._id },
                    replacement: doc,
                    upsert: true
                }
            })),
            { ordered: true }
        );
    }

    const actual = collection.countDocuments({});

    check(
        actual === expected[name],
        "Collection count mismatch: " + name
    );

    print(
        name.padEnd(23) +
        " : " + actual + " documents | PASS"
    );
}

// Create indexes for dashboard queries
print("\n=== DATABASE INDEXING ===");

target.frequent_itemsets.createIndex({
    itemset_size: 1,
    freq: -1
});

target.frequent_itemsets.createIndex({
    items: 1
});

target.association_rules.createIndex({
    lift: -1
});

target.association_rules.createIndex({
    confidence: -1
});

target.association_rules.createIndex({
    antecedent: 1
});

target.association_rules.createIndex({
    consequent: 1
});

target.product_catalog.createIndex({
    product_name: 1
});

target.experiments.createIndex({
    experiment_type: 1
});

target.experiment_runs.createIndex({
    experiment_id: 1,
    repetition: 1
});

print("Query Indexes: PASS");

// Verify total document count
let total = 0;

for (const name of Object.keys(collections)) {
    total += target.getCollection(name).countDocuments({});
}

check(total === 4010, "Total document count mismatch");

print("\n=== MONGODB IMPORT SUMMARY ===");
print("Database: " + target.getName());
print("Imported Collections: 7/7");
print("Total Documents: " + total);
print("Source Validation: PASS");
print("Collection Count Validation: PASS");
print("Database Indexing: PASS");
print("MONGODB DATA IMPORT: PASS");
