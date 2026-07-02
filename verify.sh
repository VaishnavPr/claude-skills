#!/bin/bash
echo "🔍 Verifying Akamai Jira CLI + MCP setup..."

# Check Jira CLI
if ! command -v jira &> /dev/null; then
    echo "❌ Jira CLI not installed"
    exit 1
fi
echo "✅ Jira CLI installed: $(jira version | grep Version)"

# Check certificates
if [[ ! -f ~/.certs/sumeetg.crt ]] || [[ ! -f ~/.certs/sumeetg.key ]] || [[ ! -f ~/.certs/akamai_ca.pem ]]; then
    echo "❌ Certificates missing in ~/.certs/"
    exit 1
fi
echo "✅ Certificates present"

# Check Jira CLI config
if [[ ! -f ~/.config/.jira/.config.yml ]]; then
    echo "❌ Jira config missing"
    exit 1
fi
echo "✅ Jira config present"

# Test Jira connection
if jira me &> /dev/null; then
    echo "✅ Jira CLI connected: $(jira me)"
else
    echo "❌ Jira CLI connection failed"
    exit 1
fi

# Check jira-mcp
if [[ ! -d ~/EAA/jira-mcp ]]; then
    echo "❌ jira-mcp directory not found"
    exit 1
fi
echo "✅ jira-mcp directory present"

# Check MCP dependencies
cd ~/EAA/jira-mcp
if [[ ! -d .venv ]]; then
    echo "❌ jira-mcp virtual environment not found"
    exit 1
fi
echo "✅ jira-mcp dependencies installed"

# Test MCP server
echo "🧪 Testing MCP server..."
if PYTHONPATH=. uv run python -c "from src.jira_mcp.tools.issues import get_current_jira_user; print(get_current_jira_user())" &> /dev/null; then
    echo "✅ MCP server working"
else
    echo "❌ MCP server test failed"
    exit 1
fi

echo ""
echo "🎉 All checks passed! Setup is complete."
echo "   Restart Claude Code in ~/EAA/agent to use MCP tools."
