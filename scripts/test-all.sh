#!/bin/bash
# Run all tests for the project

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "Running all tests..."
echo ""

# Backend tests
echo "=== Backend Tests ==="
docker-compose -f "$PROJECT_DIR/docker-compose.yml" exec -T api pytest tests/ -v --tb=short

# Add frontend tests when available
# echo ""
# echo "=== Frontend Tests ==="
# docker-compose -f "$PROJECT_DIR/docker-compose.yml" exec -T web npm test

echo ""
echo "✓ All tests completed!"
