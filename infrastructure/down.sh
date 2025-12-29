#!/usr/bin/env bash
# Stop PostgreSQL database container
# Works on macOS and Linux

set -e

CONTAINER_NAME="errflow-postgres"

echo "==> Stopping PostgreSQL container"

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH"
    exit 1
fi

# Check if container exists and stop it
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        echo "==> Stopping container: $CONTAINER_NAME"
        docker stop "$CONTAINER_NAME"
        echo "==> Container stopped"
    else
        echo "==> Container is not running"
    fi
else
    echo "==> Container does not exist"
fi

echo "==> Done"
echo ""
echo "Note: Data is preserved in volume. Use reset.sh to remove data."


