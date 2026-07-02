# SaaSv2 / SaaSv3 Debugging with DevSpace

SaaSv2/v3 environments are Kubernetes clusters on Linode. Interaction is done via **DevSpace** (and plain `kubectl`).

For prerequisites and cluster connection steps, see: [saasv2-setup.md](saasv2-setup.md)

---

## What requires `devspace dev` and what doesn't

| Task | Needs `devspace dev`? |
|------|-----------------------|
| Check logs | No |
| Run mgmtctl / custom commands | No |
| Sync local code changes to pods | **Yes** |
| Remote debugging (PyCharm) | **Yes** |

For logs and management commands you only need to be connected to the cluster (Teleport + kubectl namespace set).

---

## Checking Logs

```bash
devspace logs -c rest-server -f
```

Replace `rest-server` with any service name. `-f` tails live.

---

## Running Management Commands (mgmtctl)

Executes inside the `script-server` pod. No `devspace dev` needed.

```bash
devspace run gc-mgmtctl <command> [args...]

# Examples:
devspace run gc-mgmtctl get_conf --group ai_labeling --option enabled
devspace run gc-mgmtctl set_conf --group <group> --option <option> --value <value>
```

Run `devspace run --help` to see all available commands.

**Config options vs Feature flags — important distinction:**

Some settings are **configuration options** (`set_conf`/`get_conf`) and others are **feature flags** (`set_ff`/`get_ff`). If `set_conf` returns "No such option", it's likely a feature flag.

```bash
# Check all feature flags
devspace run gc-mgmtctl get_feature_flags

# Get a specific feature flag
devspace run gc-mgmtctl get_ff --feature_flag_name <group>.<option>

# Set a feature flag
devspace run gc-mgmtctl set_ff --feature_flag_name <group>.<option> --value <true|false>

# Example — enable unified agents page
devspace run gc-mgmtctl set_ff --feature_flag_name agents.unified_agents_enabled --value true
```

---

## Syncing Local Code Changes (`devspace dev`)

### 1. Generate the DevSpace config

```bash
cd guardicore

# Default services (rest-server, orchestration-rpc-worker, machine-update-processor)
./devspace-config.py create

# Or specific services
./devspace-config.py create rest-server ko-cloud-service
```

This writes `devspace.yaml`. Run `./devspace-config.py create --help` for the full list of services and options — it's always up to date.

**Services with reserved port mappings:**

| Service | Port |
|---------|------|
| `rest-server` | 8442 |
| `script-rest-server` | 8442 |
| `script-server` | 42000 |
| `policy-manager` | 9999 |
| `agents-sdk` | 31002, 31001 |
| `time-server` | 8125 |

### 2. Point DevSpace at the correct context and namespace

```bash
devspace use context $(kubectl config current-context)
devspace use namespace customer-83702604
```

### 3. Start DevSpace

```bash
devspace dev
```

Syncs `./common` → `/var/lib/guardicore/common/` and `./management` → `/var/lib/guardicore/management/`. Files are recompiled and the container restarts on each upload.

After devspace starts, SSH config is updated so you can also use:

```bash
ssh rest-server.guardicore-devspace.devspace
devspace enter                        # interactive pod picker
devspace enter -l app=script-server   # target by label
```

---

## PyCharm Remote Debugging

Debugging is currently **PyCharm only**. Requires `devspace dev` to be running.

### 1. Generate config with debugger enabled

```bash
./devspace-config.py create rest-server orchestration-rpc-worker --debugger
```

Debug ports start at 6301 (one per service). PyCharm run configurations named `<service> (devspace-debug)` are auto-added to `.idea/workspace.xml`.

Options:
- `--debug-service <name>` — limit which services get debug ports (default: all selected)
- `--no-wait-for-debugger` — don't block service startup waiting for attach
- `--debugger-suspend` — suspend on first line after attach

### 2. Start debug servers in PyCharm

Click the debug button for each generated configuration. All servers must be running before the next step.

### 3. Start devspace

```bash
devspace dev
```

Wait for:

```
devspace started, run 'devspace run connect-debugger' to connect to the debugger
```

### 4. Connect the debugger

```bash
devspace run connect-debugger
```

Sets up reverse SSH tunnels from the pod to `localhost` for each debug port. Breakpoints now work.

### 5. Stopping

1. Stop all debug servers in PyCharm first
2. Then `CTRL+C` to stop `devspace dev`

---

## Port Forwarding (MongoDB / ClickHouse)

Opt-in via `-p` profile flags when starting devspace:

```bash
devspace dev -p port-forward-mongodb -p port-forward-clickhouse
```

Local ports are printed in stdout:

```
dev:clickhouse ports  Port forwarding started on: 8125 -> 8123, 9002 -> 9000
dev:mongodb ports     Port forwarding started on: 27019 -> 27017
```

Connect to MongoDB at `localhost:27019`, ClickHouse HTTP at `localhost:8125`, ClickHouse native at `localhost:9002`.

**Override local ports at config-generation time:**

```bash
./devspace-config.py create --port-forward mongodb tcp 27017 27017
```

**Get ClickHouse password:**

```bash
devspace enter -l app=script-server -- bash -c \
  "/usr/bin/python3 -c 'from management.global_infra.mgmt_facts.mgmt_fact_manager import get_management_fact_manager; from common.py.utils.config.oslo_config.cfg import OsloSecret; fact_manager = get_management_fact_manager(); clickhouse_password = OsloSecret.decode(fact_manager.clickhouse.password); print(\"Clickhouse password for guardicore user:\", clickhouse_password)'"
```

---

## Adding a New Service

Open `devspace-config.py` and add to the `SERVICES` dict:

```python
SERVICES = {
    ...,
    "my-new-service": {},                           # no ports
    "my-new-service-with-ports": {"ports": [1234]}, # with port
}
```

---

## Direct MongoDB Access (inside script-server pod)

Useful for manually deleting or inspecting documents that mgmtctl doesn't expose.

### Get credentials

MongoDB credentials live at `/etc/guardicore/guardicore_setup.conf` inside the pod:

```bash
POD=$(kubectl get pod -l app=script-server -o jsonpath='{.items[0].metadata.name}')
kubectl exec $POD -- python3 -c "
import json
with open('/etc/guardicore/guardicore_setup.conf') as f:
    conf = json.load(f)
print(conf['mongodb_user_passwords']['gc_mgmt'])
"
```

The MongoDB service DNS is always: `mongodb-headless.<namespace>.svc.cluster.local`

### Connect with mongosh

```bash
POD=$(kubectl get pod -l app=script-server -o jsonpath='{.items[0].metadata.name}')
MONGO_PASS=$(kubectl exec $POD -- python3 -c "import json; conf=json.load(open('/etc/guardicore/guardicore_setup.conf')); print(conf['mongodb_user_passwords']['gc_mgmt'])")
NAMESPACE=$(kubectl config view --minify -o jsonpath='{.contexts[0].context.namespace}')

kubectl exec $POD -- mongosh \
  "mongodb://gc_mgmt:${MONGO_PASS}@mongodb-headless.${NAMESPACE}.svc.cluster.local/guardicore?authSource=admin" \
  --quiet --eval "<your JS here>"
```

**Key gotcha**: use `authSource=admin`, not `authSource=guardicore` — authentication fails otherwise.

### Example — delete a document

```bash
kubectl exec $POD -- mongosh \
  "mongodb://gc_mgmt:${MONGO_PASS}@mongodb-headless.${NAMESPACE}.svc.cluster.local/guardicore?authSource=admin" \
  --quiet --eval "
var t = db.project_template.deleteMany({project_name: 'My Policy'});
var p = db.project.deleteMany({project_name: 'My Policy'});
print('Templates deleted: ' + t.deletedCount);
print('Projects deleted: ' + p.deletedCount);
"
```

### Troubleshooting devspace dev startup issues

**Port already in use (e.g. 8442):** a previous devspace process is still running.
```bash
lsof -i :8442          # find the PID
kill <PID>             # kill it, then retry devspace dev
```

**Pod not found / label mismatch on script-server:** the pod may be restarting. Wait for it:
```bash
kubectl wait --for=condition=Ready pod -l app=script-server --timeout=60s
```

**Overwrite existing devspace.yaml:**
```bash
./devspace-config.py create rest-server script-server --overwrite
```
