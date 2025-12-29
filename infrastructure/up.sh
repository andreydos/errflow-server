#!/usr/bin/env bash
# Start PostgreSQL database in Docker
# Works on macOS and Linux

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Load environment variables if .env exists
if [ -f "$PROJECT_ROOT/.env" ]; then
    set -a
    source "$PROJECT_ROOT/.env"
    set +a
fi

# Default values
ERRFLOW_DB_HOST="${ERRFLOW_DB_HOST:-localhost}"
ERRFLOW_DB_PORT="${ERRFLOW_DB_PORT:-5432}"
ERRFLOW_DB_NAME="${ERRFLOW_DB_NAME:-errflow}"
ERRFLOW_DB_USER="${ERRFLOW_DB_USER:-errflow}"
ERRFLOW_DB_PASSWORD="${ERRFLOW_DB_PASSWORD:-errflow_secret}"

CONTAINER_NAME="errflow-postgres"
VOLUME_NAME="errflow-postgres-data"

echo "==> Starting PostgreSQL for errflow-server"
echo "    Container: $CONTAINER_NAME"
echo "    Port: $ERRFLOW_DB_PORT"
echo "    Database: $ERRFLOW_DB_NAME"
echo "    User: $ERRFLOW_DB_USER"

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH"
    exit 1
fi

# Check if container already exists
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    # Container exists - check if running
    if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        echo "==> Container already running"
    else
        echo "==> Starting existing container"
        docker start "$CONTAINER_NAME"
    fi
else
    # Create new container
    echo "==> Creating new PostgreSQL container"

    # Create volume if it doesn't exist
    if ! docker volume ls --format '{{.Name}}' | grep -q "^${VOLUME_NAME}$"; then
        echo "==> Creating volume: $VOLUME_NAME"
        docker volume create "$VOLUME_NAME"
    fi

    docker run -d \
        --name "$CONTAINER_NAME" \
        -e POSTGRES_USER="$ERRFLOW_DB_USER" \
        -e POSTGRES_PASSWORD="$ERRFLOW_DB_PASSWORD" \
        -e POSTGRES_DB="$ERRFLOW_DB_NAME" \
        -p "$ERRFLOW_DB_PORT:5432" \
        -v "$VOLUME_NAME:/var/lib/postgresql/data" \
        --health-cmd="pg_isready -U $ERRFLOW_DB_USER -d $ERRFLOW_DB_NAME" \
        --health-interval=5s \
        --health-timeout=5s \
        --health-retries=5 \
        postgres:16-alpine
fi

# Wait for PostgreSQL to be ready
echo "==> Waiting for PostgreSQL to be ready..."
RETRIES=30
until docker exec "$CONTAINER_NAME" pg_isready -U "$ERRFLOW_DB_USER" -d "$ERRFLOW_DB_NAME" > /dev/null 2>&1; do
    RETRIES=$((RETRIES - 1))
    if [ $RETRIES -le 0 ]; then
        echo "Error: PostgreSQL did not become ready in time"
        exit 1
    fi
    sleep 1
done

echo "==> PostgreSQL is ready!"
echo ""
echo "Connection details:"
echo "  Host:     $ERRFLOW_DB_HOST"
echo "  Port:     $ERRFLOW_DB_PORT"
echo "  Database: $ERRFLOW_DB_NAME"
echo "  User:     $ERRFLOW_DB_USER"
echo ""
echo "Next steps:"
echo "  1. Activate venv:  source .venv/bin/activate"
echo "  2. Run migrations: alembic upgrade head"
echo "  3. Seed data:      python -m scripts.seed"
echo "  4. Start server:   uvicorn app.main:app --reload"


