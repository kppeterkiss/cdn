#!/bin/bash
set -e

# Wait for InfluxDB to start
sleep 10

# Define variables
INFLUX_HOST="http://localhost:8181"
INFLUX_TOKEN="admin:adminpassword"
BUCKET_NAME="Active_servives"
RETENTION_PERIOD="1d" # Retain data for 30 days

# Create a bucket with a retention policy
curl -X POST "$INFLUX_HOST/api/v2/buckets" \
  -u $INFLUX_TOKEN \
  -H "Content-Type: application/json" \
  -d '{
        "name": "'"$BUCKET_NAME"'",
        "retentionRules": [
          {
            "type": "expire",
            "everySeconds": 2592000
          }
        ]
      }'

echo "Bucket '$BUCKET_NAME' with retention policy of $RETENTION_PERIOD created successfully."
