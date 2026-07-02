# Authgate Connection Reference

## Known Environment Mappings

| Cluster Name | Authgate Namespace | Jump Host IP | Cloud |
|---|---|---|---|
| `dpop-eks-sqa-dm` | `stage.eaa.linode.authgate` | `18.215.92.49` | AWS EKS |

> Add rows here as new environments are confirmed. Ask the user for namespace and IP if not listed.

## Namespace Pattern

Authgate namespaces follow this pattern:

```
<env>.eaa.<cloud>.authgate
```

Examples:
- `stage.eaa.linode.authgate` — EAA stage/SQA environment
- Ask your team lead for prod namespace values before first use

## Kubeconfig Naming Convention

The kubeconfig file on the jump host is always at:

```
/home/ubuntu/.kube/<CLUSTER-NAME-UPPER>-kubeconfig.yaml
```

Derivation rule — take the cluster name, uppercase it, append `-kubeconfig.yaml`:

| Cluster name | Kubeconfig path |
|---|---|
| `dpop-eks-sqa-dm` | `/home/ubuntu/.kube/DPOP-EKS-SQA-DM-kubeconfig.yaml` |
| `dpop-eks-prod-dm` | `/home/ubuntu/.kube/DPOP-EKS-PROD-DM-kubeconfig.yaml` |
| `mpop-eks-prod-us` | `/home/ubuntu/.kube/MPOP-EKS-PROD-US-kubeconfig.yaml` |

## Kubernetes Namespace Convention

The Kubernetes namespace inside the cluster always equals the cluster name:

```
kubectl -n dpop-eks-sqa-dm ...
```

## Common StatefulSet / Workload Names

For any cluster named `<cluster>`, workloads follow this prefix pattern:

| Workload | Name |
|---|---|
| Redis Sentinel StatefulSet | `<cluster>-redis-node` |
| Cloud Proxy Deployment | `<cluster>-cloud-proxy` |
| Login Proxy Deployment | `<cluster>-login-proxy` |
| Orchestrator Deployment | `<cluster>-orch` |
| SNI LB (app) Deployment | `<cluster>-sni-lb-app` |
| SNI LB (login) Deployment | `<cluster>-sni-lb-login` |
| Orch Postgres StatefulSet | `<cluster>-orch-postgres` |
| Orch Redis StatefulSet | `<cluster>-orch-redis` |

## SSH Key

The jump host authenticates via SSH key through authgate. The key must be loaded in the local ssh-agent:

```bash
# Check loaded keys
ssh-add -l

# Load a key
ssh-add ~/.ssh/<your-key>
```

The `-i` flag on `gwsh` can be used to filter which key to use if multiple are loaded.

## gwsh Token Management

```bash
# Check existing tokens (and expiry)
/usr/local/bin/gwsh --tokens

# Acquire new MFA token (prompts for OTP interactively)
/usr/local/bin/gwsh --init

# Acquire new MFA token (non-interactive, OTP passed directly)
/usr/local/bin/gwsh --init --otp <one-time-password>

# Delete all saved auth material (use only if tokens are corrupt)
/usr/local/bin/gwsh --clean
```
