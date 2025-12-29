#!/usr/bin/env bash
# Tail PostgreSQL container logs
# Works on macOS and Linux

set -e

CONTAINER_NAME="errflow-postgres"

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH"
    exit 1
fi

# Check if container exists
if ! docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "Error: Container $CONTAINER_NAME does not exist"
    echo "Run infrastructure/up.sh first"
    exit 1
fi

# Default to following logs with 100 lines of history
LINES="${1:-100}"

echo "==> Showing last $LINES lines of PostgreSQL logs (Ctrl+C to exit)"
echo ""

docker logs -f --tail "$LINES" "$CONTAINER_NAME"


