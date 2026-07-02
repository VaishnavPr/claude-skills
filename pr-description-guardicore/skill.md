---
name: pr-description-guardicore
description: Generate a concise PR description for the guardicore/guardicore repo. Run git diff master to understand the changes, fetch any referenced Jira tickets, then output a short markdown description in the required format.
---

# PR Description — Guardicore

Generate a concise PR description by:
1. Running `git diff master --stat` and `git log master..HEAD --oneline` to understand scope
2. Fetching any Jira tickets mentioned in commit messages or provided by the user (use the `jira-guardicore` skill)
3. Outputting the description **in a markdown code block** so the user can copy-paste it directly

## Output Format

```
## 🔗 Related Jira Tickets
- [GC-XXXXX](https://guardicore.atlassian.net/browse/GC-XXXXX) — one-line summary

## 📝 PR Purpose
2-3 sentences max. What problem does this solve and why.

## 🔍 Key Changes / Implementation Details
- **Area**: what changed and why it matters
- **Area**: what changed and why it matters
```

## Rules

- Jira URLs must always use `https://guardicore.atlassian.net/browse/GC-XXXXX` — never `track.akamai.com`
- Keep it short — reviewers skim. No long paragraphs.
- Skip the Key Changes section entirely if the changes are self-explanatory from the purpose
- Group changes by area (Backend / Legacy UI / Angular v3 / Tests) when there are multiple layers touched
- Do not list every file changed — focus on the *what* and *why*, not the *what files*
- Output the final description inside a single markdown code block so the user can copy it
