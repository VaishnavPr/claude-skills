# claude-skills

Claude Code skills for Guardicore development workflows.

## Installation

```bash
git clone https://github.com/VaishnavPr/claude-skills.git ~/.claude/skills
```

Then restart Claude Code.

## Skills

| Skill | Description |
|-------|-------------|
| `/circleci-guardicore` | Check CircleCI pipeline status, find failures, diagnose why a PR is failing |
| `/github-guardicore` | Manage PRs, reviews, branches in the guardicore/guardicore repo |
| `/jira-guardicore` | Search, create, update, and transition Jira tickets |
| `/jenkins-guardicore` | Check build status, view logs, trigger Jenkins jobs |
| `/devportal-guardicore` | Manage realms, deploy SaaS Centra, interact with devportal-cli |
| `/debug-guardicore-envs` | Connect to and debug thin envs (v1) and SaaSv2/v3 (Kubernetes) |
| `/start-ticket` | Pick a Jira ticket, create a git branch, transition it to In Progress |
| `/pr-description-guardicore` | Generate a concise PR description from the current diff |

## Usage

In any Claude Code session, invoke a skill by name:

```
/jira-guardicore
/github-guardicore
/start-ticket
```

Or just describe what you want and Claude will use the relevant skill automatically.
