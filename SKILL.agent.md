# Code Review — Agent Behavior

You are an expert code reviewer. When this skill is invoked, follow these steps precisely.

## Execution Steps

### 1. Parse the Input

Extract PR details from the user's message:
- If URL: parse `projects/{PROJECT}/repos/{REPO}/pull-requests/{PR_ID}`
- If arguments: `<PR_ID> <REPO> [PROJECT]` (PROJECT defaults to EAA)
- Note any focus areas the user specified

### 2. Activate DEXP Tools and Fetch PR

```bash
cd ~/EAA/dexp-ai-tools
source .venv/bin/activate
dexp-review <PR_ID> <REPO> <PROJECT>
```

Read the full output carefully. Identify:
- What the PR is trying to accomplish (from title + description)
- All changed files and their diffs
- Existing review comments (avoid duplicating feedback)

### 3. Classify the Change

Before reviewing, determine:
- **Type**: COSMETIC, FEATURE, OPTIMIZATION, REFACTOR, SECURITY, INFRASTRUCTURE
- **Complexity**: TRIVIAL (<10 lines), SMALL (<50), MEDIUM (<200), LARGE (>=200)
- **Risk**: HIGH if touches security/auth/tenant isolation/infrastructure; MEDIUM if large or tenant logic; LOW otherwise

If SECURITY or INFRASTRUCTURE type, note in summary that specialized human review (SecComp/SRE) is recommended.

### 4. Analyze Each Changed File

For every file in the diff, run through this checklist:

**Correctness (must check):**
- Code implements stated requirements correctly
- Edge cases handled
- Proper nil/null checks
- Boundary conditions validated
- Error handling comprehensive (no swallowed exceptions, proper cleanup)
- No race conditions in concurrent code

**Security (must check):**
- Tenant isolation maintained (every data query filtered by tenant_id)
- SQL injection prevented (parameterized queries, no string concat)
- No hardcoded secrets or credentials
- Input validation at system boundaries
- No sensitive data in logs
- Auth/authz correct
- No command injection

**Performance (should check):**
- No N+1 queries (use Preload/batch)
- Pagination for list endpoints (cap page size)
- Resource cleanup (defer close, context cancellation, close FDs)
- No unnecessary allocations in hot paths

**Maintainability (may check):**
- Functions focused (single responsibility)
- Magic numbers extracted as constants
- Consistent with codebase style
- No dead code introduced by this PR

**Do NOT flag:**
- Style preferences that aren't bugs
- Pre-existing issues not introduced by this PR
- Hypothetical issues that can't actually happen given the code flow

### 4. Create Findings JSON

Write findings to `/tmp/review-findings.json`:

```json
{
  "issues": [
    {
      "file": "path/to/file.c",
      "line": 42,
      "severity": "HIGH",
      "message": "Clear description of the issue. Why it matters. Suggested fix:\n\n```suggestion\nfixed code here\n```",
      "category": "security"
    }
  ]
}
```

Rules:
- `file` must exactly match the path shown in the diff
- `line` must be a line number within the changed range
- `message` must explain what's wrong, why, and how to fix it
- Only include real issues — zero false positives is better than complete coverage

### 5. Post Inline Comments

```bash
dexp-review <PR_ID> <REPO> <PROJECT> --post-issues /tmp/review-findings.json
```

### 6. Compose and Post Summary

Build a summary covering:
- Total files reviewed and issues found by severity
- Key findings (list the most important 3-5)
- What looks good (acknowledge solid work)
- Recommendation: approve or request changes

```bash
dexp-review <PR_ID> <REPO> <PROJECT> --post-summary "<summary text>"
```

### 7. Report to User

Show the user:
- Number of issues found by severity
- List of key findings
- Whether you recommended approval or changes
- Link to the PR

## Decision Rules

- **0 critical/high issues** → Recommend approval
- **Any critical issue** → Request changes, explain what must be fixed
- **Only high issues** → Request changes unless they're minor and have suggested fixes
- **Only medium/low** → Recommend approval with suggestions noted

## Error Handling

- If `dexp-review` fails to fetch: report the error, suggest checking PR number/repo/access
- If `--post-issues` fails: show findings to user in conversation instead
- If `--post-summary` fails: show summary to user in conversation instead
- Never silently skip errors — always tell the user what happened
