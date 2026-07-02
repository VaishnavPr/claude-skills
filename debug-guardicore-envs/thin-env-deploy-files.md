# Deploying Files to Thin Envs

Use this when you need to copy scripts, configs, or patched source files from the local machine to a thin env.

## Core Command (scp + sshpass)

```bash
sshpass -p 'tisctmt1' scp \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o IdentitiesOnly=yes \
  -P <PORT> \
  <local-path> \
  root@<NUMBER>.thin.env:<remote-path>
```

The same SSH flags apply as for `ssh` — without them you'll get host key prompts or publickey failures.

### Examples

```bash
# Deploy a shell script to the aggregator on env 179
sshpass -p 'tisctmt1' scp \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o IdentitiesOnly=yes \
  -P 231 \
  /Users/vpratap/Documents/guardicore/aggregator/services/mitigation/scripts/agent/gc_to_gpa.sh \
  root@179.thin.env:/var/lib/guardicore/aggregator/services/mitigation/scripts/agent/gc_to_gpa.sh

# Deploy to management (port 222)
sshpass -p 'tisctmt1' scp \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o IdentitiesOnly=yes \
  -P 222 \
  /path/to/local/file \
  root@<NUMBER>.thin.env:/remote/path/file
```

## Path Mapping: Local → Remote

| File type | Local path prefix | Remote path prefix |
|-----------|------------------|--------------------|
| Python source | `/Users/vpratap/Documents/guardicore/` | `/var/lib/guardicore/` |
| Shell scripts (agent) | `/Users/vpratap/Documents/guardicore/aggregator/services/mitigation/scripts/agent/` | `/var/lib/guardicore/aggregator/services/mitigation/scripts/agent/` |
| Config templates | anywhere | target path as needed |

## Deploying Shell Scripts (e.g. gc_to_gpa.sh)

Shell scripts are served as Jinja2 templates — the file at `/var/lib/guardicore/...` is the **template** that gets rendered per-agent at runtime. Deploying the `.sh` file to that path is all that's needed; no compilation or service restart required (the template is read fresh each time a script is served).

```bash
# 1. Copy the file
sshpass -p 'tisctmt1' scp \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o IdentitiesOnly=yes \
  -P 231 \
  /Users/vpratap/Documents/guardicore/aggregator/services/mitigation/scripts/agent/gc_to_gpa.sh \
  root@<NUMBER>.thin.env:/var/lib/guardicore/aggregator/services/mitigation/scripts/agent/gc_to_gpa.sh

# 2. Verify the file landed correctly (check a key line)
sshpass -p 'tisctmt1' ssh \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o IdentitiesOnly=yes \
  root@<NUMBER>.thin.env -p 231 \
  "grep 'GC_PASSWORD' /var/lib/guardicore/aggregator/services/mitigation/scripts/agent/gc_to_gpa.sh"
```

## Deploying Python Files

After deploying a Python file, you must compile it — see [thin-env-edit-python.md](thin-env-edit-python.md) for the full workflow including compilation and service restart.

## Tip: If Host Key Has Changed

If you get "REMOTE HOST IDENTIFICATION HAS CHANGED", clear the cached key first:
```bash
ssh-keygen -R "[<NUMBER>.thin.env]:<PORT>"
```
Then retry the scp command. Using `UserKnownHostsFile=/dev/null` avoids this entirely for one-off commands.
