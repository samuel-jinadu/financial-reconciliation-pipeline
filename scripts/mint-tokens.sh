#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -f "${SCRIPT_DIR}/.env" ]; then
  set -a
  source "${SCRIPT_DIR}/.env"
  set +a
fi


export TOKEN=$(curl -sk "${OAUTH_HOST}/${TENANT_ID}/oauth2/v2.0/token" \
  -d grant_type=client_credentials \
  -d client_id="${CLIENT_ID}" \
  -d client_secret="${CLIENT_SECRET}" \
  -d scope="https://api.fabric.microsoft.com/.default" | jq -r .access_token)


export STORAGE_TOKEN=$(curl -sk "${OAUTH_HOST}/${TENANT_ID}/oauth2/v2.0/token" \
  -d grant_type=client_credentials \
  -d client_id="${CLIENT_ID}" \
  -d client_secret="${CLIENT_SECRET}" \
  -d scope="https://storage.azure.com/.default" | jq -r .access_token)

GRAPH_TOKEN=$(curl -sk "${OAUTH_HOST}/${TENANT_ID}/oauth2/v2.0/token" \
  -d grant_type=client_credentials \
  -d client_id="${CLIENT_ID}" \
  -d client_secret="${CLIENT_SECRET}" \
  -d scope="https://graph.microsoft.com/.default" | jq -r .access_token)


EXISTING_APP_ID=$(curl -sk "${OAUTH_HOST}/graph/v1.0/applications" \
  -H "Authorization: Bearer ${GRAPH_TOKEN}" | \
  jq -r '.value[]? | select(.displayName == "Azure SQL Database" or (.identifierUris // [] | index("https://database.windows.net"))) | .id' | head -n 1)

if [ -z "${EXISTING_APP_ID}" ]; then
  curl -sk -X POST "${OAUTH_HOST}/graph/v1.0/applications" \
    -H "Authorization: Bearer ${GRAPH_TOKEN}" \
    -H "Content-Type: application/json" \
    -d '{
      "displayName": "Azure SQL Database",
      "identifierUris": ["https://database.windows.net"]
    }' | jq .
else
  echo "Azure SQL Database application already registered (ID: ${EXISTING_APP_ID})"
fi



export SQL_TOKEN=$(curl -sk "${OAUTH_HOST}/${TENANT_ID}/oauth2/v2.0/token" \
  -d grant_type=client_credentials \
  -d client_id="${CLIENT_ID}" \
  -d client_secret="${CLIENT_SECRET}" \
  -d scope="https://database.windows.net/.default" | jq -r .access_token)
