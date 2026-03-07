#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status
set -e
# Treat unset variables as an error when substituting
set -u
# The return value of a pipeline is the status of the last command to exit with a non-zero status
set -o pipefail

# Define variables
URL="https://docs.n8n.io/api/v1/openapi.yml"
# Resolve the directory of the script to make paths relative to the script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
TARGET_FILE="${SCRIPT_DIR}/../src/n8n/openapi.yml"
TEMP_FILE=$(mktemp)

# Clean up temp file on exit
trap 'rm -f "${TEMP_FILE}"' EXIT

echo "Downloading n8n OpenAPI schema from ${URL}..."

# Download the file using curl with options to handle errors
# -s : Silent or quiet mode
# -S : Show error even if silent
# -f : Fail silently (no output at all) on server errors
# -o : Write to output file
if ! curl -sS -f -o "${TEMP_FILE}" "${URL}"; then
  echo "Error: Failed to download the OpenAPI schema from ${URL}." >&2
  exit 1
fi

# Ensure the target directory exists
mkdir -p "$(dirname "${TARGET_FILE}")"

# Copy the contents to the target file
cp "${TEMP_FILE}" "${TARGET_FILE}"

echo "Successfully synced n8n OpenAPI schema to ${TARGET_FILE}"
