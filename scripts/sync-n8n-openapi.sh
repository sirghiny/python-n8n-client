#!/usr/bin/env bash

set -e
set -u
set -o pipefail

URL="https://docs.n8n.io/api/v1/openapi.yml"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
TARGET_FILE="${SCRIPT_DIR}/../src/n8n/openapi.yml"
TEMP_FILE=$(mktemp)
trap 'rm -f "${TEMP_FILE}"' EXIT

echo "Downloading n8n OpenAPI schema from ${URL}..."
if ! curl -sS -f -o "${TEMP_FILE}" "${URL}"; then
  echo "Error: Failed to download the OpenAPI schema from ${URL}." >&2
  exit 1
fi
mkdir -p "$(dirname "${TARGET_FILE}")"
cp "${TEMP_FILE}" "${TARGET_FILE}"
echo "Successfully synced n8n OpenAPI schema to ${TARGET_FILE}"
