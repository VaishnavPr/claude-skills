# macOS Agent Debugging on Thin Envs

This covers: finding the macOS agent on an aggregator, understanding the GC→GPA upgrade flow, paths/services on the Mac itself, and reading macOS-side logs.

---

## Finding the macOS Agent on an Aggregator

The aggregator controller server log records every agent connection with its UUID, version, and IP:

```bash
# Find the macOS agent UUID and its source IP
sshpass -p 'tisctmt1' ssh thin-<N>-agg \
  "grep 'macos' /var/log/guardicore/aggregator.controllerserver.log | grep 'new-agent\|agent_enter\|ControllerAgent' | tail -10"
```

The log format is:
```
<ControllerAgent macos_sequoia_15_1_1_apple_silicon_64bit <UUID> [<session>] version=5.x.x age=Xs source=<IP>:<port>|...>
```

The `source=<IP>` field is the macOS machine's IP — you'll need this to SSH into it.

---

## SSHing into the macOS Agent from Thin Env

macOS agents are typically VMs (Parallels or similar) accessible from within the thin env network. First, get the agent's IP from the aggregator log (see above), then:

```bash
# SSH into the macOS agent from the thin env's tester machine
sshpass -p 'tisctmt1' ssh thin-<N>-tester \
  "sshpass -p '<mac-password>' ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null root@<MAC-IP> '<command>'"
```

Or connect to the tester interactively and SSH from there:
```bash
sshpass -p 'tisctmt1' ssh thin-<N>-tester
# then: ssh root@<MAC-IP>
```

---

## macOS Agent Paths and Files

| Item | Path |
|------|------|
| GC/GPA install root | `/usr/local/guardicore/` |
| Config file | `/etc/default/guardicore` |
| TLS certificate | `/usr/local/guardicore/storage/tls/client.cert.pem` |
| Install date file | `/usr/local/guardicore/storage/install_date` |
| Launch daemon (GC) | `/Library/LaunchDaemons/com.guardicore.agent.macos.plist` |
| Launch agent (UI) | `/Library/LaunchAgents/com.guardicore.agent.macos.ui.plist` |
| gc-agent binary | `/usr/local/guardicore/usr/bin/gc-agent` |
| gc-config binary | `/usr/local/guardicore/usr/bin/gc-config` |
| GPA installer temp dir | `/tmp/GPAInstaller/` |
| GPA install cfg | `/tmp/GPAInstaller/gpa-install.cfg` |

## macOS Agent Log Files

| Log | Contents |
|-----|----------|
| `/tmp/gc-agent-installation.log` | GPA postinstall output (install steps, cert enrollment) |
| `/tmp/gpa_install.log` | `installer -pkg` stdout/stderr |
| `/tmp/gc_uninstall.log` | GC uninstall output |
| `/tmp/gc_to_gpa_upgrade.sh.log` | gc_to_gpa.sh script execution log (if redirected) |

```bash
# Check GPA install log for cert enrollment success/failure
cat /tmp/gc-agent-installation.log

# Check raw installer output
cat /tmp/gpa_install.log
```

---

## macOS Service Management

```bash
# Unload (stop) the GC/GPA agent daemon
launchctl unload /Library/LaunchDaemons/com.guardicore.agent.macos.plist

# Load (start) the daemon
launchctl load /Library/LaunchDaemons/com.guardicore.agent.macos.plist

# Unload UI agent (if present)
launchctl unload /Library/LaunchAgents/com.guardicore.agent.macos.ui.plist

# Check if agent process is running
pgrep -la gc-agent

# Restart via gc-agent command
/usr/local/guardicore/usr/bin/gc-agent restart

# Uninstall GC agent
/usr/local/guardicore/usr/bin/gc-agent uninstall
```

---

## GC → GPA Upgrade Flow

The upgrade is triggered from Centra (management). Here's the end-to-end flow:

1. **Management** creates an upgrade job and sends it via RPC to the aggregator.
2. **Aggregator controller server** receives the job for the target agent (found by UUID in `aggregator.controllerserver.log`).
3. **Aggregator** downloads the GPA `.pkg` from management's nginx repo, then streams it to the macOS agent over the agent channel (logged as `download for ... started/finished` in `controllerserver.log`).
4. **Aggregator guest installer** serves the `gc_to_gpa.sh` script to the agent (logged in `aggregator.guestinstaller.log`).
5. **gc_to_gpa.sh runs on the Mac**:
   - Reads config from `/etc/default/guardicore`
   - Writes `/tmp/GPAInstaller/gpa-install.cfg` with server address, password (unquoted), profile
   - Runs `gc-agent uninstall`
   - Runs `installer -pkg /tmp/GPAInstaller/GuardicorePlatformAgent.pkg -target /`
   - Reports `COMPLETED` or `FAILED` back to the aggregator via `gc-cert-client`
6. **GPA postinstall** (bundled inside the `.pkg`):
   - Detects clean install (`is_upgrade=0`) because `/etc/default/guardicore` is gone after GC uninstall
   - Reads `GC_PASSWORD` from `/tmp/GPAInstaller/gpa-install.cfg` via `parse_cfg`
   - Exports as `UI_UM_PASSWORD` and calls `gc-agent enroll-certificate`
   - Loads the launchd daemon
7. **GPA agent reconnects** to the aggregator with a fresh TLS certificate.

### Key aggregator log lines to watch

```bash
# Track package upload to the agent (RUNNING = still transferring)
sshpass -p 'tisctmt1' ssh thin-<N>-agg \
  "grep '<AGENT_UUID>' /var/log/guardicore/aggregator.controllerserver.log | grep 'buffer_available\|is upgrading' | tail -5"

# Confirm agent disconnected (GC uninstall) then reconnected (GPA enrolled)
sshpass -p 'tisctmt1' ssh thin-<N>-agg \
  "grep '<AGENT_UUID>' /var/log/guardicore/aggregator.controllerserver.log | grep 'agent_client_exit\|certificate is valid' | tail -5"

# Confirm COMPLETED reported back
sshpass -p 'tisctmt1' ssh thin-<N>-agg \
  "grep 'upgrade_status=COMPLETED\|upgrade_status=FAILED' /var/log/guardicore/aggregator.webserver.log | tail -5"
```

### Critical fix: GC_PASSWORD must be unquoted in gpa-install.cfg

The GPA postinstall uses `parse_cfg` to read `GC_PASSWORD` from the cfg file. `parse_cfg` does **not** strip quote characters — it only strips whitespace. So the cfg line must be written without quotes:

```bash
# CORRECT — parse_cfg returns: centra
GC_PASSWORD=centra

# WRONG — parse_cfg returns: "centra" (with literal quote chars) → auth fails with exit 13
GC_PASSWORD="centra"
```

This means `gc_to_gpa.sh`'s heredoc must use `GC_PASSWORD=${GC_PASSWORD}` (no surrounding quotes).

---

## GPA Package Location on the Aggregator

The GPA `.pkg` is stored on the aggregator before being pushed to the agent:

```bash
# Check if the package exists
sshpass -p 'tisctmt1' ssh thin-<N>-agg \
  "ls -lh /usr/local/guardicore/storage/GuardicorePlatformAgent.pkg"
```

It's fetched from management via the nginx repo tunnel at:
`http://127.0.0.1:18080/repo/agents/packages/default/GuardicorePlatformAgent.pkg`

---

## Checking Certificate Enrollment Success

If cert enrollment succeeded, the GPA reconnects with a new certificate. In the aggregator log:
```
machine_details_plugin._check_certificate_expiration_date: certificate is valid until <DATE>
```
A date ~2 years in the future means enrollment happened just now (fresh cert). If the date matches the *previous* cert's expiry, the agent reconnected with an old cert (enrollment failed).

To check the cert on the Mac directly:
```bash
openssl x509 -in /usr/local/guardicore/storage/tls/client.cert.pem -noout -dates
```
