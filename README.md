# Akamai Jira MCP - Quick Reference

## Usage

In any new Claude Code session, simply say:
```
/akamai-jira-mcp
```

Or ask Claude to:
- "Setup Jira MCP for Track.akamai.com"
- "Help me configure Akamai Jira CLI"
- "Check my Jira MCP setup"

## Quick Commands

### Verify Setup
```bash
~/.claude/skills/akamai-jira-mcp/verify.sh
```

### Reinstall/Fix Issues
```bash
~/.claude/skills/akamai-jira-mcp/install.sh
```

### Manual Commands

#### View an issue
```bash
jira issue view BWVONE-48011
```

#### List my issues
```bash
jira issue list -a$(jira me) --plain
```

#### Create issue
```bash
jira issue create
```

## MCP Tools Available (after restarting in ~/EAA/agent)

Claude will have access to these functions:

- `view_issue("BWVONE-48011")` - View issue details
- `list_issues(assigned_to_me=True)` - List your issues  
- `create_issue(project="BWVONE", summary="...")` - Create issue
- `add_comment("BWVONE-123", "comment text")` - Add comment
- `add_worklog("BWVONE-123", "2h", "work description")` - Log time

...and many more!

## Files Created

- `~/.claude/skills/akamai-jira-mcp/skill.md` - Main skill documentation
- `~/.claude/skills/akamai-jira-mcp/verify.sh` - Verification script
- `~/.claude/skills/akamai-jira-mcp/install.sh` - Installation script
- `~/.config/.jira/.config.yml` - Jira CLI configuration
- `~/.claude.json` - MCP server configuration (in EAA/agent project)

## Troubleshooting

### "Command not found: jira"
```bash
brew install ankitpokhrel/jira-cli/jira-cli
```

### "open : no such file or directory"
```bash
jira init --force
# Re-enter all configuration details
```

### Python version issues
```bash
cd ~/EAA/jira-mcp
sed -i '' 's/requires-python = ">=3.14"/requires-python = ">=3.12"/' pyproject.toml
uv sync
```

### MCP tools not showing up
1. Restart Claude Code session
2. Make sure you're in `~/EAA/agent` directory
3. Check MCP server is enabled in `~/.claude.json`

## Next Steps

**To use MCP tools:**
1. Type `/quit` to exit this session
2. Start new Claude Code session in `~/EAA/agent`
3. Ask Claude to use Jira tools!

Example:
```
List my open issues in BWVONE
```

```
View issue BWVONE-48011
```

```
Create a task in BWVONE for fixing authentication bug
```
