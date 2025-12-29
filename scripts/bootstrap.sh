#!/usr/bin/env bash
# Bootstrap local Python development environment
# Works on macOS and Linux

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_ROOT/.venv"
PYTHON_MIN_VERSION="3.12"

echo "==> Bootstrapping errflow-server development environment"
echo ""

# Function to compare version numbers
version_gte() {
    # Returns 0 (true) if $1 >= $2
    [ "$(printf '%s\n' "$1" "$2" | sort -V | head -n1)" = "$2" ]
}

# Find Python 3.12+
find_python() {
    local candidates=("python3.12" "python3.13" "python3" "python")
    
    for cmd in "${candidates[@]}"; do
        if command -v "$cmd" &> /dev/null; then
            local version
            version=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null || echo "0.0")
            if version_gte "$version" "$PYTHON_MIN_VERSION"; then
                echo "$cmd"
                return 0
            fi
        fi
    done
    
    return 1
}

# Check Python availability
echo "==> Checking Python installation..."
PYTHON_CMD=$(find_python) || {
    echo "Error: Python $PYTHON_MIN_VERSION or higher is required"
    echo ""
    echo "Please install Python $PYTHON_MIN_VERSION using:"
    echo "  macOS:   brew install python@3.12"
    echo "  Ubuntu:  sudo apt install python3.12 python3.12-venv"
    echo "  Fedora:  sudo dnf install python3.12"
    exit 1
}

PYTHON_VERSION=$("$PYTHON_CMD" --version)
echo "    Found: $PYTHON_VERSION ($PYTHON_CMD)"

# Create virtual environment
if [ -d "$VENV_DIR" ]; then
    echo "==> Virtual environment already exists: $VENV_DIR"
    read -p "    Recreate it? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "==> Removing existing virtual environment"
        rm -rf "$VENV_DIR"
    else
        echo "==> Using existing virtual environment"
    fi
fi

if [ ! -d "$VENV_DIR" ]; then
    echo "==> Creating virtual environment: $VENV_DIR"
    "$PYTHON_CMD" -m venv "$VENV_DIR"
fi

# Activate virtual environment
echo "==> Activating virtual environment"
source "$VENV_DIR/bin/activate"

# Upgrade pip
echo "==> Upgrading pip"
pip install --upgrade pip --quiet

# Install dependencies
echo "==> Installing dependencies from requirements.txt"
pip install -r "$PROJECT_ROOT/requirements.txt" --quiet

# Check if dev requirements exist and ask to install
if [ -f "$PROJECT_ROOT/requirements-dev.txt" ]; then
    read -p "==> Install development dependencies? (Y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Nn]$ ]]; then
        echo "==> Installing development dependencies"
        pip install -r "$PROJECT_ROOT/requirements-dev.txt" --quiet
    fi
fi

# Create .env file if it doesn't exist
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    if [ -f "$PROJECT_ROOT/env.example" ]; then
        echo "==> Creating .env from env.example"
        cp "$PROJECT_ROOT/env.example" "$PROJECT_ROOT/.env"
    fi
fi

echo ""
echo "==> Bootstrap complete!"
echo ""
echo "Next steps:"
echo ""
echo "  1. Activate the virtual environment:"
echo "     source .venv/bin/activate"
echo ""
echo "  2. Start the PostgreSQL database:"
echo "     ./infrastructure/up.sh"
echo ""
echo "  3. Run database migrations:"
echo "     alembic upgrade head"
echo ""
echo "  4. Seed the demo project:"
echo "     python -m scripts.seed"
echo ""
echo "  5. Start the development server:"
echo "     uvicorn app.main:app --reload"
echo ""
echo "  API will be available at http://localhost:8000"
echo "  API docs at http://localhost:8000/docs"


