## Architecture Overview

### Service Communication Pattern

```
[MPOP Infrastructure]
    ↓ Management Plane
    ├── Django Management API (mgmtapps)
    ├── Celery Workers (async processing)
    ├── Agent Server (connector communication)
    ├── Titan (SCIM identity)
    ├── Darkseid (login/auth)
    └── RabbitMQ + Redis + PostgreSQL
    ↓ Control Messages
[DPOP Infrastructure] (Multiple instances)
    ├── Cloud Proxy (nginx + node agent)
    ├── Login Proxy (nginx + captcha)
    ├── SNI Load Balancer
    ├── CM31 (DNS load balancing)
    ├── Hubble (monitoring)
    └── Redis + PostgreSQL (local state)
    ↓ User Traffic
End Users & Applications
```

### Key Architectural Patterns

1. **Kubernetes-Native**: Both MPOP and DPOP deployed as Kubernetes workloads
2. **Infrastructure as Code**: Terraform for cluster provisioning and app deployment
3. **Helm Charts**: Umbrella charts with conditional sub-charts
4. **Multi-Platform**: Support for Linode LKE and AWS EKS
5. **Stateful Services**: PostgreSQL (RDS), Redis with Sentinel, RabbitMQ clusters
6. **Service Mesh**: Optional Linkerd for mTLS (MPOP)
7. **Observability**: Telegraf, Filebeat, Victoria Metrics, Elasticsearch
8. **Security**: Wiz scanning, certificate management, KMS integration

## Project-Specific Commands

### eaa-lke-dpop (DPOP Infrastructure)
**Location**: `eaa-lke-dpop/`
**Branch**: vc/25.03.01
**Language**: Terraform, Helm, Shell

```bash
# Build Docker images
cd build/
./build_all.sh

# Terraform Deployment (Full Stack)
cd tf/lke  # or tf/eks

# Initialize
terraform init

# Plan deployment
terraform plan -var-file ../../dpop-vars/terraform.tfvars

# Apply with software deployment
terraform apply \
  -var-file ../../dpop-vars/terraform.tfvars \
  -var "dpop_values_file=../../dpop-vars/dpop-values.yaml" \
  -var "dpop_secrets_file=../../dpop-vars/dpop-secrets.yaml" \
  -var "dpop_manifest_file=../../dpop-vars/dpop-manifest.yaml"

# Destroy infrastructure
terraform destroy -var-file ../../dpop-vars/terraform.tfvars

# Helm Direct Deployment (Existing Cluster)
cd deploy/

# Build dependencies
helm dependency update

# Install/Upgrade
helm upgrade --install dpop-release . \
  --namespace=dpop \
  --values ../dpop-vars/dpop-manifest.yaml \
  --values ../dpop-vars/dpop-values.yaml \
  --values ../dpop-vars/dpop-secrets.yaml \
  --timeout=900s

# Jenkins CI/CD
# Release Pipeline: Builds and publishes Helm charts
# PR Pipeline: Validates helm lint and package
```

**Key Details**:
- **Purpose**: Deploy DPOP for user traffic proxy and enforcement
- **Scale**: Many distributed instances across regions
- **Components**: Cloud Proxy, Login Proxy, SNI-LB, CM31, Hubble, Redis, Orchestration
- **Platforms**: Linode LKE (primary), AWS EKS (secondary)
- **Helm Chart**: Single umbrella chart (v2.1.0) with 16 conditional sub-charts
- **Base OS**: Ubuntu 22.04
- **Monitoring**: Telegraf, Filebeat, Victoria Metrics

**DPOP Components**:
1. **dpop-common** - Certificates and common configs
2. **cm31** - Component management and DNS load balancing
3. **redis** - Redis with Sentinel (master/replica replication)
4. **orch-redis** and **orch-postgres** - Orchestration data stores
5. **orch** - Orchestration service (dpopgateway + nodeagent)
6. **cloud-proxy** - Application proxy (nginx + node agent + hubble)
7. **login-proxy** - Login proxy (nginx + node agent + captcha)
8. **sni-lb** - SNI Load Balancer (app/login/dual modes)
9. **telegraf** - Metrics collection
10. **lke-cloud-firewall** - Linode firewall controller
11. **filebeat** - Log shipping to Logstash
12. **wiz-kubernetes-connector** - Security scanning

**Configuration Files**:
- `deploy/Chart.yaml` - Main Helm chart with dependencies
- `dpop-vars/terraform.tfvars` - Cluster specs (nodes, instance types, region)
- `dpop-vars/dpop-values.yaml` - App config, resources, replicas
- `dpop-vars/dpop-secrets.yaml` - Certificates, passwords, tokens
- `dpop-vars/dpop-manifest.yaml` - Container image digests (CI-generated)
- `Jenkinsfile` - CI/CD pipeline

**Terraform Modules**:
- `tf/lke/` - Linode Kubernetes Engine deployment
- `tf/eks/` - AWS Elastic Kubernetes Service deployment

### eaa-lke-mpop (MPOP Infrastructure)
**Location**: `eaa-lke-mpop/`
**Branch**: main
**Language**: Terraform, Helm, Shell

```bash
# Initialize submodules (KMI)
git submodule update --init --recursive

# Terraform Deployment
cd tf/aws

# Initialize
terraform init

# Create workspace
terraform workspace new mpop-beta

# Set kubeconfig
export KUBECONFIG="$HOME/.kube/$(terraform workspace show)_config"

# Plan deployment
terraform plan \
  -var-file ../env/mpop-beta-secrets.tfvars \
  -var-file ../env/mpop-beta-terraform.tfvars

# Apply deployment
terraform apply \
  -var-file ../env/mpop-beta-secrets.tfvars \
  -var-file ../env/mpop-beta-terraform.tfvars

# Destroy infrastructure
terraform destroy \
  -var-file ../env/mpop-beta-secrets.tfvars \
  -var-file ../env/mpop-beta-terraform.tfvars

# Pre-deployment: Build Helm dependencies
find deploy -maxdepth 2 -name "Chart.yaml" -exec sh -c "dirname {} | xargs helm dependency build" \;

# Pre-deployment: Generate certificates
cd tf/certs/script/
./gen_cert
```

**Key Details**:
- **Purpose**: Deploy MPOP central control plane for EAA system
- **Scale**: 1-2 instances per region (not distributed like DPOP)
- **Components**: Django apps, Celery workers, Agent Server, Titan, Darkseid, RabbitMQ, PostgreSQL
- **Platform**: AWS EKS (primary), Linode LKE (experimental)
- **Helm Charts**: Individual charts per service (20+ services)
- **Deployment**: Terraform workspace-based for environment isolation

**MPOP Services**:

**Core Backend**:
1. **mgmtapps (web)** - Django management API and web interface
2. **celery** - Asynchronous task processing
3. **configsentry** - Configuration management
4. **configsentrycelery** - Config async processing

**Agent/Client Facing**:
5. **agentserver** - EAA agent communication endpoint
6. **activationserver** - Device activation endpoint
7. **agentsmith** - Crash/device log collection
8. **darkseid** - Login/authentication service

**Orchestration**:
9. **mpopproxy** - Orchestration proxy for DPOP
10. **titan** - SCIM identity provider
11. **vismgr** - Visibility manager
12. **vmpkgmgr** - VM package manager

**Infrastructure**:
13. **backends** - PostgreSQL, Redis, RabbitMQ
14. **nginx** - Reverse proxy/load balancer
15. **pgbouncer** - PostgreSQL connection pooler
16. **pulsar** - Message streaming
17. **labelmaker** - Kubernetes node labeling
18. **telegraf** - Metrics collection
19. **filebeat** - Log shipping

**UI**:
20. **ztui** - Zero Trust UI
21. **furry** - Operations portal
22. **support** - Support portal

**Configuration Files**:
- `tf/aws/main.tf` - Main Terraform orchestration
- `tf/env/<workspace>-terraform.tfvars` - Infrastructure config (VPC, subnets, nodes)
- `tf/env/<workspace>-secrets.tfvars` - Sensitive config (passwords, keys, certs)
- `deploy/*/Chart.yaml` - Individual Helm charts per service
- `deploy/*/values.yaml` - Default Helm values
- `Jenkinsfile` - GitHub sync pipeline

**Terraform Modules** (20+ modules):
- `modules/eks/` - EKS cluster, node groups, VPC, subnets
- `modules/<service>/` - Individual service deployments
- `modules/backends/` - Stateful services (PostgreSQL, Redis, RabbitMQ)
- `modules/certs/` - Certificate management
- `modules/support/` - Support tools

**AWS Integrations**:
- **EKS** - Managed Kubernetes
- **RDS** - PostgreSQL with IAM auth
- **S3** - Config storage, agent builds, crash logs
- **DynamoDB** - Titan data store
- **Route53** - DNS management
- **KMS** - Secrets encryption
- **EFS/EBS** - Persistent storage

## Common Development Patterns

### Terraform Workflow
- Use workspaces for environment isolation
- Separate tfvars files for secrets vs non-sensitive config
- Modular approach with reusable modules
- State stored in S3 with DynamoDB locking

### Helm Best Practices
- Conditional chart installation via `enabled` flags
- Versioned chart dependencies
- Separate values files for manifest (images) vs config vs secrets
- Use of `helm dependency update` before deployment

### Docker Image Management
- Multi-stage builds for smaller images
- Versioned tags with manifest files
- CI-generated manifests with image digests
- Registry authentication via pull secrets

### Certificate Management
- Automated certificate generation scripts
- Kubernetes secrets for certificate storage
- Certificate rotation support
- mTLS between services

## Environment Variables

### Common Across Projects
- `KUBECONFIG`: Kubernetes cluster configuration
- `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`: AWS credentials
- `LINODE_TOKEN`: Linode API token

### DPOP-Specific
- `DPOP_VALUES_FILE`: Path to dpop-values.yaml
- `DPOP_SECRETS_FILE`: Path to dpop-secrets.yaml
- `DPOP_MANIFEST_FILE`: Path to dpop-manifest.yaml

### MPOP-Specific
- `TF_WORKSPACE`: Terraform workspace name
- `KMS_KEY_ID`: AWS KMS key for encryption

## CI/CD

### eaa-lke-dpop
- **Jenkins Pipelines**: Automated Helm packaging and OCI registry publishing
- **Release Pipeline**: Builds charts on version tags
- **PR Pipeline**: Validates helm lint and package
- **Registry**: OCI registry for Helm charts

### eaa-lke-mpop
- **Jenkins Pipeline**: Simple GitHub synchronization
- **Manual Deployment**: Terraform apply via manual workflow
- **No Automated Build**: Requires manual terraform commands

## Key Files to Check

### DPOP Configuration
- `deploy/Chart.yaml` - Main Helm chart
- `dpop-vars/terraform.tfvars` - Cluster configuration
- `dpop-vars/dpop-values.yaml` - Application configuration
- `dpop-vars/dpop-secrets.yaml` - Secrets
- `Jenkinsfile` - CI/CD pipeline

### MPOP Configuration
- `tf/aws/main.tf` - Main Terraform file
- `tf/env/*.tfvars` - Environment-specific configuration
- `deploy/*/values.yaml` - Service-specific Helm values
- `modules/*/main.tf` - Terraform module definitions

## Common Issues and Solutions

### Terraform Issues
- **State Lock**: Remove DynamoDB lock manually if stuck
- **Plan Drift**: Run `terraform refresh` to sync state
- **Module Updates**: Run `terraform init -upgrade` after module changes
- **Workspace Confusion**: Always verify workspace with `terraform workspace show`

### Helm Issues
- **Dependency Errors**: Run `helm dependency update` in chart directory
- **Values Override**: Check value precedence (CLI > values files > chart defaults)
- **Release Conflicts**: Use `helm list -a` to see all releases including failed ones
- **Timeout Issues**: Increase `--timeout` for slow deployments

### Kubernetes Issues
- **Pod Not Starting**: Check image pull secrets and registry access
- **Persistent Volume Issues**: Verify EBS CSI driver or Linode CSI driver installation
- **Service Discovery**: Check CoreDNS is running
- **Resource Limits**: Review pod resource requests/limits

### Certificate Issues
- **Expired Certificates**: Regenerate using `gen_cert` script
- **Secret Not Found**: Verify secret created in correct namespace
- **TLS Handshake Failed**: Check certificate CN matches service name

### AWS-Specific Issues
- **RDS Connection**: Verify security groups and IAM auth token
- **S3 Access Denied**: Check IAM role permissions and bucket policies
- **EKS Node Not Joining**: Check node group IAM role and launch template
- **Route53 Issues**: Verify hosted zone and DNS records

## Version Information

**Current Branches:**
- eaa-lke-dpop: **vc/25.03.01**
- eaa-lke-mpop: **main**

**Component Versions:**
- DPOP Helm Chart: 2.1.0
- DPOP App Version: 25.01.00
- Terraform: 1.5.7+
- Helm: 2.11.0+
- Kubernetes: 1.27+ (LKE/EKS compatible)

## Infrastructure Lifecycle

### DPOP Deployment Flow

1. **Provision Infrastructure**: Terraform creates LKE/EKS cluster
2. **Deploy Software**: Helm installs DPOP umbrella chart
3. **Configure Networking**: Set up load balancers and firewall rules
4. **Initialize Data Stores**: Bootstrap Redis and PostgreSQL
5. **Start Services**: Deploy proxy, orchestration, and monitoring services
6. **Connect to MPOP**: Register DPOP with management plane
7. **Health Check**: Verify all components are healthy

### MPOP Deployment Flow

1. **Initialize Submodules**: Update KMI submodule
2. **Create Workspace**: Set up Terraform workspace for environment
3. **Generate Certificates**: Create required TLS certificates
4. **Provision Infrastructure**: Terraform creates EKS cluster and AWS resources
5. **Deploy Backend Services**: Install PostgreSQL, Redis, RabbitMQ
6. **Deploy Core Services**: Install mgmtapps, celery, configsentry
7. **Deploy Agent Services**: Install agentserver, activationserver, agentsmith
8. **Deploy Orchestration**: Install mpopproxy, titan, darkseid
9. **Deploy UI**: Install ztui, furry, support portal
10. **Configure DNS**: Set up Route53 records
11. **Health Check**: Verify all services are operational

## Key Differences: DPOP vs MPOP

| Aspect | DPOP (Data PoP) | MPOP (Management PoP) |
|--------|----------------|---------------------|
| **Purpose** | User traffic proxy & enforcement | Central management & control plane |
| **Scale** | Many distributed instances | 1-2 instances per region |
| **Components** | NGINX proxies, SNI-LB, minimal logic | Django apps, extensive business logic |
| **Stateful Services** | Minimal (local Redis/Postgres) | Heavy (RDS, RabbitMQ cluster, S3) |
| **Deployment** | Simpler, repeatable | Complex, many AWS integrations |
| **Helm Strategy** | Single umbrella chart | Individual per-service charts |
| **CI/CD** | Automated Helm packaging | Manual terraform deployment |
| **Network** | Public-facing load balancers | Internal/private services |

## Integration Points

- **MPOP → DPOP**: Management plane sends config and orchestration commands
- **DPOP → MPOP**: DPOP reports health, metrics, and receives updates
- **Both → Victoria Metrics**: Metrics aggregation
- **Both → Elasticsearch**: Log aggregation via Filebeat
- **Both → AWS Services**: S3, RDS, Route53, KMS
- **Both → Container Registries**: Pull images from Linode/internal registries
