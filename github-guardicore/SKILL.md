---
name: github-guardicore
description: Interact with the Guardicore GitHub repo (guardicore/guardicore) — list/view/create/merge PRs, review, check CI status, manage branches. Use when the user asks about PRs, reviews, merges, branches, or anything GitHub-related.
---

# GitHub — Guardicore

Repo: `guardicore/guardicore`
Token + config: `~/.config/gh/hosts.yml` (already configured, `gh` is ready to use)
Token file: `~/.config/gc-github.env`

All commands use the `gh` CLI. No need to source credentials — `gh` reads from `~/.config/gh/hosts.yml` automatically.
Always use `-R guardicore/guardicore` unless already inside the repo directory.

---

## List PRs

```bash
# Open PRs (default)
gh pr list -R guardicore/guardicore

# With filters
gh pr list -R guardicore/guardicore --state open --limit 20
gh pr list -R guardicore/guardicore --state closed --limit 20
gh pr list -R guardicore/guardicore --state draft
gh pr list -R guardicore/guardicore --author VaishnavPr
gh pr list -R guardicore/guardicore --assignee VaishnavPr
gh pr list -R guardicore/guardicore --label "bug"
gh pr list -R guardicore/guardicore --search "GC-151595"
gh pr list -R guardicore/guardicore --base master
```

---

## View a PR

```bash
# Summary
gh pr view 67934 -R guardicore/guardicore

# Full diff
gh pr diff 67934 -R guardicore/guardicore

# Just the status/checks
gh pr checks 67934 -R guardicore/guardicore

# Comments and review threads
gh pr view 67934 -R guardicore/guardicore --comments
```

---

## Create a PR

```bash
gh pr create -R guardicore/guardicore \
  --title "GC-XXXXX: description" \
  --body "$(cat <<'EOF'
## Summary
- bullet point

## Test plan
- [ ] tested locally

🤖 Generated with Claude Code
EOF
)" \
  --base master \
  --head <branch-name>

# Create as draft
gh pr create -R guardicore/guardicore --draft --title "..." --body "..." --base master

# Assign reviewer
gh pr create -R guardicore/guardicore --title "..." --body "..." --reviewer <github-username>
```

---

## Update a PR

```bash
# Edit title or body
gh pr edit 67934 -R guardicore/guardicore --title "new title"
gh pr edit 67934 -R guardicore/guardicore --body "new body"

# Add/remove reviewers
gh pr edit 67934 -R guardicore/guardicore --add-reviewer <username>
gh pr edit 67934 -R guardicore/guardicore --remove-reviewer <username>

# Add label
gh pr edit 67934 -R guardicore/guardicore --add-label "bug"

# Mark ready for review (undraft)
gh pr ready 67934 -R guardicore/guardicore
```

---

## Review a PR

```bash
# Approve
gh pr review 67934 -R guardicore/guardicore --approve

# Request changes
gh pr review 67934 -R guardicore/guardicore --request-changes --body "Please fix X"

# Comment (without approving/blocking)
gh pr review 67934 -R guardicore/guardicore --comment --body "Looks good, minor nit..."
```

---

## Merge a PR

```bash
# Merge commit (default)
gh pr merge 67934 -R guardicore/guardicore --merge

# Squash merge
gh pr merge 67934 -R guardicore/guardicore --squash

# Rebase merge
gh pr merge 67934 -R guardicore/guardicore --rebase

# Auto-merge once checks pass
gh pr merge 67934 -R guardicore/guardicore --auto --squash

# Delete branch after merge
gh pr merge 67934 -R guardicore/guardicore --squash --delete-branch
```

---

## Check CI Status

```bash
# All checks on a PR
gh pr checks 67934 -R guardicore/guardicore

# Watch checks live until they complete
gh pr checks 67934 -R guardicore/guardicore --watch

# List recent workflow runs
gh run list -R guardicore/guardicore --limit 10

# View a specific run's logs
gh run view <run-id> -R guardicore/guardicore
gh run view <run-id> -R guardicore/guardicore --log

# Re-run failed jobs
gh run rerun <run-id> -R guardicore/guardicore --failed
```

---

## Branches

```bash
# List branches (via API — gh has no native branch list command)
gh api repos/guardicore/guardicore/branches --paginate | jq '.[].name'

# Delete a remote branch
gh api -X DELETE repos/guardicore/guardicore/git/refs/heads/<branch-name>

# Check if branch exists
gh api repos/guardicore/guardicore/branches/<branch-name> 2>&1 | jq '.name // "not found"'
```

---

## Comments

```bash
# Add a comment to a PR
gh pr comment 67934 -R guardicore/guardicore --body "Comment text here"

# Edit a comment (requires comment ID from API)
gh api -X PATCH repos/guardicore/guardicore/issues/comments/<comment-id> \
  -f body="updated comment"
```

---

## Close / Reopen

```bash
gh pr close 67934 -R guardicore/guardicore
gh pr reopen 67934 -R guardicore/guardicore
```

---

## Search PRs / Issues

```bash
# Full-text search across PRs
gh pr list -R guardicore/guardicore --search "GC-151595 in:title"
gh pr list -R guardicore/guardicore --search "author:VaishnavPr is:open"
gh pr list -R guardicore/guardicore --search "review-requested:VaishnavPr"

# Raw GitHub API search
gh api "search/issues?q=repo:guardicore/guardicore+is:pr+GC-151595" \
  | jq '.items[] | {number: .number, title: .title, state: .state, url: .html_url}'
```

---

## My PRs (quick views)

```bash
# My open PRs
gh pr list -R guardicore/guardicore --author VaishnavPr --state open

# PRs waiting for my review
gh pr list -R guardicore/guardicore --search "review-requested:VaishnavPr is:open"

# PRs I've reviewed
gh pr list -R guardicore/guardicore --search "reviewed-by:VaishnavPr is:open"
```

---

## Tips

- PR numbers are stable — prefer them over branch names in commands
- `gh pr view` without a number uses the current branch's PR if run inside the repo
- `gh` output can be formatted with `--json <fields> --jq <filter>` for scripting:
  ```bash
  gh pr list -R guardicore/guardicore --json number,title,state,author \
    --jq '.[] | "\(.number)\t\(.state)\t\(.author.login)\t\(.title)"'
  ```
- For operations not covered by `gh`, drop down to `gh api <path>` which handles auth automatically
