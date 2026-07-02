# EAA Authgate Debugging Playbook

All commands below use this variable pattern. Substitute accordingly:

- `<NS>` = cluster name / k8s namespace (e.g. `dpop-eks-sqa-dm`)
- `<KC>` = kubeconfig path (e.g. `/home/ubuntu/.kube/DPOP-EKS-SQA-DM-kubeconfig.yaml`)
- `<GW_NS>` = authgate namespace (e.g. `stage.eaa.linode.authgate`)
- `<IP>` = jump host IP (e.g. `18.215.92.49`)

Base command prefix (prepend to all kubectl calls):
```
/usr/local/bin/gwsh --namespace <GW_NS> -G cloud.authgate.akamai.com admin@<IP> "sudo kubectl --kubeconfig <KC>"
```

---

## 1. General Cluster Health

### All pods status
```bash
sudo kubectl --kubeconfig <KC> get pods -n <NS> -o wide
```

### Recent events (warnings first)
```bash
sudo kubectl --kubeconfig <KC> get events -n <NS> --sort-by='.lastTimestamp' | tail -30
```

### Node status
```bash
sudo kubectl --kubeconfig <KC> get nodes -o wide
```

---

## 2. Redis Sentinel

### Pod status
```bash
sudo kubectl --kubeconfig <KC> get pods -n <NS> -l app.kubernetes.io/name=redis
```

### Check which node is master
```bash
sudo kubectl --kubeconfig <KC> exec -n <NS> <NS>-redis-node-0 -c sentinel -- redis-cli -p 26379 sentinel masters
```

### Count TILT events across all 3 sentinels
```bash
sudo kubectl --kubeconfig <KC> logs <NS>-redis-node-0 -c sentinel -n <NS> 2>&1 | grep -ic 'tilt'
sudo kubectl --kubeconfig <KC> logs <NS>-redis-node-1 -c sentinel -n <NS> 2>&1 | grep -ic 'tilt'
sudo kubectl --kubeconfig <KC> logs <NS>-redis-node-2 -c sentinel -n <NS> 2>&1 | grep -ic 'tilt'
```

### Tail sentinel logs for TILT / errors in real time
```bash
sudo kubectl --kubeconfig <KC> logs -f <NS>-redis-node-0 -c sentinel -n <NS> 2>&1 | grep -iE 'tilt|waitpid|error|warn|fail'
```

### Get sentinel container image currently running
```bash
sudo kubectl --kubeconfig <KC> get statefulset <NS>-redis-node -n <NS> \
  -o jsonpath='{range .spec.template.spec.containers[*]}{.name}{"\t"}{.image}{"\n"}{end}'
```

### Describe a specific redis pod (for ImagePullBackOff, CrashLoop etc.)
```bash
sudo kubectl --kubeconfig <KC> describe pod <NS>-redis-node-2 -n <NS> | tail -40
```

### Check StatefulSet rollout history
```bash
sudo kubectl --kubeconfig <KC> rollout history statefulset/<NS>-redis-node -n <NS>
```

### Rollback StatefulSet to previous revision
```bash
sudo kubectl --kubeconfig <KC> rollout undo statefulset/<NS>-redis-node -n <NS>
```

### Apply dnsConfig patch (ndots:1 — reduces sentinel TILT from waitpid race)
```bash
sudo kubectl --kubeconfig <KC> patch statefulset <NS>-redis-node -n <NS> --type=strategic \
  -p '{"spec":{"template":{"spec":{"dnsConfig":{"options":[{"name":"ndots","value":"1"},{"name":"timeout","value":"1"},{"name":"attempts","value":"2"}]}}}}}'
```

### Widen probes (TILT mitigation — buys 100s kill window while TILT self-heals in 30s)
```bash
sudo kubectl --kubeconfig <KC> patch statefulset <NS>-redis-node -n <NS> --type=strategic -p \
  '{"spec":{"template":{"spec":{"containers":[{"name":"sentinel","livenessProbe":{"timeoutSeconds":10,"failureThreshold":10},"readinessProbe":{"timeoutSeconds":10,"failureThreshold":10}}]}}}}'
```

### Force delete a stuck pod (ImagePullBackOff / Terminating)
```bash
sudo kubectl --kubeconfig <KC> delete pod <NS>-redis-node-2 -n <NS> --grace-period=0 --force
```

### Watch rollout progress
```bash
sudo kubectl --kubeconfig <KC> rollout status statefulset/<NS>-redis-node -n <NS> --timeout=300s
```

### Verify dnsConfig is applied to pods
```bash
sudo kubectl --kubeconfig <KC> get pod <NS>-redis-node-0 -n <NS> \
  -o jsonpath='{.spec.dnsConfig}'
```

---

## 3. Redis TILT Root Cause Reference

The TILT is triggered by a **waitpid() orphan PID race** in Redis 8.x sentinel:

- Sentinel forks child processes for async DNS resolution (`resolve-hostnames yes`)
- When a child exits before its PID is registered in sentinel's tracking queue, SIGCHLD fires
- `waitpid() returned a pid we can't find in our scripts execution queue` → TILT entered
- TILT self-heals in ~30 seconds but fires every 30–100s continuously in steady state
- **Fix**: `ndots:1` dnsConfig makes FQDNs resolve as absolute queries (no search domain retries), DNS children complete faster and exit cleanly — eliminating the race
- **CVE-2025-49844**: Affects redis data container (Lua use-after-free RCE). Fixed in 7.2.11+, 7.4.6+, 8.0.4+, 8.2.2+. Does NOT affect sentinel container (sentinel mode has no EVAL/Lua).

---

## 4. General Pod Debugging

### Logs for any pod/container
```bash
sudo kubectl --kubeconfig <KC> logs <pod-name> -c <container-name> -n <NS> --tail=100
```

### Exec into a container
```bash
sudo kubectl --kubeconfig <KC> exec -it <pod-name> -c <container-name> -n <NS> -- /bin/bash
```

### Describe pod (events, image, resource limits, probe config)
```bash
sudo kubectl --kubeconfig <KC> describe pod <pod-name> -n <NS>
```

### Get all StatefulSets and their images
```bash
sudo kubectl --kubeconfig <KC> get statefulsets -n <NS> \
  -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{range .spec.template.spec.containers[*]}  {.name}: {.image}{"\n"}{end}{end}'
```

---

## 5. Patch a StatefulSet Image

```bash
sudo kubectl --kubeconfig <KC> set image statefulset/<NS>-redis-node \
  redis=<new-redis-image> \
  sentinel=<new-sentinel-image> \
  -n <NS>
```

> **Before running**: confirm the new image tag exists in the registry. The EKS cluster cannot reach `docker.io` — images must be in `registry-eaa.linode.akamai-zt.com/eaa-images/`.

---

## 6. Node Issues

### List nodes with taints and conditions
```bash
sudo kubectl --kubeconfig <KC> get nodes -o custom-columns='NAME:.metadata.name,STATUS:.status.conditions[-1].type,TAINTS:.spec.taints'
```

### Cordon a node (stop new pods scheduling)
```bash
sudo kubectl --kubeconfig <KC> cordon <node-name>
```

### Uncordon a node
```bash
sudo kubectl --kubeconfig <KC> uncordon <node-name>
```
