#!/bin/bash
set -e

echo "🚀 Installing Akamai Jira CLI + MCP setup..."

# Install Jira CLI
if ! command -v jira &> /dev/null; then
    echo "📦 Installing Jira CLI..."
    brew install ankitpokhrel/jira-cli/jira-cli
else
    echo "✅ Jira CLI already installed"
fi

# Setup jira-mcp
if [[ -d ~/EAA/jira-mcp ]]; then
    echo "📦 Setting up jira-mcp..."
    cd ~/EAA/jira-mcp

    # Fix Python version
    if grep -q 'requires-python = ">=3.14"' pyproject.toml; then
        echo "   Fixing Python version requirement..."
        sed -i '' 's/requires-python = ">=3.14"/requires-python = ">=3.12"/' pyproject.toml
    fi

    # Fix timeout bug
    if grep -q 'timeout=get_config("CMD_TIMEOUT_SECONDS")' src/jira_mcp/shell.py; then
        echo "   Fixing timeout bug..."
        sed -i '' 's/timeout=get_config("CMD_TIMEOUT_SECONDS")/timeout=60/' src/jira_mcp/shell.py
    fi

    # Install dependencies
    echo "   Installing dependencies..."
    uv sync

    echo "✅ jira-mcp setup complete"
else
    echo "⚠️  jira-mcp directory not found at ~/EAA/jira-mcp"
    echo "   Clone it first if needed"
fi

echo ""
echo "✅ Installation complete!"
echo ""
echo "Next steps:"
echo "1. Run: jira init --force"
echo "2. Enter mTLS configuration details"
echo "3. Run: ~/.claude/skills/akamai-jira-mcp/verify.sh"
echo "4. Restart Claude Code in ~/EAA/agent"
