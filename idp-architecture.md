## IDP Project Group Overview

This workspace contains seven interconnected projects that form the Identity and Policy infrastructure for Akamai's Enterprise Application Access (EAA) platform:

- **policy_engine**: TypeScript/Node.js policy evaluation engine using Mortylang and ZTP protocol
- **europa**: Python/Tornado SAML 2.0 service provider for SSO authentication
- **callisto-monorepo**: Angular 18 login portal and user-facing UI (Nx monorepo)
- **krb5**: MIT Kerberos 5 implementation for Kerberos authentication
- **lasso**: C library implementing Liberty Alliance and SAML specifications
- **leda**: Go-based LDAP sync service (syncs AD/LDAP to EAA via SCIM)
- **titan**: Go-based SCIM 2.0 server for IDP provisioning (Okta, Azure AD)

## Architecture Overview

### Service Communication Pattern

```
Customer IDP (Okta/Azure)
    ↓ SCIM 2.0
[titan] ← SCIM Server (User/Group Provisioning)
    ↑ SCIM
Customer LDAP/AD
    ↓ LDAP Protocol
[leda client] ← Runs on Connector
    ↓ WebSocket
[leda server] ← In MGMT POP
    ↓ SCIM
[titan] ← Unified Directory Store
    ↓ Directory Data
[policy_engine] ← Policy Evaluation
    ↓ ZTP Protocol
Connectors ← Access Decision

User Login Flow:
User Browser
    ↓ HTTPS
[callisto] ← Login Portal UI
    ↓ SAML Request
[europa] ← SAML Service Provider
    ↓ Lasso Library
[lasso] ← SAML Protocol Implementation
    ↓ Kerberos (optional)
[krb5] ← Kerberos SSO
    ↓ Auth Token
[policy_engine] ← Policy Check
    ↓ Allow/Deny
Access Granted/Denied
```

### Key Architectural Patterns

1. **Identity Federation**: SAML 2.0 and SCIM 2.0 for federated identity
2. **Policy Evaluation**: Custom Mortylang language for fine-grained access control
3. **Directory Sync**: LDAP/AD synchronization via SCIM protocol
4. **Zero Trust Protocol**: ZTP for secure authorization decisions
5. **Multi-Protocol Auth**: SAML, OIDC, Kerberos support
6. **Microservices**: Distributed services with specialized functions
7. **WebSocket Communication**: Real-time LDAP sync between client/server

## Project-Specific Commands

### policy_engine (Policy Evaluation Engine)
**Location**: `policy_engine/`
**Branch**: vc/26.01.00
**Language**: TypeScript/Node.js 24

```bash
# Setup development environment
. scripts/setup_dev.sh

# Compile TypeScript
npm run compile

# Run linting
npm run lint

# Update FlatBuffers
npm run update-flatbuffers

# Docker build (with unit tests)
docker build -f Dockerfile .

# Run locally
node services/policy_engine/pe_main.js
```

**Key Details**:
- Core authorization service determining connection access (allow/deny/redirect)
- Mortylang policy language with Jison parser for evaluation
- FlatBuffers for ZTP protocol messaging
- Tapioca protocol translation
- Redis for session state and caching
- MQTT for messaging
- AAA integration for authentication blobs
- KMI secrets for encryption

**Core Libraries**:
- `lib/mortylang/` - Policy language evaluation engine
- `lib/tapioca/` - Tapioca protocol handler
- `lib/ztp/` - Zero Trust Protocol implementation
- `lib/aaa/` - Authentication, Authorization, Accounting
- `lib/storage/` - Redis and storage abstractions
- `lib/crypto_helpers/` - Encryption and key management

### europa (SAML Service Provider)
**Location**: `europa/`
**Branch**: vc/26.01.00
**Language**: Python 3.9+ (Tornado)

```bash
# Build with dependencies
make  # Uses Makefile_prereq for openssl, xmlsec, libxml2

# Build runtime
./create_runtime.sh

# Docker build
docker build -f Dockerfile .

# Run
python europa.py
```

**Key Details**:
- SAML 2.0 service provider implementation
- Handles AuthN request preparation and response validation
- Metadata generation for SP configuration
- Listens on Unix socket `/var/run/europa.sock`
- Integrates with Lasso library (v2.9.0) for SAML operations
- Dependencies: OpenSSL, libxml2, xmlsec

**Core Files**:
- `europa.py` - Main entry point
- `handler.py` - Request routing and error handling
- `endpoints.py` - SAML operations:
  - `/AuthnPrepare` - Prepare SAML AuthN request
  - `/ProcessResponse` - Validate and process SAML response
  - `/SP-MetaData` - Generate service provider metadata
  - `/ProcessLogoutResponse` - Handle SAML logout

### callisto-monorepo (Login Portal UI)
**Location**: `callisto-monorepo/`
**Branch**: vc/26.01.00
**Language**: TypeScript/JavaScript (Angular 18, AngularJS 1.8)

```bash
# Install dependencies
npm install

# Development server (http://localhost:4200)
npm run serve:callisto

# Production build
npm run build:callisto

# Linting & formatting
npm run check:linting
npm run lint
npm run prettier:check

# Testing
npm run test

# Storybook (component development)
npm run storybook
```

**Key Details**:
- Angular 18 Material Design login portal
- Nx monorepo with Angular CLI
- Legacy AngularJS 1.8 components (migration in progress)
- Webpack 5 for builds
- Jest for testing
- Tailwind CSS
- Handles authentication, MFA, and user flows

**App Structure**:
- `apps/callisto/` - New Angular 18 application
- `apps/legacy/` - Legacy AngularJS application
- `apps/preview/` - Preview/staging application
- `libs/` - Shared components and services

**Main Entry**: `apps/callisto/src/main.ts`

### krb5 (Kerberos Implementation)
**Location**: `krb5/`
**Branch**: vc/26.01.00
**Language**: C

```bash
# Configure and build
./configure
make
make install
```

**Key Details**:
- MIT Kerberos 5 Release 1.21
- Provides Kerberos authentication protocol
- Supports PAC (Privilege Attribute Certificate) validation
- Used by services requiring Kerberos SSO
- Source in `src/`, documentation in `doc/`

### lasso (SAML Library)
**Location**: `lasso/`
**Branch**: develop
**Language**: C with Python bindings

```bash
# Configure and build
./autogen.sh
./configure
make
make install
```

**Key Details**:
- Lasso 2.9.0 (Liberty Alliance SSO)
- C library implementing SAML 2.0 specifications
- Python bindings for EAA integration
- Patches: `001_lasso_eaa.patch`, `003_lasso_2_9_0.patch`
- Dependencies: libxml2, xmlsec1, OpenSSL
- Used by Europa for SAML operations

### leda (LDAP Sync Service)
**Location**: `leda/`
**Branch**: vc/26.01.00
**Language**: Go 1.24.1

```bash
# Build server and client
make default  # Builds both server and client for Linux and local OS

# Build specific components
make buildserver
make buildclient
make buildserverlinux
make buildclientlinux

# FIPS builds
make buildserverlinuxfips
make buildclientlinuxfips

# Development
make fmt   # Format code
make lint  # Run golangci-lint
make test  # Run unit tests
make testit  # Run integration tests

# Docker compose development
make compose
```

**Key Details**:
- Two-component architecture:
  - **leda client**: Runs on customer connectors, syncs LDAP/AD
  - **leda server**: Runs in MGMT POP, accepts WebSocket connections
- Supports Active Directory, LDS, Generic LDAP
- SCIM client communicates with Titan
- SQLite for local state storage (delta computation)
- WebSocket for client-server communication
- Algorithms: diff-based sync and last-modified-based sync
- gRPC and Protocol Buffers

**Core Entry Points**:
- `cmd/leda/client/main.go` - Agent on connectors
- `cmd/leda/server/main.go` - Server in MGMT POP

**Core Packages**:
- `pkg/ldap/` - LDAP client implementations (AD, LDS, Generic)
- `pkg/client/scim/` - SCIM client for Titan
- `pkg/client/repo/` - Local SQLite repository
- `pkg/domain/` - Domain objects (User, Group, OU)
- `pkg/jobmanager/` - Job scheduling

**Submodules**:
- `dev/windows/packer-windows` - Windows VM building
- `dev/windows/windows-docker-machine` - Windows Docker setup
- `libs/eaa-common-go` - Shared Go libraries

### titan (SCIM Server)
**Location**: `titan/`
**Branch**: vc/26.01.00
**Language**: Go 1.24.1

```bash
# Build
make build        # Build local binary
make buildlinux   # Build for Linux
make buildlinuxfips  # FIPS-compliant build

# Development
make compose      # Run with docker-compose
make serve        # Run local development server

# Testing
make unit-test           # Unit tests
make integration-test    # Integration tests
make e2e-test           # End-to-end tests
make test-all           # All tests
make test-coverage      # Coverage report

# Code quality
make lint         # Run linting
make fix          # Auto-fix issues
```

**Key Details**:
- SCIM 2.0 server for IDP provisioning (Okta, Azure AD)
- Two planes:
  - **Control plane**: Directory/provider configuration APIs
  - **Data plane**: SCIM 2.0 APIs (Users, Groups)
- PostgreSQL for data storage
- Redis for caching and rate limiting
- Chi router for HTTP APIs
- JSON Schema validation

**Core Entry Points**:
- `cmd/titan/main.go` - Main entry point
- Commands: `control`, `data`, `devServer`

**Core Packages**:
- `service/` - Service layer (auth, config, resource, spec)
- `scim/` - SCIM protocol implementation
- `model/` - Data models
- `mapping/` - Attribute mapping
- `repository/` - Database layer
- `postgres/` - PostgreSQL integration

**Submodules**:
- `libs/eaa-common-go` - Shared Go libraries

## Common Development Patterns

### Language Breakdown
- **TypeScript/Node.js**: policy_engine, callisto-monorepo
- **Python**: europa
- **Go**: leda, titan
- **C**: krb5, lasso

### Testing Approaches
- **policy_engine**: Node.js unit tests, Docker-based integration tests
- **europa**: Python unit tests with mocking
- **callisto-monorepo**: Jest unit tests, Cypress E2E tests
- **leda**: Go unit tests with coverage, integration tests
- **titan**: Go unit tests, integration tests, E2E tests
- **lasso**: C unit tests with autotools

### Docker Deployment
All projects support Docker with multi-stage builds:
- Base images: Node.js 24, Python 3.9+, golang:1.24+, Ubuntu 22.04
- FIPS variants available for leda and titan
- Health checks and liveness probes

### Build Systems
- **TypeScript**: npm with Node.js
- **Python**: setuptools, make
- **Go**: go build with modules
- **C**: GNU Autotools (configure, make)

### Configuration Management
- **policy_engine**: JSON/INI with environment variables
- **europa**: Python config files
- **callisto-monorepo**: Environment-based config (proxy.conf.json)
- **leda**: JSON config with hot-reload
- **titan**: Environment variables and config files

## Environment Variables

### policy_engine
- `REDIS_HOST`, `REDIS_PORT`: Redis connection
- `KMI_SECRET_*`: Key Management Infrastructure secrets
- `MQTT_*`: MQTT broker configuration

### europa
- `EUROPA_SOCKET`: Unix socket path (default: `/var/run/europa.sock`)

### callisto-monorepo
- `NODE_ENV`: Environment (development, production)

### leda
- `LEDA_CONFIG`: Configuration file path
- `LEDA_LOG_LEVEL`: Logging level

### titan
- `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`: PostgreSQL
- `REDIS_HOST`, `REDIS_PORT`: Redis connection
- `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`: AWS

## CI/CD

All projects use Jenkins pipelines:
- **Build files**: `Jenkinsfile`, `build.yml`, `aci/build.json`
- **Artifact storage**: S3 buckets, internal registries
- **Security scanning**: OSV, Coverity, Snyk
- **Container registries**: Akamai internal Docker registry

## Key Files to Check

### Configuration
- `policy_engine/config/`: Service configurations
- `europa/europa.ini`: Europa configuration
- `callisto-monorepo/apps/callisto/proxy.conf.json`: API proxy config
- `leda/config.json`: Leda configuration
- `titan/config/`: Titan configuration files

### Core Entry Points
- `policy_engine/services/policy_engine/pe_main.ts`: Policy engine main
- `europa/europa.py`: Europa main
- `callisto-monorepo/apps/callisto/src/main.ts`: Callisto bootstrap
- `leda/cmd/leda/client/main.go`: Leda client
- `leda/cmd/leda/server/main.go`: Leda server
- `titan/cmd/titan/main.go`: Titan main

### Protocol Definitions
- `policy_engine/lib/ztp/`: ZTP protocol
- `policy_engine/lib/tapioca/`: Tapioca protocol
- `titan/scim/`: SCIM 2.0 protocol

## Common Issues and Solutions

### Policy Engine Issues
- Verify Redis connectivity
- Check ZTP protocol message format
- Validate Mortylang policy syntax
- Review KMI secret configuration

### SAML Authentication Issues
- Verify Europa is listening on Unix socket
- Check Lasso library installation
- Validate SP metadata configuration
- Review IDP metadata URLs

### LDAP Sync Issues
- Check leda client connectivity to LDAP/AD server
- Verify WebSocket connection between client and server
- Review SQLite database for sync state
- Validate SCIM communication with Titan

### SCIM Provisioning Issues
- Verify Titan PostgreSQL connectivity
- Check SCIM bearer token authentication
- Validate schema mapping configuration
- Review Redis cache for rate limiting

### Callisto UI Issues
- Check API proxy configuration
- Verify backend connectivity
- Review CORS settings
- Check authentication cookies

## Version Information

**Current Release Branches:**
- Most services: **vc/26.01.00**
- lasso: **develop**
- callisto-monorepo: **vc/26.01.00**

**Component Versions:**
- policy_engine: Node.js 24
- europa: Python 3.9+, Lasso 2.9.0
- callisto-monorepo: Angular 18
- krb5: 1.21
- lasso: 2.9.0
- leda: Go 1.24.1
- titan: Go 1.24.1

## Identity & Policy Lifecycle

1. **Directory Sync**: leda syncs LDAP/AD to Titan via SCIM
2. **IDP Provisioning**: Okta/Azure AD provisions users to Titan via SCIM
3. **User Authentication**: User logs in via Callisto
4. **SAML Flow**: Callisto → Europa → Lasso → IDP
5. **Kerberos SSO**: krb5 provides Kerberos authentication (optional)
6. **Policy Evaluation**: policy_engine evaluates access using Mortylang
7. **Authorization**: ZTP protocol delivers allow/deny decision
8. **Access Granted**: User gains access to protected resources

## Integration Points

- **Titan**: Central user/group directory store
- **Policy Engine**: Authorization and access decisions
- **Europa + Lasso**: SAML authentication flow
- **Krb5**: Kerberos SSO integration
- **Leda**: LDAP/AD directory sync
- **Callisto**: User-facing login interface
- **Redis**: Caching and session state
- **PostgreSQL**: Persistent data storage
- **RabbitMQ**: Async messaging (policy engine)
- **WebSocket**: Real-time communication (leda)
