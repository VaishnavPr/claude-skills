---
name: jira-guardicore
description: Interact with the Guardicore Jira instance (guardicore.atlassian.net) — search issues, create/update tickets, add comments, transition status, link issues, and bulk operations.
---

# Jira — Guardicore

Instance: `https://guardicore.atlassian.net`
Main project key: `GC` (issues look like `GC-151595`)
Jira URL format to show users: `guardicore.atlassian.net` — always display issue URLs as `https://guardicore.atlassian.net/browse/GC-XXXXX`

## Credentials

Stored at `~/.config/gc-jira.env`. Source before running any command:

```bash
source ~/.config/gc-jira.env
```

All curl examples below assume these vars are set: `$JIRA_BASE_URL`, `$JIRA_EMAIL`, `$JIRA_TOKEN`.

The `-s` flag suppresses curl progress output. Pipe to `| jq .` for readable output.

---

## Search / Query

### JQL search

The old `/rest/api/3/search` GET endpoint is removed. Use POST to `/rest/api/3/search/jql`:

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/search/jql" \
  -d '{
    "jql": "project=GC AND assignee=currentUser() ORDER BY updated DESC",
    "maxResults": 50,
    "fields": ["summary","status","assignee","priority","updated"]
  }' | jq '.issues[] | {key: .key, summary: .fields.summary, status: .fields.status.name}'
```

Common JQL patterns:
```
project=GC AND assignee=currentUser() AND status != Done
project=GC AND sprint in openSprints()
project=GC AND fixVersion="<version>"
project=GC AND labels="<label>"
project=GC AND text ~ "search term"
issueKey in (GC-100, GC-200, GC-300)
```

### Get a single issue

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-12345" \
  | jq '{key: .key, summary: .fields.summary, status: .fields.status.name, assignee: .fields.assignee.displayName, description: .fields.description}'
```

---

## Create Issue

**IMPORTANT — always do this before creating any issue:**
1. Ask the user for each required field one by one — do NOT infer, guess, or copy from existing tickets
2. Only ask about required fields — never ask about optional ones (priority, labels, fix version, etc.)
3. Required fields for GC issues: `summary`, `issuetype`, `parent`, `assignee`, `squad`
4. Once all confirmed, create in a single API call — no retries

Known required field IDs for GC project:
- Squad: `customfield_12572` — ask user which squad; known value: EAA-Portal = `{"id": "15358"}`
- Parent: ask user every time — e.g. "What should the parent ticket be?"

---

Jira Cloud uses **Atlassian Document Format (ADF)** for description/comment bodies.

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/issue" \
  -d '{
    "fields": {
      "project": {"key": "GC"},
      "summary": "Issue summary here",
      "issuetype": {"name": "Bug"},
      "priority": {"name": "Medium"},
      "description": {
        "type": "doc",
        "version": 1,
        "content": [
          {
            "type": "paragraph",
            "content": [{"type": "text", "text": "Description text here"}]
          }
        ]
      }
    }
  }' | jq '{key: .key, url: ("https://track.akamai.com/browse/" + .key)}'
```

Common `issuetype` values: `Bug`, `Story`, `Task`, `Sub-task`, `Epic`
Common `priority` values: `Highest`, `High`, `Medium`, `Low`, `Lowest`

---

## Update Issue

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X PUT \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-12345" \
  -d '{
    "fields": {
      "summary": "Updated summary",
      "priority": {"name": "High"}
    }
  }'
```

---

## Add Comment

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-12345/comment" \
  -d '{
    "body": {
      "type": "doc",
      "version": 1,
      "content": [
        {
          "type": "paragraph",
          "content": [{"type": "text", "text": "Comment text here"}]
        }
      ]
    }
  }' | jq '{id: .id, created: .created}'
```

---

## Transition Issue (change status)

**Important:** Transitions in this Jira project almost always require additional fields — you cannot just pass `{"transition": {"id": "..."}}` and expect it to work. Always follow all 3 steps below.

### Step 1 — List available transitions

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-12345/transitions" \
  | jq '.transitions[] | {id: .id, name: .name}'
```

### Step 2 — Inspect required fields for the target transition

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-12345/transitions?expand=transitions.fields" \
  | jq '.transitions[] | select(.name == "<transition-name>") | .fields | to_entries[] | {
      key: .key,
      name: .value.name,
      required: .value.required,
      allowedValues: [.value.allowedValues[]? | (.value // .name // .id)]
    }'
```

Note: `required: false` in field metadata does not mean the field is optional — workflow validators can still enforce it. If a transition fails, read the `errorMessages` carefully.

**Known required fields for "In Review" transitions (GC project):**

| Field | Key | Format | Known values |
|-------|-----|--------|--------------|
| Affects versions | `versions` | `[{"id": "<version-id>"}]` | Look up via `/rest/api/3/project/GC/versions` |
| Target Versions | `customfield_12080` | `[{"id": "<version-id>"}]` | Same version list |
| Release Notes Required | `customfield_12085` | `{"value": "Yes"\|"No"}` | `Yes`, `No` |
| Type of Change | `customfield_13221` | `[{"value": "..."}]` | `Agent re-install`, `Agent Upgrade`, `Aggregator fix`, `AIP fix`, `Centra Management fix`, `CloudApp`, `Collector fix`, `Config Change (No code involved)`, `Database change (No code involved)`, `Deception fix`, `External code change (Non Centra/Non Guardicore Repo)`, `K8S`, `KO Upgrade`, `New KO` |
| Affected Repositories | `customfield_13220` | `[{"value": "..."}]` | `Centra repo (guardicore/guardicore)`, `Other repo`, `Fix with no code changes` |

**Look up a version ID by name:**

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/project/GC/versions" \
  | jq '.[] | select(.name | test("v53\\.7")) | {id: .id, name: .name}'
```

### Step 3 — Apply the transition with all required fields

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/issue/GC-12345/transitions" \
  -d '{
    "transition": {"id": "<id-from-step-1>"},
    "fields": {
      "versions": [{"id": "<version-id>"}],
      "customfield_12080": [{"id": "<version-id>"}],
      "customfield_12085": {"value": "No"},
      "customfield_13221": [{"value": "Centra Management fix"}],
      "customfield_13220": [{"value": "Centra repo (guardicore/guardicore)"}]
    }
  }'
```

An empty response body means success. Errors are returned as JSON with `errorMessages` and `errors` keys.

---

## Link Issues

### List available link types

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/issueLinkType" \
  | jq '.issueLinkTypes[] | {name: .name, inward: .inward, outward: .outward}'
```

Common link type names: `Blocks`, `Cloners`, `Duplicate`, `Relates`

### Create a link

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  -H "Content-Type: application/json" \
  -X POST \
  "$JIRA_BASE_URL/rest/api/3/issueLink" \
  -d '{
    "type": {"name": "Blocks"},
    "inwardIssue": {"key": "GC-12345"},
    "outwardIssue": {"key": "GC-67890"}
  }'
```

Semantics: `inwardIssue` **blocks** `outwardIssue` (GC-12345 blocks GC-67890).

---

## Bulk Operations

Jira doesn't have a native bulk-update REST endpoint. Use a shell loop:

### Bulk transition

```bash
source ~/.config/gc-jira.env
TRANSITION_ID="31"   # get from transitions endpoint
for key in GC-100 GC-101 GC-102; do
  echo "Transitioning $key..."
  curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Content-Type: application/json" \
    -X POST \
    "$JIRA_BASE_URL/rest/api/3/issue/$key/transitions" \
    -d "{\"transition\": {\"id\": \"$TRANSITION_ID\"}}"
done
```

### Bulk update a field from JQL results

```bash
source ~/.config/gc-jira.env
# Get keys matching a JQL query
KEYS=$(curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/search" \
  -G --data-urlencode 'jql=project=GC AND status=Open AND assignee is EMPTY' \
  --data-urlencode 'maxResults=100' \
  --data-urlencode 'fields=key' \
  | jq -r '.issues[].key')

for key in $KEYS; do
  echo "Updating $key..."
  curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Content-Type: application/json" \
    -X PUT \
    "$JIRA_BASE_URL/rest/api/3/issue/$key" \
    -d '{"fields": {"assignee": {"accountId": "<accountId>"}}}'
done
```

---

## Get a User's accountId

Needed for assigning issues:

```bash
source ~/.config/gc-jira.env
curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" \
  "$JIRA_BASE_URL/rest/api/3/user/search?query=<display-name-or-email>" \
  | jq '.[] | {accountId: .accountId, displayName: .displayName, email: .emailAddress}'
```

---

## Tips

- Always pipe to `| jq .` for readable output; add `| jq '.issues[0]'` etc. to drill down
- `maxResults` caps at 100 per page; use `startAt` to paginate: `&startAt=100&maxResults=100`
- ADF (Atlassian Document Format) is required for description/comment bodies in API v3 — plain strings are rejected
- To get your own `accountId`: `curl -s -u "$JIRA_EMAIL:$JIRA_TOKEN" "$JIRA_BASE_URL/rest/api/3/myself" | jq .accountId`
