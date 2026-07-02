# Setup Guide for address-pr-comments Skill

Complete setup instructions for new developers to use the `address-pr-comments` skill with DEXP AI Tools.

## Prerequisites Checklist

Before using this skill, ensure you have:

- [ ] Akamai employee access to git.source.akamai.com
- [ ] Engineering certificates for mTLS authentication
- [ ] Python 3.10+ installed
- [ ] Git configured with SSH access to Bitbucket
- [ ] Claude Code or Claude.ai account
- [ ] Access to EAA repositories (for testing)

## Step 1: Install DEXP AI Tools

### 1.1 Clone the Repository

```bash
cd ~/EAA
git clone ssh://git.source.akamai.com:7999/dexp/dexp-ai-tools.git
cd dexp-ai-tools
```

### 1.2 Create Python Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 1.3 Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 1.4 Verify Installation

```bash
# Should show version and help
python -m dexp_ai_tools.cli.review --help
```

Expected output:
```
usage: dexp-review [-h] [--policy POLICY] [--post-summary TEXT]
                   [--post-issues FILE] [--verbose]
                   pr_id repo project
```

## Step 2: Configure Akamai Certificates

### 2.1 Obtain Engineering Certificates

If you don't have certificates yet:

1. Go to https://certificates.akamai.com
2. Request a new certificate (or download existing)
3. Save as:
   - `~/.certs/sumeetg.crt` (your username)
   - `~/.certs/sumeetg.key` (your username)

### 2.2 Set Correct Permissions

```bash
mkdir -p ~/.certs
chmod 700 ~/.certs
chmod 600 ~/.certs/*.crt ~/.certs/*.key
```

### 2.3 Test Certificate Access

```bash
curl --cert ~/.certs/sumeetg.crt --key ~/.certs/sumeetg.key \
  https://api.git.source.akamai.com/rest/api/1.0/projects
```

Should return JSON with project list (not an authentication error).

## Step 3: Configure DEXP AI Tools

### 3.1 Create Configuration File

Create `~/EAA/dexp-ai-tools/.env`:

```bash
# Bitbucket API Configuration
BITBUCKET_BASE_URL=https://api.git.source.akamai.com
BITBUCKET_CERT_PATH=~/.certs/sumeetg.crt
BITBUCKET_KEY_PATH=~/.certs/sumeetg.key

# Optional: Logging
LOG_LEVEL=INFO
```

**Important**: Replace `sumeetg` with your actual Akamai username!

### 3.2 Verify Configuration

```bash
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate

# Test with a public PR (replace with real PR number)
python -m dexp_ai_tools.cli.review 3870 mgmt-apps EAA
```

If successful, you should see PR details and changed files.

## Step 4: Install the address-pr-comments Skill

### 4.1 Option A: Via Git (Recommended)

```bash
# Clone the skills repository
cd ~/.claude
git clone ssh://git.source.akamai.com:7999/eaa/eaa-claude-skills.git skills

# Or if already cloned, pull latest
cd ~/.claude/skills
git pull origin main
```

### 4.2 Option B: Manual Installation

```bash
# Create skills directory
mkdir -p ~/.claude/skills/address-pr-comments

# Copy skill files
cp /path/to/address-pr-comments/* ~/.claude/skills/address-pr-comments/
```

### 4.3 Verify Skill Installation

Check that these files exist:
```bash
ls -la ~/.claude/skills/address-pr-comments/
```

Should show:
```
skill.md
skill.agent.md
examples.md
SETUP.md (this file)
```

## Step 5: Configure Git Access

### 5.1 Set Up SSH Keys

If not already done:

```bash
# Generate SSH key (if needed)
ssh-keygen -t ed25519 -C "your.email@akamai.com"

# Add to SSH agent
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519

# Copy public key
cat ~/.ssh/id_ed25519.pub
```

### 5.2 Add SSH Key to Bitbucket

1. Go to https://git.source.akamai.com
2. Click your profile → Manage Account → SSH Keys
3. Add your public key

### 5.3 Test SSH Access

```bash
ssh -T git@git.source.akamai.com
```

Expected: "You can use git over ssh"

### 5.4 Clone Required Repositories

Clone any repositories you'll be working with:

```bash
cd ~/EAA
git clone ssh://git.source.akamai.com:7999/eaa/mgmt-apps.git
# Add other repos as needed
```

## Step 6: Configure Claude Code (Optional)

### 6.1 Install Claude Code CLI

Follow instructions at https://claude.ai/code

### 6.2 Link Skills Directory

Claude Code automatically loads skills from:
- `~/.claude/skills/` (global)
- `./.claude/skills/` (project-specific)

The skill should be auto-detected once installed in Step 4.

### 6.3 Verify Skill is Loaded

Start Claude Code and check:
```bash
claude
```

In the conversation, type:
```
/help
```

Look for `address-pr-comments` in the skills list.

## Step 7: Test the Setup

### 7.1 Basic Test

Try the skill on a test PR:

```bash
# In Claude Code or Claude.ai
/address-pr-comments https://git.source.akamai.com/projects/EAA/repos/mgmt-apps/pull-requests/3870
```

### 7.2 Expected Workflow

The skill should:
1. ✅ Parse the PR URL
2. ✅ Fetch PR details using dexp-review
3. ✅ Extract review comments
4. ✅ Show you what it will fix
5. ✅ Make code changes
6. ✅ Commit to the source branch
7. ✅ Push to update the PR

### 7.3 Troubleshooting

If it fails, check:

**Error: "dexp-review command not found"**
```bash
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate
which python
# Should show: ~/EAA/dexp-ai-tools/.venv/bin/python
```

**Error: "Permission denied (publickey)"**
- Check SSH keys are added to Bitbucket
- Verify SSH agent has your key: `ssh-add -l`

**Error: "Repository not found"**
```bash
# Clone the repository first
cd ~/EAA
git clone ssh://git.source.akamai.com:7999/eaa/<repo-name>.git
```

**Error: "Certificate validation failed"**
- Check certificate paths in `.env`
- Ensure certificates are not expired
- Test with curl command from Step 2.3

## Directory Structure

After setup, your directory structure should look like:

```
~/
├── .certs/
│   ├── sumeetg.crt          # Your Akamai certificate
│   └── sumeetg.key          # Your private key
├── .claude/
│   └── skills/
│       └── address-pr-comments/
│           ├── skill.md
│           ├── skill.agent.md
│           ├── examples.md
│           └── SETUP.md
└── EAA/
    ├── dexp-ai-tools/       # DEXP AI Tools
    │   ├── .venv/
    │   ├── .env             # Configuration
    │   └── src/
    └── mgmt-apps/           # EAA repositories
        └── (other repos)
```

## Environment Variables Reference

Add these to your `~/.zshrc` or `~/.bashrc` for convenience:

```bash
# DEXP AI Tools
export DEXP_TOOLS_PATH="$HOME/EAA/dexp-ai-tools"
alias dexp-activate="source $DEXP_TOOLS_PATH/.venv/bin/activate"

# Quick access to common commands
alias dexp-review="cd $DEXP_TOOLS_PATH && source .venv/bin/activate && python -m dexp_ai_tools.cli.review"

# Akamai certificates
export AKAMAI_CERT_PATH="$HOME/.certs/sumeetg.crt"
export AKAMAI_KEY_PATH="$HOME/.certs/sumeetg.key"
```

Apply changes:
```bash
source ~/.zshrc  # or ~/.bashrc
```

## Quick Start Commands

Once everything is set up:

```bash
# Activate DEXP tools
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate

# Review a PR
dexp-review 3870 mgmt-apps EAA

# Or use the skill in Claude Code
claude
# Then: /address-pr-comments <PR_URL>
```

## Common Issues

### Issue: "Module not found: dexp_ai_tools"

**Solution**:
```bash
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate
pip install -e .  # Install in editable mode
```

### Issue: "Branch is protected"

**Solution**: This is expected for some branches. The skill will:
1. Create a new branch with your fixes
2. Suggest creating a separate PR

### Issue: "No comments found"

**Possible reasons**:
- PR has no review comments yet
- Comments are in a different format
- PR number is incorrect

**Debug**:
```bash
# Fetch PR activities directly
curl --cert ~/.certs/sumeetg.crt --key ~/.certs/sumeetg.key \
  "https://api.git.source.akamai.com/rest/api/1.0/projects/EAA/repos/mgmt-apps/pull-requests/3870/activities" \
  | jq '.values[] | select(.action == "COMMENTED")'
```

### Issue: "Skill not found"

**Solution**:
```bash
# Verify skill directory exists
ls -la ~/.claude/skills/address-pr-comments/

# Check skill is properly formatted
head -20 ~/.claude/skills/address-pr-comments/skill.md
```

Should show frontmatter with `name: address-pr-comments`

## Advanced Configuration

### Using with Multiple Akamai Accounts

If you have multiple certificates:

```bash
# In dexp-ai-tools/.env
BITBUCKET_CERT_PATH=~/.certs/work.crt
BITBUCKET_KEY_PATH=~/.certs/work.key
```

### Custom Python Version

```bash
# Use specific Python version
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Running in Docker (Optional)

For isolated environment:

```bash
# Build container with all dependencies
docker build -t dexp-tools ~/EAA/dexp-ai-tools

# Run with mounted certificates
docker run -v ~/.certs:/certs dexp-tools dexp-review 3870 mgmt-apps EAA
```

## Getting Help

### Resources

- **Skill Documentation**: `~/.claude/skills/address-pr-comments/skill.md`
- **Examples**: `~/.claude/skills/address-pr-comments/examples.md`
- **DEXP Tools**: `~/EAA/dexp-ai-tools/README.md`
- **Skills Repository**: https://git.source.akamai.com/projects/EAA/repos/eaa-claude-skills

### Support Channels

- **Slack**: #eaa-claude-ai (for skill questions)
- **GitHub Issues**: https://git.source.akamai.com/projects/EAA/repos/eaa-claude-skills/issues
- **Email**: eaa-devex@akamai.com

### Verification Checklist

Before reporting issues, verify:

- [ ] Python virtual environment is activated
- [ ] Certificates are valid and accessible
- [ ] SSH keys are added to Bitbucket
- [ ] Repository is cloned locally
- [ ] DEXP tools can fetch PR data
- [ ] Skill files exist in ~/.claude/skills/
- [ ] You have write access to the PR source branch

## Next Steps

Once setup is complete:

1. **Try the skill** on a test PR
2. **Read examples** in `examples.md`
3. **Customize filters** (e.g., "only security issues")
4. **Integrate into workflow** (use after code review)
5. **Share with team** (point them to this guide)

## Updates

To update to the latest version:

```bash
# Update DEXP tools
cd ~/EAA/dexp-ai-tools
git pull origin main
source .venv/bin/activate
pip install -r requirements.txt --upgrade

# Update skills
cd ~/.claude/skills
git pull origin main
```

---

**Setup complete!** 🎉

You're now ready to use `/address-pr-comments` to automatically fix PR review comments!
