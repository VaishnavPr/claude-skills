# DEXP AI Tools - Complete Setup Guide

**Repository:** `~/EAA/dexp-ai-tools`  
**Status:** ✅ **WORKING** - Both Jira and Confluence with mTLS!

## What is DEXP AI Tools?

Official Akamai CLI tools for:
- **Jira** (`dexp-jira`) - Track.akamai.com
- **Confluence** (`dexp-confluence`) - Collaborate.akamai.com  
- **Bitbucket** (`dexp-review`) - Git.source.akamai.com
- **Jenkins** (`dexp-jenkins`) - LunaBuild.akamai.com

All use **mTLS certificate authentication** with your Akamai engineering certificates.

## Installation

### 1. Clone Repository

```bash
cd ~/EAA
git clone ssh://git@git.source.akamai.com:7999/dexp/dexp-ai-tools.git
cd dexp-ai-tools
```

### 2. Create Environment File

```bash
cp .env.example .env
```

Edit `.env`:
```bash
# User Configuration
DEXP_USER=sumeetg

# Certificate Paths
CERT_PATH=~/.certs/sumeetg.crt
KEY_PATH=~/.certs/sumeetg.key

# Jira Configuration
JIRA_URL=https://track-api.akamai.com
JIRA_API_BASE=/jira/rest/api/2
JIRA_CERT_PATH=${CERT_PATH}
JIRA_KEY_PATH=${KEY_PATH}

# Confluence Configuration  
CONFLUENCE_URL=https://api.collaborate.akamai.com
CONFLUENCE_API_BASE=/confluence/rest/api
CONFLUENCE_CERT_PATH=${CERT_PATH}
CONFLUENCE_KEY_PATH=${KEY_PATH}

# Bitbucket Configuration
BITBUCKET_BASE_URL=https://api.git.source.akamai.com
BITBUCKET_CERT_PATH=${CERT_PATH}
BITBUCKET_KEY_PATH=${KEY_PATH}
```

### 3. Install Package

```bash
uv venv
uv pip install -e .
```

### 4. Activate Environment

```bash
source .venv/bin/activate
```

## Bug Fixes Required

**IMPORTANT:** The package has bugs where it uses `base_url` instead of `url`. Fix with:

```bash
cd ~/EAA/dexp-ai-tools
sed -i '' 's/settings\.confluence\.base_url/settings.confluence.url/g' src/dexp_ai_tools/clients/confluence.py
sed -i '' 's/settings\.jira\.base_url/settings.jira.url/g' src/dexp_ai_tools/clients/jira.py
```

## Verification

### Test Jira
```bash
source .venv/bin/activate
dexp-jira get BWVONE-48011
```

### Test Confluence
```bash
dexp-confluence spaces --limit 5
dexp-confluence search "deployment" --limit 5
```

### Test Bitbucket
```bash
dexp-review 806 agent EAA
```

## Available Commands

### Jira CLI (`dexp-jira`)

```bash
# Get issue
dexp-jira get BWVONE-123

# Create issue
dexp-jira create BWVONE --summary "Bug title" --type Bug --priority High

# Update issue
dexp-jira update BWVONE-123 --priority High --assignee username

# Transition
dexp-jira transition BWVONE-123 "In Progress"

# Add comment
dexp-jira comment BWVONE-123 "Comment text"

# Search
dexp-jira search "project = BWVONE AND status = Open" --limit 25

# JSON output
dexp-jira get BWVONE-123 --json
```

### Confluence CLI (`dexp-confluence`)

```bash
# Search pages
dexp-confluence search "API documentation" --limit 10
dexp-confluence search "deployment" --space EAAGOV --limit 5

# Get page by ID
dexp-confluence get 1326231217 --content

# Get page by title
dexp-confluence get-by-title "Deployment Guide" --space EAAGOV

# List spaces
dexp-confluence spaces --limit 10

# List child pages
dexp-confluence children 1326231217

# JSON output
dexp-confluence search "test" --json
```

### Bitbucket CLI (`dexp-review`)

```bash
# Get PR for review
dexp-review 806 agent EAA

# Post summary comment
dexp-review 806 agent EAA --post-summary "LGTM!"

# Post inline comments
dexp-review 806 agent EAA --post-issues findings.json
```

## Integration with MCP

These CLI tools can be wrapped in MCP servers for Claude Code integration.

### Option 1: Use existing jira-mcp
Keep using `~/EAA/jira-mcp` which wraps the `jira` CLI (ankitpokhrel).

### Option 2: Create dexp-mcp wrapper
Create new MCP server that wraps `dexp-jira` and `dexp-confluence` commands.

### Option 3: Use both
- `jira-mcp` for Jira (already working)
- `confluence-mcp` wrapping `dexp-confluence`

## Comparison: jira CLI vs dexp-jira

| Feature | jira (ankitpokhrel) | dexp-jira |
|---------|---------------------|-----------|
| Installation | brew | Python/uv |
| Config | ~/.config/.jira/.config.yml | .env file |
| Status | ✅ Working | ✅ Working |
| MCP Integration | ✅ jira-mcp server | Can create |

**Recommendation:** Stick with `jira` CLI + `jira-mcp` for Jira (already working), use `dexp-confluence` for Confluence.

## Quick Reference

```bash
# Activate DEXP tools
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate

# Jira
dexp-jira get BWVONE-48011
dexp-jira search "assignee = currentUser() AND status = Open"

# Confluence
dexp-confluence search "deployment guide"
dexp-confluence spaces
dexp-confluence get <PAGE_ID> --content

# Bitbucket  
dexp-review <PR_ID> <REPO> <PROJECT>
```

## Troubleshooting

### Command not found
```bash
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate
```

### Certificate errors
```bash
ls -la ~/.certs/sumeetg.{crt,key}
```

### "base_url" attribute error
Run the bug fix commands above.

## Documentation

- **Repository:** https://git.source.akamai.com/projects/DEXP/repos/dexp-ai-tools
- **Internal Confluence:** Search for "DEXP AI Tools" in Collaborate
- **Jira Project:** DEXTOOLS
- **Team:** dl-provision-devops@akamai.com
