---
name: start-ticket
description: Pick a Jira ticket to work on, create a git branch for it, and transition it to In Progress. Branch format: vpratap/GC-{id}-{slug}. Use when starting work on a new ticket.
---

# Start Ticket Workflow

This skill fetches your actionable Jira tickets, lets you pick one, creates a git branch, and transitions the ticket to In Progress.

## Steps

### 1 — Fetch actionable tickets

Fetch tickets assigned to you in actionable statuses (Open, Ready for Dev, In Progress). Exclude: Done, Closed, Rejected, Cancelled, Completed / Merged to Master, Integrated to Master, Integrated to Feature Branch, In Review, Dispatch Review.

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/search/jql" \
  -d '{
    "jql": "project=GC AND assignee=currentUser() AND status in (\"Open\", \"Ready for Dev\", \"In Progress\") ORDER BY priority ASC, updated DESC",
    "maxResults": 20,
    "fields": ["summary","status","priority","issuetype"]
  }' | jq '[.issues[] | {key: .key, type: .fields.issuetype.name, summary: .fields.summary, status: .fields.status.name, priority: .fields.priority.name}]'
```

Display results as a numbered list so the user can pick one.

### 2 — User picks a ticket

Ask: "Which ticket do you want to work on?" — accept a number from the list or a ticket key directly (e.g. GC-159210).

### 3 — Generate branch name

Slugify the ticket summary:
- Lowercase the summary
- Remove all non-alphanumeric characters except spaces
- Replace spaces with hyphens
- Take the first 5 words maximum
- Truncate to keep the branch name under 60 chars total

Format: `vpratap/GC-{ticket_id}-{slug}`

Examples:
- "Add validation behind Endpoint Reconnaissance Defense feature flag" → `vpratap/GC-159210-add-validation-behind-endpoint-recon`
- "Active directories are not shown when creating IdP based user groups" → `vpratap/GC-159628-active-directories-not-shown-creating`
- "Feature Flag: Endpoints Reconnaissance Defense Essential Policy" → `vpratap/GC-157850-feature-flag-endpoints-recon-defense`

### 4 — Fetch latest master and create branch

```bash
git fetch origin
git checkout -b vpratap/GC-{ticket_id}-{slug} origin/master
```

Show the user the branch name before running and confirm it was created successfully.

### 5 — Transition ticket to In Progress

The transition path depends on the current status:

**From Open:**
Step 1 — transition to Ready for Dev (id: 381):
```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-XXXXX/transitions" \
  -d '{"transition": {"id": "381"}}'
```
Step 2 — transition to In Progress (id: 181):
```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-XXXXX/transitions" \
  -d '{"transition": {"id": "181"}}'
```

**From Ready for Dev:**
Transition directly to In Progress (id: 181) — same curl as Step 2 above.

**From In Progress:**
Already in the right state — skip transition.

**Note:** Transition IDs 381 (Ready for Dev) and 181 (In Progress) are known stable for the GC project. If they fail, fall back to listing available transitions:
```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-XXXXX/transitions" \
  | jq '.transitions[] | {id: .id, name: .name}'
```

## Summary output

After completing all steps, show:
```
Branch created: vpratap/GC-{id}-{slug}
Ticket: https://guardicore.atlassian.net/browse/GC-{id} → In Progress
```
