#!/bin/bash
# Lint and format the codebase

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "Running linters..."
echo ""

# Ruff check
echo "=== Python Import Sorting (isort) ==="
docker-compose -f "$PROJECT_DIR/docker-compose.yml" exec -T api isort --check-only src/ tests/ || {
    echo "Run: docker-compose exec api isort src/ tests/"
    exit 1
}

echo ""
echo "=== Python Formatting (Black) ==="
docker-compose -f "$PROJECT_DIR/docker-compose.yml" exec -T api black --check src/ tests/ || {
    echo "Run: docker-compose exec api black src/ tests/"
    exit 1
}

echo ""
echo "✓ All linters passed!"
