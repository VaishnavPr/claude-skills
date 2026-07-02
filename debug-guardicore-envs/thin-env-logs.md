# Thin Env Log Reference

All service logs live at `/var/log/guardicore/` on the remote machine.

## Key Log Files per Service

**Management** (connect via `thin-<N>-mgmt`):

| Log file | Contains |
|----------|----------|
| `agent-operations-rpc-worker.1.log` | Agent upgrade jobs, KO upgrade manager, RPC handling |

**Aggregator** (connect via `thin-<N>-agg`):

| Log file | Contains |
|----------|----------|
| `aggregator.controllerserver.log` | Agent connections, upgrade bundle callbacks, config updates |
| `aggregator.guestinstaller.log` | Agent installation/upgrade scripts served to agents |
| `aggregator.webserver.log` | HTTP requests received by the aggregator, including `report_upgrade` calls from agents reporting COMPLETED/FAILED |
| `aggregator.detectionagentsserver.log` | Detection agent metrics, FIM, IoT captures |
| `aggregator.agentconfig.log` | Per-agent configuration snapshots |
| `aggregator.enforcementserver.log` | Enforcement agent communication |
| `aggregator.clustermanager.log` | Cluster management events |

## Basic Commands

```bash
# List available log files
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "ls /var/log/guardicore/"

# Tail a specific log
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "tail -50 /var/log/guardicore/<service>.log"

# Search by keyword
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "grep 'keyword' /var/log/guardicore/<service>.log | tail -20"

# Search for errors
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "grep -i error /var/log/guardicore/<service>.log | tail -20"
```

## Log Rotation

Logs rotate with numbered suffixes (`.1.gz`, `.2.gz`, … `.10.gz`).

```bash
# Search a single rotated log
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "zgrep 'keyword' /var/log/guardicore/<service>.log.1.gz"

# Search ALL rotations at once
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "zgrep -h 'keyword' /var/log/guardicore/<service>.log.*.gz | head -30"

# Find which rotation covers a specific date (check first line of each)
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "for f in /var/log/guardicore/<service>.log.*.gz; do echo \"=== \$f ===\"; zcat \$f | head -1; done"

# Search across live log AND all rotations
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "zgrep -h 'keyword' /var/log/guardicore/<service>.log.*.gz; grep 'keyword' /var/log/guardicore/<service>.log"
```

**Retention**: ~10 rotations per log. `controllerserver` typically covers ~2 days back, `guestinstaller` ~5 days. Always check the oldest rotation's first line to confirm date coverage.

## Tracing Agent Upgrades (Management → Aggregator)

1. **Find the upgrade job ID on management**:
```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-mgmt "grep -E '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}' /var/log/guardicore/agent-operations-rpc-worker.1.log | grep -i upgrade | head -20"
```

2. **Check the final outcome of the job**:
```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-mgmt "grep '<JOB_ID>' /var/log/guardicore/agent-operations-rpc-worker.1.log | grep -iE 'DONE|FAILED|SUCCESS|gauge|enrich' | tail -10"
```

3. **Search the aggregator by job ID or agent ID**:
```bash
# By upgrade job ID
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-agg "grep '<JOB_ID>' /var/log/guardicore/aggregator.controllerserver.log | head -20"

# By agent UUID (more reliable — job ID may not appear in agg logs)
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-agg "grep '<AGENT_ID>' /var/log/guardicore/aggregator.controllerserver.log | grep -v 'buffer_available\|_poll_agent\|resource_limits\|RUNNING' | tail -20"
```

4. **Confirm final COMPLETED/FAILED status** (agent calls back via HTTP):
```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-agg "grep 'upgrade_status=COMPLETED\|upgrade_status=FAILED' /var/log/guardicore/aggregator.webserver.log | tail -5"
```

> The upgrade job ID may not appear directly in aggregator logs. Fall back to the agent UUID. The aggregator reports upgrade status back to management via the `aggregator_report_agent_upgrades` RPC call.

> For GC→GPA upgrades on macOS, the `controllerserver` log is very noisy with `UpdateStatus.RUNNING` / `buffer_available` lines during the pkg transfer. Filter those out to find meaningful events. See [thin-env-macos-agent.md](thin-env-macos-agent.md) for the full GC→GPA flow.
