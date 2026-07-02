# SaaSv2 Setup — Prerequisites & Cluster Connection

---

## Prerequisites

```bash
# uv (Python runtime manager)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.13

# DevSpace — use 6.3.15 or 6.3.18+; versions 6.3.16 and 6.3.17 have broken file sync
brew install devspace
devspace --version
```

Also requires Teleport (`tsh`) access.

---

## Connecting to a Cluster

### Step 1 — Log in to Teleport

```bash
tsh login --proxy=teleport.saas.guardicore.com:443 teleport.saas.guardicore.com
```

Optional — write kubectl config to a separate file instead of modifying your global `~/.kube/config`:

```bash
export KUBECONFIG=${HOME}/teleport-kubeconfig.yaml
```

### Step 2 — Select the Kubernetes cluster

```bash
tsh kube login saas-qa-lke-3   # use your cluster name from devportal
```

### Step 3 — Set the namespace on the context

```bash
kubectl config set-context --current --namespace=customer-21568175
```

Cluster name and namespace come from devportal: open your realm → **Show** on `kube-deployment` → look for `name` (cluster) and namespace values.

### Step 4 — Verify connection

```bash
kubectl get pods
```

---

## Finding Cluster & Namespace (devportal)

1. Open the dev-portal realms page and select your realm
2. Click **Show** on the `kube-deployment` resource
3. Find `name` → that's the cluster (e.g. `saas-qa-lke-13`)
4. Find the namespace value (e.g. `customer-83702604`)
