# Quick Start - address-pr-comments

**TL;DR**: 5-minute setup for experienced developers.

## Prerequisites

✅ Akamai employee with git.source.akamai.com access  
✅ Engineering certificates at `~/.certs/`  
✅ Python 3.10+  
✅ Git with SSH access configured

## 1. Install DEXP AI Tools (2 min)

```bash
cd ~/EAA
git clone ssh://git.source.akamai.com:7999/dexp/dexp-ai-tools.git
cd dexp-ai-tools
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Configure**: Create `.env` file:
```bash
cat > .env <<EOF
BITBUCKET_BASE_URL=https://api.git.source.akamai.com
BITBUCKET_CERT_PATH=~/.certs/$(whoami).crt
BITBUCKET_KEY_PATH=~/.certs/$(whoami).key
EOF
```

**Test**:
```bash
python -m dexp_ai_tools.cli.review 3870 mgmt-apps EAA
```

## 2. Install Skill (1 min)

```bash
cd ~/.claude
git clone ssh://git.source.akamai.com:7999/eaa/eaa-claude-skills.git skills
```

## 3. Verify Setup (1 min)

```bash
# Check DEXP tools work
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate
dexp-review --help

# Check skill is installed
ls ~/.claude/skills/address-pr-comments/skill.md

# Test certificate access
curl --cert ~/.certs/$(whoami).crt --key ~/.certs/$(whoami).key \
  https://api.git.source.akamai.com/rest/api/1.0/projects | jq .
```

## 4. Use the Skill (1 min)

In Claude Code or Claude.ai:

```
/address-pr-comments https://git.source.akamai.com/projects/EAA/repos/mgmt-apps/pull-requests/3870
```

## Directory Structure

```
~/
├── .certs/
│   ├── {username}.crt      # Your certificate
│   └── {username}.key      # Your private key
├── .claude/skills/         # Skills repository
│   └── address-pr-comments/
└── EAA/
    ├── dexp-ai-tools/      # DEXP tools
    │   ├── .venv/
    │   └── .env
    └── {your-repos}/       # Clone repos you work on
```

## Common Issues

**"dexp-review not found"**
```bash
cd ~/EAA/dexp-ai-tools && source .venv/bin/activate
```

**"Permission denied"**
- Check SSH keys: `ssh -T git@git.source.akamai.com`
- Check certificates: Replace `{username}` with your actual username

**"Repository not found"**
```bash
cd ~/EAA
git clone ssh://git.source.akamai.com:7999/eaa/{repo-name}.git
```

## Optional: Shell Aliases

Add to `~/.zshrc`:
```bash
export DEXP_PATH="$HOME/EAA/dexp-ai-tools"
alias dexp-activate="cd $DEXP_PATH && source .venv/bin/activate"
alias dexp-review="cd $DEXP_PATH && source .venv/bin/activate && python -m dexp_ai_tools.cli.review"
```

## What Next?

- Read full setup: `~/.claude/skills/address-pr-comments/SETUP.md`
- See examples: `~/.claude/skills/address-pr-comments/examples.md`
- Browse all skills: Open `~/.claude/skills/eaa-skills-index-enhanced.html` in browser

---

**Done!** Use `/address-pr-comments <PR_URL>` to auto-fix review comments.
