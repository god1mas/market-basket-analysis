const fs = require("fs");

const data = JSON.parse(
    fs.readFileSync(
        "tests/hdfs/integration-result.json",
        "utf8"
    )
);

print("=== MONGODB WRITE TEST ===");

const result = db.integration_tests.replaceOne(
    { _id: data._id },
    data,
    { upsert: true }
);

printjson(result);

print("=== MONGODB READ TEST ===");

const saved = db.integration_tests.findOne({
    _id: "environment_integration"
});

printjson(saved);

if (
    result.acknowledged &&
    saved &&
    saved.status === "PASS" &&
    saved.total_lines === 5 &&
    saved.total_words === 18 &&
    saved.source === data.source &&
    saved.spark_version === data.spark_version
) {
    print("MONGODB INTEGRATION: PASS");
} else {
    throw new Error("MONGODB INTEGRATION: FAIL");
}
