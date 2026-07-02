---
name: devportal-guardicore
description: Interact with the Guardicore Developers Portal via devportal-cli — manage realms (list, create, deploy, extend, terminate), legacy environments, users, resources, AI platforms, traffic presets, and view request history. Use when the user asks about devportal, realms, deploying SaaS Centra, or managing test environments.
---

# Guardicore Developers Portal CLI

CLI tool: `devportal-cli` (at `~/.local/bin/devportal-cli`)

Environments: `prod` (default), `dev`, `local`
Override with `--env dev` flag or `DEVPORTAL_CLI_ENVIRONMENT` env var.

Global flags available on every command:
- `--env TEXT` — target environment (prod/dev/local)
- `--service-account-key TEXT` — path to service account key (or `DEVPORTAL_CLI_SERVICE_ACCOUNT_KEY`)
- `--raw` — output raw JSON from API
- `-q` / `--quiet` — suppress diagnostic messages (auth, environment info)

---

## Deploy a new realm (full flow)

To create a new environment with SaaS Centra deployed on it:

```bash
# Step 1 — create a blank realm (gets a realm ID)
devportal-cli realms create

# Step 2 — deploy SaaS Centra to it
# Use --aggregator-cluster cloud:1 for a single standard Linode VM aggregator (the default)
devportal-cli realms request deploy-saas-centra <realm-id> \
  --git-ref master \
  --aggregator-cluster cloud:1 \
  --watch

# One-liner (pipe the ID directly)
REALM_ID=$(devportal-cli realms create --id-only 2>/dev/null)
devportal-cli realms request deploy-saas-centra "$REALM_ID" \
  --git-ref master \
  --aggregator-cluster cloud:1 \
  --watch
```

**Aggregator cluster format:** `cluster_id:num_aggregators`
- `cloud:1` — 1 Linode VM aggregator (standard default)
- `cloud:2` — 2 Linode VM aggregators
- num_aggregators must be 0, 1, or 2
- Do NOT try to list or look up cluster IDs — `cloud` is the correct value for standard VM aggregators

---

## Auth

```bash
devportal-cli auth status
devportal-cli auth login
devportal-cli auth login --env dev
devportal-cli auth refresh
devportal-cli auth test
devportal-cli auth logout
devportal-cli auth logout --all
devportal-cli auth decode-token <token>
```

---

## Config

```bash
devportal-cli config list
devportal-cli config get <key>
devportal-cli config set <key> <value>
devportal-cli config path
devportal-cli config reset
```

---

## Search

```bash
devportal-cli search query "my-realm-name"
devportal-cli search query "john.doe" --json
```

---

## Realms

### List & inspect

```bash
devportal-cli realms list
devportal-cli realms list --json
devportal-cli realms get <realm-id>
devportal-cli realms get <realm-id> --json
```

### Create

```bash
devportal-cli realms create
devportal-cli realms create --name "my-realm" --description "testing GC-12345"
devportal-cli realms create --id-only   # prints just the realm ID
```

### Lifecycle management

```bash
# Extend lease
devportal-cli realms manage extend-lease <realm-id> --weeks 1
devportal-cli realms manage extend-lease <realm-id> --weeks 2
devportal-cli realms manage extend-lease <realm-id> --days 3
devportal-cli realms manage extend-lease <realm-id> --expires 2026-06-15

# Transfer ownership
devportal-cli realms manage transfer <realm-id> --to user@example.com

# Terminate
devportal-cli realms manage terminate <realm-id>
devportal-cli realms manage terminate <realm-id> --yes
```

### Request actions

```bash
# Deploy SaaS Centra (new realm deployment)
devportal-cli realms request deploy-saas-centra <realm-id> \
  --git-ref master \
  --aggregator-cluster cloud:1 \
  --watch

# Deploy with auto-retry on failure
devportal-cli realms request deploy-saas-centra <realm-id> \
  --git-ref master \
  --aggregator-cluster cloud:1 \
  --watch --auto-retry --max-retries 3 --retry-delay 10

# Deploy with a separate aggregator git ref
devportal-cli realms request deploy-saas-centra <realm-id> \
  --git-ref master \
  --aggregator-git-ref v53.7.0 \
  --aggregator-cluster cloud:1 \
  --watch

# Skip branch readiness check (for WIP/non-standard branches)
devportal-cli realms request deploy-saas-centra <realm-id> \
  --git-ref my-wip-branch \
  --aggregator-cluster cloud:1 \
  --skip-branch-check \
  --watch

# Load test data
devportal-cli realms request load-test-data <realm-id>

# Install agents
devportal-cli realms request install-agents <realm-id>
devportal-cli realms request install-agents <realm-id> --watch

# Add component
devportal-cli realms request add-component <realm-id> --git-ref master
devportal-cli realms request add-component <realm-id> --git-ref master --watch

# AIP management
devportal-cli realms request onboard-aip <realm-id>
devportal-cli realms request offboard-aip <realm-id>
devportal-cli realms request update-aip <realm-id>

# Generate traffic
devportal-cli realms request generate-traffic <realm-id>

# Retry a failed action
devportal-cli realms request retry <request-id>
```

---

## Legacy Environments

```bash
devportal-cli legacy-envs list
devportal-cli legacy-envs get <env-id>
devportal-cli legacy-envs create
devportal-cli legacy-envs extend-lease <env-id> --weeks 1
devportal-cli legacy-envs transfer <env-id> --to user@example.com
devportal-cli legacy-envs terminate <env-id>
devportal-cli legacy-envs terminate <env-id> --yes
```

---

## Request History

```bash
devportal-cli requests list
devportal-cli requests list --json
```

---

## Users

```bash
devportal-cli users search "john.doe@example.com"
devportal-cli users search "John" --json
```

---

## Resources

```bash
devportal-cli resources list
```

---

## AI Platforms

```bash
devportal-cli aip list
devportal-cli aip get <aip-id>
```

---

## Traffic Presets

```bash
devportal-cli traffic-presets list
```

---

## External Images

```bash
devportal-cli external-images list
devportal-cli external-images get <image-id>
```

---

## Settings

```bash
devportal-cli settings notifications
```

---

## Tips

- `--json` on most commands gives pipe-friendly output; pipe to `| jq .` for pretty print
- `--id-only` on `create` prints just the realm ID — useful for scripting
- `--watch` blocks until the action completes; combine with `--auto-retry` for resilience
- `aggregator-configs` CLI command exists but the API endpoint returns 404 — ignore it
- `-q` / `--quiet` suppresses auth/environment info lines but also suppresses stdout on some commands — avoid it when piping JSON
