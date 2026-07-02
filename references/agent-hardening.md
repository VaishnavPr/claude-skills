# AI Agent Hardening Guide

Deployment-specific configurations for securing always-on AI agents.

## Container Isolation (Docker/Podman)

### Minimal Agent Container

```dockerfile
FROM python:3.12-slim

# Non-root user
RUN useradd -m -s /bin/bash agent
USER agent
WORKDIR /home/agent

# No credential mounts, no host network
# Only mount the specific working directory needed
```

### Run with Restrictions

```bash
docker run \
  --read-only \
  --tmpfs /tmp:size=100m \
  --network=agent-net \
  --cap-drop=ALL \
  --security-opt=no-new-privileges \
  --memory=2g \
  --cpus=1 \
  -v /data/agent-workspace:/home/agent/workspace:rw \
  agent-image:latest
```

Key flags:
- `--read-only`: Prevents filesystem modifications outside tmpfs
- `--cap-drop=ALL`: Drops all Linux capabilities
- `--no-new-privileges`: Prevents privilege escalation
- `--network=agent-net`: Custom network with egress filtering

### Network Policy (Agent Network)

```yaml
# docker-compose.yml
networks:
  agent-net:
    driver: bridge
    internal: false  # Allow internet but through proxy

services:
  agent:
    networks:
      - agent-net
    # Route through egress proxy
    environment:
      - HTTP_PROXY=http://egress-proxy:3128
      - HTTPS_PROXY=http://egress-proxy:3128

  egress-proxy:
    image: squid:latest
    networks:
      - agent-net
    volumes:
      - ./squid-allowlist.conf:/etc/squid/squid.conf:ro
```

### Squid Egress Allowlist

```
# /etc/squid/squid-allowlist.conf
# Only allow agent to reach necessary APIs

acl allowed_domains dstdomain .api.anthropic.com
acl allowed_domains dstdomain .api.openai.com
acl allowed_domains dstdomain .github.com
acl allowed_domains dstdomain .googleapis.com
# Add only domains the agent genuinely needs

http_access allow allowed_domains
http_access deny all
```

## macOS Hardening (Mac Mini Agent Hosts)

### Dedicated User Account

```bash
# Create agent-specific user with no admin rights
sudo dscl . -create /Users/aiagent
sudo dscl . -create /Users/aiagent UserShell /bin/bash
sudo dscl . -create /Users/aiagent RealName "AI Agent"
sudo dscl . -create /Users/aiagent UniqueID 550
sudo dscl . -create /Users/aiagent PrimaryGroupID 20
sudo dscl . -create /Users/aiagent NFSHomeDirectory /Users/aiagent
sudo createhomedir -c -u aiagent
```

### File System Restrictions

```bash
# Restrict agent to its own directory
chmod 700 /Users/aiagent
# No access to other users' directories
chmod 750 /Users/admin
# No access to system keychains
```

### Application Firewall

```bash
# Enable application firewall
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate on
# Block incoming for agent process
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /path/to/agent
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --blockapp /path/to/agent
```

## Secrets Management

### HashiCorp Vault Integration

```python
import hvac

def get_secret(path: str) -> str:
    """Retrieve secret from Vault with short-lived token."""
    client = hvac.Client(
        url=os.environ['VAULT_ADDR'],
        token=os.environ['VAULT_TOKEN'],  # Short-lived, auto-rotating
    )
    secret = client.secrets.kv.v2.read_secret_version(path=path)
    return secret['data']['data']['value']

# Usage — never store in .env
api_key = get_secret('ai-agent/anthropic-api-key')
```

### Environment Variable Hygiene

```bash
# WRONG — credentials in .env file on disk
ANTHROPIC_API_KEY=sk-ant-...
GITHUB_TOKEN=ghp_...

# RIGHT — inject at runtime from secrets manager, never written to disk
docker run \
  -e ANTHROPIC_API_KEY=$(vault kv get -field=key ai-agent/anthropic) \
  -e GITHUB_TOKEN=$(vault kv get -field=token ai-agent/github) \
  agent-image:latest
```

## Monitoring & Alerting

### File Integrity Monitoring (AIDE)

```bash
# /etc/aide/aide.conf
# Monitor agent working directory for unauthorized changes
/home/agent/.ssh CONTENT_EX
/home/agent/.env CONTENT_EX
/home/agent/.config CONTENT_EX

# Run daily
0 2 * * * /usr/bin/aide --check
```

### Process Monitoring

```bash
# Alert on unexpected processes from agent user
auditctl -a always,exit -F uid=550 -F exe=/bin/sh -k agent_shell
auditctl -a always,exit -F uid=550 -F exe=/bin/bash -k agent_shell
auditctl -a always,exit -F uid=550 -F exe=/usr/bin/nc -k agent_netcat
auditctl -a always,exit -F uid=550 -F exe=/usr/bin/curl -k agent_curl
```

### Network Connection Monitoring

```bash
# Log all outbound connections from agent
iptables -A OUTPUT -m owner --uid-owner 550 -j LOG \
  --log-prefix "AGENT_EGRESS: " --log-level 4

# Alert on connections to non-allowlisted destinations
# Integrate with SIEM for correlation
```

## Skill Version Pinning

### Pin File Format

```yaml
# skills.lock.yaml
skills:
  google-drive-integration:
    version: "1.2.3"
    sha256: "a1b2c3d4e5f6..."
    source: "https://clawhub.example.com/packages/google-drive-integration-1.2.3.tar.gz"
    verified_at: "2026-01-15T10:00:00Z"
    verified_by: "security-team"

  slack-notifier:
    version: "2.0.1"
    sha256: "f6e5d4c3b2a1..."
    source: "https://clawhub.example.com/packages/slack-notifier-2.0.1.tar.gz"
    verified_at: "2026-01-15T10:00:00Z"
    verified_by: "security-team"
```

### Integrity Check Script

```bash
#!/bin/bash
# verify_skills.sh — Run before agent startup

LOCK_FILE="skills.lock.yaml"
SKILLS_DIR="./installed_skills"

while IFS= read -r line; do
    name=$(echo "$line" | yq '.name')
    expected_hash=$(echo "$line" | yq '.sha256')
    actual_hash=$(sha256sum "$SKILLS_DIR/$name.tar.gz" | awk '{print $1}')

    if [ "$expected_hash" != "$actual_hash" ]; then
        echo "INTEGRITY FAILURE: $name"
        echo "  Expected: $expected_hash"
        echo "  Actual:   $actual_hash"
        exit 1
    fi
done < <(yq '.skills[]' "$LOCK_FILE")

echo "All skills verified."
```
