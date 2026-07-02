# Connector Service Troubleshooting Guide

When debugging specific connector services, apply these known solutions:

## Bootstrap & Registration Issues (`connector-bootstrapper`)
* **Symptom:** Connector won't activate.
* **Check:** Verify the registration code inside `/opt/ztcore/config/registration_code.json`.
* **Action:** Validate certificate paths and ensure EPMS connectivity.

## Configuration Sync Issues (`zt-config`)
* **Symptom:** Token expiration or stale config.
* **Check:** Review `/mnt/ztcore-ramfs/` for temporary token files.
* **Action:** Verify `zt-config` is running and the certificate rotation events (watched via `inotify` by `zt-telegraf`) have not failed.

## Upgrade Failures (`connector-upgrader`)
* **Symptom:** Connector rolls back after an update.
* **Check:** Check the SHA256 hash validation of the downloaded `docker-compose` files.
* **Action:** Verify the 24-hour moratorium period hasn't been triggered and that disk space is sufficient.

## Data Path & DNS Issues (`zt-nginx`, `connector-dns-bridge`)
* **Symptom:** Traffic failing to route internally.
* **Check:** Verify the Unix Domain Socket (UDS) permissions for `connector-dns-bridge` at `/tmp/zt-dnsbridge-uds`.
* **Action:** Review the `zt-nginx` health check endpoints for log buffer management.
