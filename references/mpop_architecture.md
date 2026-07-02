## MPOP Project Group Overview

This workspace contains eight interconnected projects that form the MPOP (Management Point of Presence) infrastructure for Akamai's Enterprise Application Access (EAA) platform:

- **mgmt-apps**: Django-based management API server (multi-tenant SaaS platform)
- **mgmtorch**: Orchestration system for distributed POP management (3 services: dpopgateway, nodeagent, mpopproxy)
  - **dpopgateway** and **nodeagent** are DPOP-side components (deployed on DPOP infrastructure)
  - **mpopproxy** is an MPOP-side component (deployed on MPOP infrastructure, connects to configsentry)
- **agent/server**: Connector agent server component (WebSocket server managing agent connections)
- **eaaclient**: Desktop client application (Electron + Go)
- **configsentry**: Configuration synchronization service
- **agentsmith**: Rust-based telemetry service for device logs and crash reports
- **vmpkgmgr**: Python/Celery service for creating VM/container packages
- **darkseid**: Go-based identity/login service

**Note**: The **agent** repository is shared between MPOP and Connector groups:
- **agent/server** (this group) - Manages connector agent connections, runs on management infrastructure
- **agent/client** (Connector group) - Runs on connectors, connects to agent server

## Architecture Overview

### Service Communication Pattern

```
Management Portal (mgmt-apps)
    ↓ REST API
Device Telemetry (agentsmith) ← Crash reports, logs, inventory
    ↓
Identity/Login (darkseid) ← User authentication
    ↓
Configuration Sync (configsentry) ← RabbitMQ/Celery
    ↑ RabbitMQ (dpop.sentry.config.rpc.* queues)
Mpop Proxy [MPOP-side] ← WebSocket (mTLS via nginx, port 8443/8890)
    ↑ WebSocket/mTLS
Node Agent [DPOP-side] ←→ DPOP Gateway [DPOP-side, port 8899]
                              (Private POP only: local config via Postgres/Redis)
    ↓
Agent Infrastructure
    ├── Agent Server (MPOP) ← WebSocket → Agent Clients (Connector)
    └── EAAClient Desktop ← IPC → wapptunneld (Go)
    ↓
Package Management (vmpkgmgr) ← Celery tasks → VM/Container packages
```

### mgmtorch Deployment Topology

The three services in mgmtorch span two infrastructure boundaries:

**DPOP-side (deployed on DPOP infrastructure)**:
- `dpopgateway` — WebSocket server (port 8899) that `nodeagent` connects to directly in
  Private POP deployments. Manages app provisioning state in its own PostgreSQL DB
  (Alembic migrations). Does **not** talk to configsentry; handles config logic locally
  via Redis + Postgres. Packaged and deployed onto DPOP nodes alongside `nodeagent`.
- `nodeagent` — WebSocket client deployed on DPOP nodes. Connects to `dpopgateway`
  (Private POP, mTLS, port 8899) or to `mpopproxy` on MPOP (Cloud/Public POP, via
  nginx mTLS termination, port 8443 → 8890). Reports config status, app status, stats,
  keepalive, and cert data to whichever server it is configured to reach.

**MPOP-side (deployed on MPOP infrastructure)**:
- `mpopproxy` — WebSocket server (port 8890, fronted by nginx for mTLS termination at
  port 8443). Accepts connections from `nodeagent` running on Cloud/Public DPOP nodes.
  Relays all inbound messages from DPOP nodes to **configsentry** via RabbitMQ
  (`dpop.sentry.config.rpc.app` and related queues). Receives commands from RabbitMQ
  (on its own reply queue) and forwards them back to the appropriate DPOP node over
  the open WebSocket.

**Which module connects to configsentry**:
- `mpopproxy` is the **only** mgmtorch service that publishes to configsentry via
  RabbitMQ. It routes different message types to dedicated queues:
  - `dpop.sentry.config.rpc.app` — config sync, app status, CSR responses, cert data, IP msgs
  - `dpop.sentry.config.rpc.log` — log messages
  - `dpop.sentry.debug.rpc` — debug commands and upgrade responses
  - `dpop.sentry.stats.rpc` — stats
  - `dpop.sentry.health.rpc` — PPOP health checks
  - `dpop.sentry.config.keepalive` — keepalive heartbeats
- `dpopgateway` has **no** RabbitMQ / configsentry dependency; it manages DPOP
  node state entirely through its own Postgres + Redis.

### Key Architectural Patterns

1. **Multi-Tenancy**: Database-level tenant isolation across mgmt-apps and configsentry
2. **Async Task Processing**: Celery + RabbitMQ for background jobs (mgmt-apps, configsentry, vmpkgmgr)
3. **WebSocket Communication**: mTLS-secured bidirectional messaging (mgmtorch, agent server)
4. **Message Queue**: RabbitMQ for reliable command distribution and event handling
5. **Caching Layer**: Redis for sessions, configuration cache, and real-time data
6. **Database**: PostgreSQL with AWS RDS IAM authentication
7. **Protocol Buffers**: Message serialization across components (agent, mgmtorch)
8. **Microservices**: RESTful APIs (agentsmith, darkseid) and task workers (vmpkgmgr)

## Project-Specific Commands

### mgmt-apps (Django Management API)
**Location**: `mgmt-apps/`
**Branch**: vc/26.01.00

```bash
# Development
docker-compose up                              # Start full stack
python manage.py migrate                       # Run migrations
python manage.py loadconfigtemplates          # Load initial templates

# Testing
make test                                     # Run full test suite (Docker)
pytest -v adminmgr/tests                     # Run specific tests
pytest -n 4                                   # Parallel test execution
make coverage                                 # Coverage delta report

# Code Quality
make format                                   # Ruff format
make lint                                     # Ruff lint + codespell
make testall                                  # Format + lint + test + coverage

# Production
gunicorn -c ext_config/gunicorn/gunicorn_config.py mgmtapps.wsgi:application
celery --app=mgmtapps worker -Q adminmgr.idp.validate -n CELERY_BEAT_GENQ_idpv -l info
```

**Key Details**:
- 13 manager modules (adminmgr, agentmgr, auditmgr, etc.) - each handles a domain
- Both legacy TastyPie API and modern DRF v3api coexist
- Custom `PinningReplicaRouter` for read replica pinning with master fallback
- 380+ migration files across modules

### mgmtorch (Orchestration System)
**Location**: `mgmtorch/`
**Branch**: vc/26.01.00

**Three services across two deployment boundaries**:

```bash
# DPOP Gateway (DPOP-side, port 8899) — deployed on DPOP infrastructure
cd dpopgateway
make build                                    # Creates dpopgateway-0.0.0-dev.pyz
python3 -m dpopgateway start
python3 -m dpopgateway alembic upgrade       # Database migrations

# Node Agent (DPOP-side client) — deployed on DPOP infrastructure
cd nodeagent
make build                                    # Creates nodeagent-0.0.0-dev.pyz
python3 -m nodeagent                         # Start agent

# Mpop Proxy (MPOP-side, port 8890) — deployed on MPOP infrastructure
cd mpopproxy
make build                                    # Creates mpopproxy-*.pyz
python3 -m mpopproxy start
python3 -m mpopproxy add_dpop_validations -name <name> -nodeid <id>

# Docker (combined local dev environment)
docker-compose up -d --build                 # All services
./certs/gen_cert.sh                          # Generate mTLS certs
```

**Key Details**:
- Uses Tornado for async WebSocket handling with msgpack serialization
- Alembic for database migrations (DPOP Gateway only)
- Shiv-based `.pyz` archives for deployment
- SPIRE environment support for identity-based cert management
- WebSocket connections secured with mTLS (svid certificates)
- PostgreSQL 9.6 for state (dpopgateway only), Redis for caching, RabbitMQ for relay (mpopproxy only)

**dpopgateway** (DPOP-side):
- WebSocket server (port 8899) accepting mTLS connections from `nodeagent`
- Manages app/node provisioning state in PostgreSQL (Alembic migrations)
- Serves app config tar files to nodeagent (computes added/deleted apps vs node's current state)
- Handles Private POP provisioning (provision data, status, upgrade acks)
- Uses Redis for session and app-error tracking
- **No RabbitMQ / configsentry dependency** — all state is local

**nodeagent** (DPOP-side):
- WebSocket client; in Private POP connects to `dpopgateway` (port 8899, mTLS)
- In Cloud/Public POP connects to `mpopproxy` on MPOP (via nginx mTLS proxy, port 8443 → 8890)
- Sends: config status, app status, stats, keepalive, version, cert data, health checks
- Receives: app config tar files, provisioning data, debug/upgrade commands

**mpopproxy** (MPOP-side):
- WebSocket server (port 8890) fronted by nginx for mTLS termination (port 8443)
- Accepts connections from `nodeagent` running on Cloud/Public DPOP nodes
- Relays inbound DPOP messages to **configsentry** via RabbitMQ
- Receives management commands from RabbitMQ reply queue and forwards to DPOP nodes
- Validates DPOP certificate subject vs node ID (configurable `NamedDpopCertValidation` / `VerifyDPOPMessages`)

### agent/server (Agent Server - MPOP Component)
**Location**: `agent/server/`
**Branch**: vc/26.01.00

**Note**: Only the **server** component is part of MPOP. The client component is part of the Connector group.

```bash
# Setup
cd server
pip install "." libs/eaa-common libs/messages
python -m server                             # Start on port 8888

# Testing
make test                                     # Server tests
python -m pytest                              # Run all tests

# Docker
docker-compose up agent-server
```

**Key Details**:
- Uses Tornado for async WebSocket server
- Session management in `agent_session.py` (35KB)
- RabbitMQ relay for command distribution (`rmq_agent.py`)
- Git submodules: `eaa-common`, `messages` (protobuf definitions)
- Coverage threshold: 80% for server
- Handles connections from agent clients running on connectors

### eaaclient (Desktop Application)
**Location**: `eaaclient/`
**Branch**: vc/7.3.0

**Two-tier architecture**:

```bash
# Frontend (Electron + React)
cd ui
npm install
npm run start                                 # Development
npm run build                                 # Production build
npm run buildmac64                           # Package for macOS
npm run buildwin64                           # Package for Windows
npm run buildlinux64                         # Package for Linux
npm test                                      # Jest tests

# Backend (Go tunnel daemon)
cd wapptunnel
make all                                      # Build all platforms
make fips                                     # FIPS-compliant build
make test                                     # Run tests
make test-coverage                           # Coverage analysis
make lint                                     # golint
make fmt                                      # Format code

# Master build
./build.sh --integrity-key <key> --unified-client --fips
```

**Key Details**:
- Frontend: Electron 18 + React 16 + TypeScript + Redux
- Backend: Go 1.21.6 with 54 modular packages (`main.go` is 1338 lines)
- Platform-specific code: `*_darwin.go`, `*_windows.go`, `*_linux.go`
- IPC communication between UI and tunnel daemon
- BoltDB for local configuration persistence
- JavaScript obfuscation in production builds
- Patched dependencies in `vendor-patched/` directory

### configsentry (Configuration Sync)
**Location**: `configsentry/`
**Branch**: vc/26.01.00

```bash
# Docker Build
make format                                   # Ruff format
make lint                                     # Ruff lint
make test                                     # Pytest with coverage
make coverage                                 # Delta coverage

# Django Management
python manage.py migrate                      # Run migrations

# Docker
docker-compose up                             # Full stack
```

**Key Details**:
- Four Django apps: `agentconfmgr`, `dpopconfmgr`, `dnsmgr`, `dpoplogmgr`
- Celery workers with BSON serialization support
- Middleware handler pattern for message processing
- AWS Systems Manager integration for secrets (`aws_ssm.py`)
- Custom Django backend: `eaa_commons.django_rds_iam_auth.aws.postgres`
- No URL patterns (message-queue-based, not HTTP API-based)

### agentsmith (Telemetry Service)
**Location**: `agentsmith/`
**Branch**: vc/26.01.00

```bash
# Build
cargo build                                   # Debug build
cargo build --release                         # Production build
cargo fmt -- --check                          # Format check
cargo clippy --all-targets --all-features -- -Dclippy::all  # Linting
cargo test --lib                              # Run tests

# Run
cargo run                                     # Run with default config
PORT=8080 cargo run                          # Override port

# Docker
docker build --target runtime -f Dockerfile .
docker-compose up                             # With PostgreSQL, LocalStack, PgAdmin
```

**Key Details**:
- Rust microservice using Axum async web framework
- REST API endpoints:
  - `/api/v1/device/inventory` - POST device inventory
  - `/api/v1/crash` - POST crash reports with file upload
  - `/api/v1/logs` - POST device logs with multipart upload
  - `/api/v1/health` - GET health check
  - `/metrics` - Prometheus metrics
- File storage: Local filesystem or S3 buckets
- Configuration: `/opt/wapp/conf/agentsmith_config.toml`
- Middleware: Request tracing, CORS, compression (Brotli), metrics
- FIPS-compliant variant available (Dockerfile.fips)

### vmpkgmgr (VM Package Manager)
**Location**: `vmpkgmgr/`
**Branch**: vc/26.01.00

```bash
# Build
python3.9 -m venv ENV
pip install shiv wheel setuptools
pip install . --target dist/
shiv --compressed -p '/usr/bin/env python3.9' \
    --site-packages dist/ -o vmpkgmgr-VERSION.pyz \
    -e vmpkgmgr.__main__:main --reproducible

# Run Workers
python3.9 -S vmpkgmgr.pyz celery worker -Q vmpkmgr.rpc.ami \
    -n CELERY_VMPKMGR_AMI --autoscale=1,1 -l info

python3.9 -S vmpkgmgr.pyz celery worker -Q vmpkmgr.rpc.ovf \
    -n CELERY_VMPKMGR_OVF --autoscale=1,1 -l info

python3.9 -S vmpkgmgr.pyz celery worker -Q vmpkmgr.rpc.docker \
    -n CELERY_VMPKMGR_DOCKER -l info

# Testing
pytest                                        # Run tests
black .                                       # Format code
flake8 .                                      # Lint code
```

**Key Details**:
- Python 3.9 + Celery 5.2.7 for distributed task processing
- Creates packages for 11 agent platforms: AWS, Azure, Docker, Google, Hyper-V, KVM, VirtualBox, VMware, Softlayer, Fujitsu K5, AWS Classic
- Creates packages for 5 POP facilities: VMware, Google, OpenStack, Hyper-V, AWS
- Jinja2 templating for CloudFormation and config files
- AWS integration: S3 for artifacts, SSM for secrets
- Shiv-based `.pyz` zipapp for deployment
- RabbitMQ queues: `vmpkmgr.rpc.ami`, `vmpkmgr.rpc.ovf`, `vmpkmgr.rpc.docker`
- Redis backend for Celery results
- Template method pattern for packaging workflow

### darkseid (Identity/Login Service)
**Location**: `darkseid/`
**Branch**: vc/26.01.00

```bash
# Build
go build -o darkseid-bin

# Test
go test ./...

# Run
./darkseid-bin

# Docker
docker build -f Dockerfile .
```

**Key Details**:
- Go-based identity and authentication service
- Handles user login, account management, MFA operations
- Directory integration (LDAP/AD sync)
- Protocol Buffer message definitions
- PostgreSQL database with connection pooling
- Redis caching for sessions and tokens
- RabbitMQ queue integration for async operations
- Email (SendGrid) and SMS (Twilio) integration

## Common Development Patterns

### Testing Philosophy
- **mgmt-apps**: 80% code coverage target, pytest with xdist for parallel execution
- **agent server**: 80% coverage threshold
- **agentsmith**: Rust unit tests with tokio async runtime
- **vmpkgmgr**: pytest with black/flake8 code quality checks
- **darkseid**: Go tests with table-driven patterns
- **All Python projects**: Use pytest, pre-commit hooks with Ruff or black

### Docker Development
All projects support docker-compose for local development:
- **mgmt-apps**: 6 services (postgres, rabbitmq, redis, migrate, web, celery, nginx)
- **mgmtorch**: 6 services (postgres, redis, rabbitmq, dpopgateway [DPOP-side], nodeagent [DPOP-side], mpopproxy [MPOP-side], nginx)
- **agent server**: Full stack with Redis, RabbitMQ, Elasticsearch, Filebeat, Nginx
- **configsentry**: 3 services (postgres, rabbitmq, redis)
- **agentsmith**: 3 services (postgres, localstack, pgadmin)
- **vmpkgmgr**: Docker container with pre-built .pyz
- **darkseid**: Postgres, Redis, RabbitMQ

### Database Migrations
- **mgmt-apps, configsentry**: Django migrations (`python manage.py migrate`)
- **mgmtorch dpopgateway** (DPOP-side): Alembic migrations (`python3 -m dpopgateway alembic upgrade`)
- **agent, eaaclient, agentsmith, vmpkgmgr, darkseid**: Embedded databases or no migrations

### Git Submodules
Several projects use git submodules for shared libraries:
- `eaa-common`: Crypto utilities, health checks, common infrastructure
- `messages`: Protocol Buffer message definitions

Update submodules with: `git submodule update --init --recursive`

### FIPS Compliance
Multiple projects have FIPS-compliant builds:
- **mgmt-apps**: `Dockerfile.u2204.fips`
- **mgmtorch**: `Dockerfile.*.fips` variants
- **eaaclient**: `Dockerfile.agent-client-fips`
- **configsentry**: `Dockerfile.fips`
- **agentsmith**: `Dockerfile.fips`

Use `FIPS_ENABLED` environment variable to enable FIPS mode.

### Multi-Tenant Considerations
When working with mgmt-apps or configsentry:
- Always include `tenant_id` in database queries
- Use custom routers for read replica routing
- Check tenant-specific configuration overrides
- Database-level isolation, not application-level

### Certificate Management
mTLS certificates are critical for mgmtorch and agent:
- **mgmtorch**: Use `certs/gen_cert.sh` to generate dev certificates
- **agent**: Certificates in `docker/conf/nginx/certs/`
- **agentsmith**: TLS support for production deployments
- Production uses SPIRE for dynamic certificate management

## Build Artifacts

### Python Projects
- **mgmt-apps, configsentry**: Wheel packages (`.whl`)
- **mgmtorch**: Shiv-based `.pyz` executable archives
- **agent**: Python packages with PyOxidizer binary bundling (client only)
- **vmpkgmgr**: Shiv-based `.pyz` zipapp with supervisor configs

### Rust Projects
- **agentsmith**: Docker images with multi-stage builds, binary in container

### Go Projects
- **eaaclient wapptunnel**: Multi-platform binaries (darwin/linux/windows, amd64/386)
- **darkseid**: Go binaries with Docker containerization

### Electron
- **eaaclient ui**: `.pkg` (macOS), `.exe` (Windows), `.appImage` (Linux)

## Environment Variables

### Common Across Projects
- `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`: PostgreSQL connection
- `REDIS_HOST`, `REDIS_PORT`: Redis connection
- `RABBITMQ_HOST`, `RABBITMQ_PORT`: RabbitMQ connection
- `DJANGO_SETTINGS_MODULE`: Django settings path

### AWS Integration
- `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`: AWS credentials
- AWS Systems Manager used for secrets in production (configsentry, vmpkgmgr)

### Kubernetes
- `KUBERNETES_POD`: Enable k8s-specific middleware
- `IsKubernetes`: Init container detection (mgmtorch)

### Rust-Specific (agentsmith)
- `RUST_LOG`: Logging level configuration
- `PORT`: Override default port (8080)

## CI/CD

All projects use Jenkins pipelines:
- **Build files**: `Jenkinsfile`, `Jenkinsfile.build-*`, `Jenkinsfile.eaaci`
- **Build automation**: Makefiles (Python/Rust/Go) or scripts (Node)
- **Code coverage**: Delta coverage reporting against base branch
- **Security scanning**: Coverity, Snyk, Blackduck integration
- **Artifact storage**: S3 buckets for build artifacts

## Key Files to Check

### Configuration
- `*/pyproject.toml`: Python package config, dependencies, tool settings
- `*/Cargo.toml`: Rust package manifest
- `*/go.mod`: Go module dependencies
- `*/package.json`: Node/npm dependencies
- `*/docker-compose.yml`: Local development stack
- `*/Dockerfile*`: Container builds

### Settings
- `mgmt-apps/mgmtapps/settings.py`: Django configuration (800+ lines)
- `configsentry/configsentry/settings.py`: Config sync settings
- `agentsmith/config/agentsmith_config.toml`: Rust service config
- `vmpkgmgr/release/config.ini`: VM package manager config
- `darkseid/sample_login_config.json`: Identity service config

### Core Entry Points
- `mgmt-apps/manage.py`: Django CLI
- `mgmtorch/*/*/__main__.py`: Service entry points
- `agent/server/server/__main__.py`: Agent server
- `eaaclient/wapptunnel/main.go`: Tunnel daemon (1338 lines)
- `eaaclient/ui/src/js/main/main.ts`: Electron main process
- `agentsmith/src/main.rs`: Rust service entry point
- `vmpkgmgr/vmpkgmgr/__main__.py`: Celery CLI entry
- `darkseid/pkg/api/`: API endpoint handlers

## Common Issues and Solutions

### Database Connection Issues
- Verify PostgreSQL is running and accessible
- Check RDS IAM authentication is configured correctly
- Ensure SSL certificates are present for RDS connections

### WebSocket Connection Failures
- Verify mTLS certificates are present and valid
- Check port availability (8888, 8899, 8890)
- Confirm Redis is running for session management

### Test Failures
- Run `git submodule update --init --recursive` to update shared libraries
- Check Docker services are running for integration tests
- Verify test database is properly initialized

### Build Issues
- **Python**: Ensure `uv.lock` or `Pipfile.lock` is up to date
- **Go**: Run `go mod tidy` and `go mod vendor`
- **Node**: Delete `node_modules` and `package-lock.json`, then `npm install`
- **Rust**: Run `cargo clean` and `cargo build` to rebuild

### Celery Worker Issues (configsentry, vmpkgmgr)
- Verify RabbitMQ is accessible and queues are declared
- Check Redis backend connectivity
- Ensure correct queue names in worker startup commands
- Monitor Celery logs for task failures and retries

### Agent Server Connection Issues
- Verify agent server is listening on port 8888
- Check RabbitMQ connectivity for message relay
- Validate client certificates for mTLS
- Review session management in Redis

## Queue Reference

See `mpop_queues.md` for the full Celery task → RabbitMQ queue mapping across both projects.

It covers:
- **MGMT-APPS**: `adminmgrQ`, validation queues, `configmgrQ`, `commgrQ`, and specialized queues (`agentmgrQ`, `mgmt.notify`, `directoryQ`, `pop.sync`, `matrixQ`, `indexQ`)
- **CONFIGSENTRY**: all agent queues (`agent.sentry.*`), all DPOP/orchestration queues (`dpop.sentry.*`, `morch.sentry.*`), and the broadcast `configsentry.git.pull` queue

Use it when you need to know: which queue a task is on, which tasks share a queue, or which queues `mpopproxy` publishes to vs. which are published by `mgmt-apps`.
