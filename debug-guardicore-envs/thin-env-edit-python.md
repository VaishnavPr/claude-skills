# Editing Python Files on Thin Envs

Use this when you need to add log statements or patch code directly on the remote machine.

## Working Directory

All Guardicore Python source lives under:
```
/var/lib/guardicore/
```

So a local path like `aggregator/services/controller/plugins/agent_upgrade_plugin.py` maps to:
```
/var/lib/guardicore/aggregator/services/controller/plugins/agent_upgrade_plugin.py
```

## Key Facts

- The remote machine only has **compiled `.pyc` files** — no `.py` source files exist by default.
- You must create the `.py` file yourself, write the full content into it, compile it, then restart the service.
- The `.py` file takes precedence over the `.pyc` once compiled.

## Workflow

### 1. Read the current source (from local repo)

Read the local file to get the current content before making changes:
```bash
cat /Users/vpratap/Documents/guardicore/<file-path>
```

### 2. Create the file on the remote

```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "touch /var/lib/guardicore/<file-path>"
```

### 3. Write the modified content via heredoc

Pipe the full file content (with your log statements added) directly into the remote file:
```bash
cat << 'REMOTE_EOF' | sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "cat > /var/lib/guardicore/<file-path>"
<full file content with added log statements>
REMOTE_EOF
```

### 4. Compile the file

```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "cd /var/lib/guardicore && py-compile-d <file-path>"
```

Expected output: `Compiling '<file-path>'...`

### 5. Restart the relevant service

```bash
# Restart controller server (after editing controller plugins)
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "monicore-ctrl restart gc-controller-server"
```

### 6. Verify the service came back up

```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "sleep 8 && monicore-ctrl status gc-controller-server"
```

Expected: `{'gc-controller-server': RUNNING}`

### 7. Tail the log to confirm clean startup

```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "tail -20 /var/log/guardicore/aggregator.controllerserver.log"
```

## Service → Log File Mapping

| Service | Log file |
|---------|----------|
| `gc-controller-server` | `aggregator.controllerserver.log` |
| `gc-guest-installer` | `aggregator.guestinstaller.log` |
| `gc-detection-agents-server` | `aggregator.detectionagentsserver.log` |
| `gc-enforcement-server` | `aggregator.enforcementserver.log` |

## Example: Adding Logs to agent_upgrade_plugin.py on env 71

```bash
# 1. Touch to create the .py file
sshpass -p 'tisctmt1' ssh thin-71-agg "touch /var/lib/guardicore/aggregator/services/controller/plugins/agent_upgrade_plugin.py"

# 2. Write modified content
cat << 'REMOTE_EOF' | sshpass -p 'tisctmt1' ssh thin-71-agg "cat > /var/lib/guardicore/aggregator/services/controller/plugins/agent_upgrade_plugin.py"
<full file content>
REMOTE_EOF

# 3. Compile
sshpass -p 'tisctmt1' ssh thin-71-agg "cd /var/lib/guardicore && py-compile-d aggregator/services/controller/plugins/agent_upgrade_plugin.py"

# 4. Restart
sshpass -p 'tisctmt1' ssh thin-71-agg "monicore-ctrl restart gc-controller-server"

# 5. Verify
sshpass -p 'tisctmt1' ssh thin-71-agg "sleep 8 && monicore-ctrl status gc-controller-server"
```

## Notes

- Always compile after writing — Python won't pick up `.py` changes without recompiling `.pyc`
- `monicore-ctrl restart <service>` restarts just that service, not the whole aggregator
- The service briefly shows `UNKNOWN` during restart — wait ~8 seconds before checking status
- After the restart, the new log lines will appear immediately on the next relevant event (e.g., next upgrade trigger)
