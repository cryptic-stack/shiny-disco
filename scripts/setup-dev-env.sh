#!/bin/bash
# Setup development environment with pre-commit hooks, etc.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "Setting up development environment..."

# Setup git hooks
if [ -d "$PROJECT_DIR/.git" ]; then
    echo "Installing git hooks..."
    
    mkdir -p "$PROJECT_DIR/.git/hooks"
    
    cat > "$PROJECT_DIR/.git/hooks/pre-commit" << 'EOF'
#!/bin/bash
# Pre-commit hook - runs basic checks

echo "Running pre-commit checks..."

# Check for debug statements
if git diff --cached | grep -q "console.log\|debugger\|print(\|pdb.set_trace"; then
    echo "Error: Debug statements found. Please remove them."
    exit 1
fi

echo "Pre-commit checks passed!"
exit 0
EOF
    
    chmod +x "$PROJECT_DIR/.git/hooks/pre-commit"
    echo "✓ Git hooks installed"
fi

# Make dev.sh executable
chmod +x "$PROJECT_DIR/dev.sh"
echo "✓ dev.sh is executable"

# Check for .env
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo "⚠ .env file not found. Run: ./dev.sh start"
fi

echo ""
echo "✓ Development environment setup complete!"
echo ""
echo "Next steps:"
echo "  1. Run: ./dev.sh start"
echo "  2. Open: http://localhost:3000"
echo ""
