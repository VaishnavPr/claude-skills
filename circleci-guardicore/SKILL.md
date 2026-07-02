---
name: circleci-guardicore
description: Check CircleCI pipeline status for Guardicore PRs — find failures, view failed job logs, diagnose why the gateway failed. Use when the user asks about CircleCI, CI status, pipeline failures, or why their PR is failing.
---

# CircleCI — Guardicore

Project: `gh/guardicore/guardicore`
Token file: `~/.config/gc-circleci.env` (contains `CIRCLECI_TOKEN`)
API base: `https://circleci.com/api/v2` (v1.1 for job step output)

Always source credentials first:
```bash
source ~/.config/gc-circleci.env
```

---

## Find pipelines for my PRs

```bash
source ~/.config/gc-circleci.env

# My recent pipelines (triggered by me)
curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v2/project/github/guardicore/guardicore/pipeline/mine?limit=10" \
  | python3 -m json.tool
```

Each pipeline item has:
- `id` — pipeline UUID
- `number` — pipeline number
- `vcs.branch` — branch name
- `vcs.review_id` — PR number
- `vcs.review_url` — GitHub PR URL
- `state` — `created` | `errored` | `setup-pending`

---

## Find pipelines for a specific PR number

```bash
source ~/.config/gc-circleci.env
PR_NUMBER=67141

# Get all my pipelines and filter by PR number
curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v2/project/github/guardicore/guardicore/pipeline/mine?limit=20" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for p in data['items']:
    if str(p.get('vcs', {}).get('review_id', '')) == '${PR_NUMBER}':
        print('Pipeline:', p['number'], '| ID:', p['id'])
        print('  Branch:', p['vcs'].get('branch'))
        print('  Commit:', p['vcs'].get('commit', {}).get('subject'))
        print('  State:', p['state'])
"
```

---

## Check workflow status for a pipeline

```bash
source ~/.config/gc-circleci.env
PIPELINE_ID="<pipeline-uuid>"

curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v2/pipeline/${PIPELINE_ID}/workflow" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for w in data['items']:
    icon = '✓' if w['status'] == 'success' else ('✗' if w['status'] == 'failed' else '…')
    print(f\"{icon} [{w['status']:12}] {w['name']} (id: {w['id']})\")
"
```

Statuses: `success`, `failed`, `running`, `on_hold`, `canceled`, `failing`

---

## List all failed workflows quickly

```bash
source ~/.config/gc-circleci.env
PIPELINE_ID="<pipeline-uuid>"

curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v2/pipeline/${PIPELINE_ID}/workflow" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
failed = [w for w in data['items'] if w['status'] in ('failed', 'failing', 'error')]
if not failed:
    print('No failed workflows!')
for w in failed:
    print(f\"FAILED: {w['name']} | workflow_id: {w['id']}\")
"
```

---

## List jobs in a workflow (find failed jobs)

```bash
source ~/.config/gc-circleci.env
WORKFLOW_ID="<workflow-uuid>"

curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v2/workflow/${WORKFLOW_ID}/job" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for j in data['items']:
    icon = '✓' if j['status'] == 'success' else ('✗' if j['status'] in ('failed','infrastructure_fail') else '…')
    num = j.get('job_number', 'N/A')
    print(f\"{icon} [{j['status']:20}] #{num} {j['name']}\")
"
```

---

## Get failed job step output (why did it fail?)

Uses the v1.1 API which provides step-level output.

```bash
source ~/.config/gc-circleci.env
JOB_NUMBER=<number>   # from job listing above

# List all steps and highlight failed ones
curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v1.1/project/github/guardicore/guardicore/${JOB_NUMBER}" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
steps = data.get('steps', [])
for s in steps:
    for a in s.get('actions', []):
        if a.get('status') == 'failed':
            print(f\"FAILED STEP: {s['name']}\")
            print(f\"  exit_code: {a.get('exit_code')}\")
            print(f\"  output_url: {a.get('output_url')}\")
"
```

### Fetch the actual log output for a failed step

```bash
source ~/.config/gc-circleci.env
OUTPUT_URL="<output_url from above>"

# CircleCI output URLs are pre-signed S3 URLs — no token needed
curl -s "$OUTPUT_URL" | python3 -c "
import json, sys
msgs = json.load(sys.stdin)
for m in msgs:
    print(m.get('message', ''))
" | tail -100
```

---

## Full diagnosis workflow: PR number → failure reason

Run this to go from PR number to failure logs in one shot:

```bash
source ~/.config/gc-circleci.env
PR_NUMBER=<your-pr-number>

# Step 1: find latest pipeline for this PR
PIPELINE=$(curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v2/project/github/guardicore/guardicore/pipeline/mine?limit=20" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for p in data['items']:
    if str(p.get('vcs', {}).get('review_id', '')) == '${PR_NUMBER}':
        print(p['id'])
        break
")
echo "Pipeline: $PIPELINE"

# Step 2: find failed workflows
FAILED_WORKFLOWS=$(curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
  "https://circleci.com/api/v2/pipeline/${PIPELINE}/workflow" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for w in data['items']:
    if w['status'] in ('failed', 'failing', 'error'):
        print(w['id'], w['name'])
")
echo "Failed workflows:"
echo "$FAILED_WORKFLOWS"

# Step 3: for each failed workflow, find failed jobs
while IFS=' ' read -r WF_ID WF_NAME; do
  echo ""
  echo "=== Workflow: $WF_NAME ==="
  curl -s -H "Circle-Token: $CIRCLECI_TOKEN" \
    "https://circleci.com/api/v2/workflow/${WF_ID}/job" \
    | python3 -c "
import json, sys
data = json.load(sys.stdin)
for j in data['items']:
    if j['status'] in ('failed', 'infrastructure_fail'):
        print(f\"  FAILED JOB: {j['name']} | job_number: {j.get('job_number')}\")
"
done <<< "$FAILED_WORKFLOWS"
```

After finding a failed job number, fetch its output with the step output commands above.

---

## CircleCI web UI links

```
# Pipeline
https://app.circleci.com/pipelines/github/guardicore/guardicore/<pipeline_number>

# Workflow
https://app.circleci.com/pipelines/github/guardicore/guardicore/<pipeline_number>/workflows/<workflow_id>

# Job
https://app.circleci.com/pipelines/github/guardicore/guardicore/<pipeline_number>/workflows/<workflow_id>/jobs/<job_number>
```

---

## Common failure patterns in this repo

- **"Check JIRA Ticket ID In Commit"** — commit message missing a `GC-XXXXX` prefix
- **"Run Python Code Linter"** — flake8/pylint errors; check the step output for file:line details
- **"Management UTs"** — unit test failures; step output will show pytest output
- **"Sanity Continuation Workflow"** — broad sanity checks; check individual failed jobs within
- **"Build Management gc-service"** — Docker build or integration test failure
