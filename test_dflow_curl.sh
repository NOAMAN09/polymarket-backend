#!/bin/bash

# Load env vars if possible, or just expect them to be set or use placeholder
API_KEY=$(grep "DFLOW_API_KEY" backend/.env | cut -d '=' -f2)

# If no key found, warn
if [ -z "$API_KEY" ]; then
    echo "Warning: DFLOW_API_KEY not found in backend/.env or empty."
fi

echo "Testing DFlow Markets API (Prediction Markets)..."
curl -s -X GET "https://prediction-markets-api.dflow.net/api/v1/markets" \
     -H "x-api-key: $API_KEY" \
     -H "Content-Type: application/json" | head -c 200
echo "..."

echo -e "\n\nTesting DFlow Quote API (Mock)..."
# Using dummy params to check connectivity
curl -s -X GET "https://b.quote-api.dflow.net/quote?marketId=test&side=buy&amount=10" \
     -H "x-api-key: $API_KEY" \
     -H "Content-Type: application/json" | head -c 200
echo "..."
