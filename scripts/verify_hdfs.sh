#!/usr/bin/env bash

set -euo pipefail

HDFS_DIR="/market-basket-analysis/raw"

echo "=== HDFS DATASET INTEGRITY ==="

for file in online_retail.xlsx online_retail.csv; do

    echo ""
    echo "File: $file"

    LOCAL_HASH=$(sha256sum "data/raw/$file" | awk '{print $1}')

    HDFS_HASH=$(hdfs dfs -cat "$HDFS_DIR/$file" | sha256sum | awk '{print $1}')

    LOCAL_SIZE=$(stat -c%s "data/raw/$file")
    HDFS_SIZE=$(hdfs dfs -stat '%b' "$HDFS_DIR/$file")

    echo "Local SHA256 : $LOCAL_HASH"
    echo "HDFS SHA256  : $HDFS_HASH"
    echo "Local Size   : $LOCAL_SIZE bytes"
    echo "HDFS Size    : $HDFS_SIZE bytes"

    if [ "$LOCAL_HASH" = "$HDFS_HASH" ] && \
       [ "$LOCAL_SIZE" = "$HDFS_SIZE" ]; then
        echo "Integrity: PASS"
    else
        echo "Integrity: FAIL"
        exit 1
    fi

done

echo ""
echo "HDFS DATASET INTEGRITY: PASS"
