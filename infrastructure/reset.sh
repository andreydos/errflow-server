#!/usr/bin/env bash
# Reset PostgreSQL database - removes container and volume
# Works on macOS and Linux

set -e

CONTAINER_NAME="errflow-postgres"
VOLUME_NAME="errflow-postgres-data"

echo "==> Resetting PostgreSQL database"
echo "    This will DELETE all data!"
echo ""

# Prompt for confirmation unless -y flag is passed
if [ "$1" != "-y" ]; then
    read -p "Are you sure? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Aborted."
        exit 0
    fi
fi

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH"
    exit 1
fi

# Stop and remove container
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "==> Stopping container: $CONTAINER_NAME"
    docker stop "$CONTAINER_NAME" 2>/dev/null || true
    echo "==> Removing container: $CONTAINER_NAME"
    docker rm "$CONTAINER_NAME"
else
    echo "==> Container does not exist"
fi

# Remove volume
if docker volume ls --format '{{.Name}}' | grep -q "^${VOLUME_NAME}$"; then
    echo "==> Removing volume: $VOLUME_NAME"
    docker volume rm "$VOLUME_NAME"
else
    echo "==> Volume does not exist"
fi

echo "==> Reset complete"
echo ""
echo "Run infrastructure/up.sh to create a fresh database."


