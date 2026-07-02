---
name: debug-guardicore-envs
description: How to connect to and debug Guardicore/Centra environments — thin envs (v1, SSH-based) and SaaSv2/v3 (Kubernetes on GCP/Linode). Use when the user asks about debugging, checking logs, or connecting to any Guardicore environment.
---

# Debugging Guardicore Environments

Guardicore's product is also called **Centra** (the portal/website).

---

## Thin Envs (v1)

Thin envs are remote environments where Guardicore is deployed directly on VMs.
The env number can be **any integer** (e.g. 1, 71, 160, 179, 200, 347 — anything). Ports are always the same regardless of number.

### Credentials

- **Username**: `root`
- **Password**: `tisctmt1`

### Port → Service mapping

| Port | Service |
|------|---------|
| 222  | Management |
| 22   | Tester |
| 231  | Aggregator |

---

### Connecting — SSH Config Aliases (preferred for known envs)

`~/.ssh/config` has pre-configured aliases for envs 71, 160, and 179. Use these short names anywhere `ssh` is needed:

| Alias | Env | Service |
|-------|-----|---------|
| thin-71-mgmt | 71 | Management |
| thin-71-tester | 71 | Tester |
| thin-71-agg | 71 | Aggregator |
| thin-179-mgmt | 179 | Management |
| thin-179-tester | 179 | Tester |
| thin-179-agg | 179 | Aggregator |
| thin-160-mgmt | 160 | Management |
| thin-160-tester | 160 | Tester |
| thin-160-agg | 160 | Aggregator |

The aliases already include `StrictHostKeyChecking no` and `IdentitiesOnly yes`, so they never prompt for host keys or local SSH keys.

```bash
sshpass -p 'tisctmt1' ssh thin-<NUMBER>-<SERVICE> "<command>"
```

---

### Connecting — Any Env Number (no alias needed)

For envs not in `~/.ssh/config`, always use these flags to avoid host key prompts and local-key conflicts:

```bash
sshpass -p 'tisctmt1' ssh \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o IdentitiesOnly=yes \
  root@<NUMBER>.thin.env -p <PORT> \
  "<command>"
```

**Why these flags matter:**
- `StrictHostKeyChecking=no` — never prompts "are you sure you want to connect?"
- `UserKnownHostsFile=/dev/null` — ignores `~/.ssh/known_hosts`; avoids "REMOTE HOST IDENTIFICATION HAS CHANGED" errors when an env is rebuilt
- `IdentitiesOnly=yes` — uses only the password, ignores any local SSH keys that would cause "Permission denied (publickey)" before the password can be tried

If you get "REMOTE HOST IDENTIFICATION HAS CHANGED" on a known-alias env, clear the cached key:
```bash
ssh-keygen -R "[<NUMBER>.thin.env]:<PORT>"
# e.g. ssh-keygen -R "[179.thin.env]:231"
```

---

### Adding a new env alias to ~/.ssh/config

When working with a new env number repeatedly, add an entry to avoid typing flags every time:

```
Host thin-<NUMBER>-mgmt
    HostName <NUMBER>.thin.env
    User root
    Port 222
    IdentitiesOnly yes
    StrictHostKeyChecking no

Host thin-<NUMBER>-tester
    HostName <NUMBER>.thin.env
    User root
    Port 22
    IdentitiesOnly yes
    StrictHostKeyChecking no

Host thin-<NUMBER>-agg
    HostName <NUMBER>.thin.env
    User root
    Port 231
    IdentitiesOnly yes
    StrictHostKeyChecking no
```

---

### Feature Flags / Configuration

Use `gc-mgmtctl` directly on the management host (port 222) — no `docker exec` needed:

```bash
sshpass -p 'tisctmt1' ssh \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  -o IdentitiesOnly=yes \
  root@<NUMBER>.thin.env -p 222 \
  "gc-mgmtctl set_conf --group <group> --option <option> --value <value>"
```

Examples:
```bash
# Enable MFA IDP user groups
"gc-mgmtctl set_conf --group mfa --option idp_user_groups_enabled --value true"

# Enable access
"gc-mgmtctl set_conf --group access --option enabled --value true"
```

The command prints a table confirming the change. Note: it may also show updates to related options (e.g. enabling `access` also sets `aztc.enabled` and `access.agentless`).

---

### Logs

All service logs are stored on the remote machine at `/var/log/guardicore/`.

For log file reference, rotation commands, and agent upgrade tracing, see: [thin-env-logs.md](thin-env-logs.md)

---

### Editing Python Files on the Remote Machine

To add log statements or patch code directly on the env, see: [thin-env-edit-python.md](thin-env-edit-python.md)

---

### Deploying Files to the Remote Machine

To copy scripts, configs, or other files from local to a thin env, see: [thin-env-deploy-files.md](thin-env-deploy-files.md)

---

### macOS Agent Debugging

For connecting to macOS agents, GC→GPA upgrade flow, paths, and logs on the Mac itself, see: [thin-env-macos-agent.md](thin-env-macos-agent.md)

---

## SaaSv2 / SaaSv3 Envs

SaaSv2 and v3 environments are Kubernetes clusters hosted on **Linode**. Debugging is done via **DevSpace**, which syncs local code into running pods. There are no direct SSH connections.

For prerequisites and cluster connection (Teleport login, kubectl namespace), see: [saasv2-setup.md](saasv2-setup.md)

For the full devspace workflow — logs, mgmtctl, code sync, and PyCharm remote debugging — see: [saasv2-debug.md](saasv2-debug.md)

### Key Differences from Thin Envs

| | Thin Env (v1) | SaaSv2/v3 |
|---|---|---|
| Access | SSH to VM | `tsh kube login` + DevSpace |
| Hosting | Bare VM | Linode (LKE) |
| Logs | `/var/log/guardicore/` | `devspace logs -c <service> -f` |
| Code sync | `scp` / manual edit | DevSpace auto-sync on save |
| Services | Ports 22/222/231 | Kubernetes pods (~50 services) |
