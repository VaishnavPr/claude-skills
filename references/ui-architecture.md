## Architecture Overview

### User Interface Flow

```
End User Browser
    ↓ HTTPS
[ng-zt-ui] ← Enterprise Center Portal
    ├── EAA Dashboard & Management
    ├── ETP Configuration
    ├── MFA Management
    ├── IDP Configuration
    └── AZTC Client Management
    ↓ REST API
Backend Services (crux, leo, zt-core, mgmt-apps)

Login Flow:
User Browser
    ↓ HTTPS
[callisto-monorepo] ← Login Portal
    ↓ SAML/OIDC
Identity Provider
    ↓ Auth Token
[ng-zt-ui] ← Authenticated Session

AI Security PoC:
Agent Client
    ↓ mTLS
[ztna-agent-ai Gateway] ← Nginx
    ↓ JWT Bearer Token
[MCP Service] ← ZTNA Policy Check (OPA)
    ↓ Approved Request
[DLP Service] ← Content Filter (OPA)
    ↓ Safe Content
[Mock LLM] ← AI Response
```

### Key Architectural Patterns

1. **Component-Based UI**: Angular standalone components and signals
2. **Domain-Driven Design**: Nx monorepo with feature libraries
3. **Micro-Frontend**: Legacy AngularJS iframe integration
4. **Material Design**: Consistent UI/UX with Akamai design system
5. **Reactive State**: Angular Signals for state management
6. **API Proxy**: Backend integration via proxy configuration
7. **Multi-Tenancy**: Contract-based customer isolation
8. **Zero Trust**: mTLS, JWT, OPA policy enforcement (ztna-agent-ai)

## Project-Specific Commands

### ng-zt-ui (Enterprise Center UI)
**Location**: `ng-zt-ui/`
**Branch**: develop
**Language**: TypeScript 5.7.3 (Angular 19.2.17)

```bash
# Install Node.js (recommended via nvm)
nvm install 22
nvm use 22

# Install Nx globally
sudo npm install -g nx@20.6.4

# Install dependencies
npm install

# Development server (port 4200)
npm run start

# Development with backend proxy (SQA environment)
npm run proxy

# Specific app server
nx serve ng-zt-ui

# Run Storybook (component development)
npm run sb

# Production build
npm run build

# QA build
npm run build-qa

# Build with bundle analysis
npm run analyze

# Run all tests
npm run test

# Run specific app tests
nx test ng-zt-ui

# E2E tests
nx e2e

# Collect coverage
npm run collect-coverage

# Linting
npm run lint

# Style linting
npm run stylelint

# Format code
npm run format

# Locale sync
npm run sync-locale
```

**Key Details**:
- Unified Enterprise Security Portal for multiple products:
  - **EAA** (Enterprise Application Access): Application/connector management
  - **ETP** (Enterprise Threat Protector): Threat protection and DNS security
  - **MFA** (Multi-Factor Authentication): User/device authentication
  - **IDP** (Identity Provider): Directory and identity management
  - **AZTC** (Akamai Zero Trust Client): Client inventory and configuration
  - **Dashboard**: Unified analytics and monitoring
- Nx monorepo (20.6.4) for scalable architecture
- Angular 19.2.17 with standalone components
- Hybrid architecture: Modern Angular + legacy AngularJS iframe
- Material Design UI with @akamai/ng-akamai-core components
- esbuild for fast compilation
- Signals-based state management (preferred over RxJS)

**Main Entry Points**:
- `apps/ng-zt-ui/src/main.ts` - Application bootstrap
- `apps/ng-zt-ui/src/app/app.component.ts` - Root component
- `apps/ng-zt-ui/src/app/app.routes.ts` - Routing configuration

**Configuration Files**:
- `package.json` - Dependencies and scripts
- `nx.json` - Nx workspace configuration
- `tsconfig.base.json` - TypeScript with path mappings
- `apps/ng-zt-ui/project.json` - Build and serve config
- `apps/ng-zt-ui/proxy.conf.json` - Backend API proxy

**Documentation**:
- `README.md` - Developer setup guide
- `docs/enterprise-center-architecture.md` - Architecture reference
- `AGENTS.md` - AI agent development guidelines

**Library Structure** (Domain-Driven Design):
```
libs/
├── auth/           - Authentication & authorization
├── aztc/           - Zero Trust Client features
├── dashboard/      - Main dashboard
├── deployments/    - Deployment management
├── eaa/            - Enterprise Application Access
├── etp/            - Enterprise Threat Protector
├── idp/            - Identity Provider
├── mfa/            - Multi-Factor Authentication
├── navigation/     - Global navigation
├── shared/         - Cross-domain utilities
└── ui/             - Common UI components
```

**Key Dependencies**:
- `@angular/*` (19.2.17) - Core framework
- `@akamai/ng-akamai-core` (5.2.1) - Component library
- `@linode/design-language-system` (3.0.0) - Design system
- `highcharts` (11.4.8) - Charts and visualizations
- `date-fns` (4.1.0) - Date manipulation
- `radash` (12.1.0) - Utility functions (Lodash alternative)
- `rxjs` (7.8.1) - Reactive programming
- `@ngx-translate/core` - Internationalization
- `jest` (29.7.0) - Unit testing
- `storybook` (8.6.7) - Component development

**Backend Integration**:
- Proxy to Akamai environments (SQA, Shared, Production)
- REST API via HttpClient
- Cookie-based authentication (AKASSO, AKATOKEN, XSRF-TOKEN)
- Contract-based multi-tenancy (ZT-CONTRACT-ID header)

**Build Performance**:
- @swc/core for faster TypeScript compilation
- esbuild bundling
- Bundle size budget: 15MB max

**Legacy Integration**:
- iframe communication with zt-ui (AngularJS 1.8)
- Feature flags for hybrid vs standalone mode
- Legacy app runs on port 4201 (development)

### ztna-agent-ai (AI Security PoC)
**Location**: `ztna-agent-ai/`
**Branch**: develop
**Language**: Python 3.10

```bash
# Certificate generation
./scripts/certgen.sh

# Start all services (Docker Compose)
docker-compose -f docker/docker-compose.yml up

# Test run
./scripts/testrun.sh

# Terraform deployment
cd terraform
terraform init
terraform plan
terraform apply

# Cleanup
docker-compose -f docker/docker-compose.yml down
terraform destroy
```

**Key Details**:
- **NOT a traditional UI project** - Backend security architecture PoC
- Demonstrates Zero Trust Network Access (ZTNA) for AI/LLM access
- Multi-layered security approach:
  - **Gateway**: Nginx with mTLS authentication
  - **MCP (Main Control Plane)**: Flask service with OPA policy enforcement
  - **DLP (Data Loss Prevention)**: Flask service with content filtering via OPA
  - **Mock LLM**: Simulated language model for testing
  - **Agent Client**: Python client with authenticated access
  - **OPA**: Open Policy Agent for access control

**Architecture Components**:

1. **Gateway** (Nginx on port 443):
   - mTLS certificate validation (CN=agent-client)
   - HTTPS termination
   - Request routing to MCP

2. **MCP Service** (Flask on port 5000):
   - ZTNA policy enforcement via OPA
   - JWT Bearer token validation
   - Request forwarding to DLP

3. **DLP Service** (Flask on port 8081):
   - Content filtering via OPA
   - Sensitive term detection (confidential, secret, classified)
   - Request forwarding to LLM

4. **Mock LLM** (Flask on port 7070):
   - Simulated language model responses
   - Testing endpoint for security flow

5. **OPA** (Open Policy Agent on port 8181):
   - Policy decision point
   - Rego policy language

**Service Entry Points**:
- `agent/main.py` - Client agent CLI
- `mcp/app.py` - MCP service
- `dlp/app.py` - DLP service
- `mock_llm/app.py` - Mock LLM service
- `agent/jwt_sign.py` - JWT token generation

**Configuration**:
- `opa/policies/policies.rego` - Security policies
- `terraform/deployment.tf` - Infrastructure as code
- `docker/docker-compose.yml` - Service orchestration

**Security Policies** (OPA):
- JWT Bearer token validation
- mTLS certificate validation (CN=agent-client)
- Content filtering for sensitive terms
- Access control based on identity

**Infrastructure**:
- Docker & Docker Compose for local development
- Terraform for Linode cloud deployment
- Nginx as gateway/reverse proxy

**Tech Stack**:
- Flask (Python web framework)
- requests (HTTP client)
- Open Policy Agent (policy enforcement)
- Nginx (gateway)
- Docker/Docker Compose (containerization)

**Integration Flow**:
```
Agent Client (JWT + mTLS)
    ↓
Gateway (Nginx) - mTLS validation
    ↓
MCP - ZTNA check via OPA
    ↓
DLP - Content filter via OPA
    ↓
Mock LLM - AI response
```

## Common Development Patterns

### ng-zt-ui Development

**Component Generation**:
```bash
# Generate a library
nx g @nx/angular:library my-feature --directory=libs/my-domain --tags=type:feature

# Generate a component
nx g @nx/angular:component my-component --project=my-feature

# Generate a service
nx g @nx/angular:service my-service --project=my-feature
```

**Testing**:
```bash
# Run unit tests
nx test my-feature

# Run with coverage
nx test my-feature --coverage

# Watch mode
nx test my-feature --watch
```

**Linting & Formatting**:
```bash
# Lint specific project
nx lint ng-zt-ui

# Format all files
npm run format

# Check formatting
npm run format:check
```

**Best Practices**:
- Use Angular Signals for state management (preferred)
- Avoid Lodash (use native APIs or radash)
- Use date-fns for date/time operations
- Follow Nx monorepo patterns
- Use standalone components
- Implement lazy loading for feature modules
- Use Material Design components from @akamai/ng-akamai-core

### ztna-agent-ai Development

**Local Testing**:
```bash
# Generate certificates
./scripts/certgen.sh

# Start services
docker-compose -f docker/docker-compose.yml up

# Test with client
python agent/main.py
```

**Policy Development**:
- Edit `opa/policies/policies.rego` for policy rules
- Test policies with OPA CLI
- Reload OPA for policy updates

## Build Artifacts

### ng-zt-ui
- **Format**: Static web assets (HTML, JS, CSS)
- **Build**: Angular CLI with esbuild
- **Output**: `dist/apps/ng-zt-ui/`
- **Deployment**: Web server (nginx, Apache, CDN)

### ztna-agent-ai
- **Format**: Docker containers
- **Build**: Docker Compose
- **Deployment**: Container orchestration or Terraform (Linode)

## Environment Variables

### ng-zt-ui
- `NODE_ENV`: Environment (development, production)
- `NG_BUILD_TARGET`: Build target configuration
- `API_BASE_URL`: Backend API base URL (via proxy config)

### ztna-agent-ai
- `FLASK_APP`: Flask application entry point
- `FLASK_ENV`: Flask environment (development, production)
- `OPA_URL`: Open Policy Agent URL (default: http://opa:8181)

## CI/CD

### ng-zt-ui
- **Build files**: `Jenkinsfile`, `nx.json`
- **Build automation**: Nx with Angular CLI
- **Code coverage**: Jest coverage reports
- **Linting**: ESLint, Stylelint
- **Security scanning**: npm audit, Snyk
- **Artifact storage**: S3 buckets or CDN
- **Container registry**: Akamai internal Docker registry

### ztna-agent-ai
- **Build files**: `Dockerfile`, `docker-compose.yml`, Terraform files
- **Deployment**: Terraform for infrastructure
- **Container registry**: Docker Hub or private registry

## Key Files to Check

### ng-zt-ui Configuration
- `package.json` - Dependencies and scripts
- `nx.json` - Nx workspace configuration
- `tsconfig.base.json` - TypeScript configuration
- `apps/ng-zt-ui/project.json` - Build configuration
- `apps/ng-zt-ui/proxy.conf.json` - Backend proxy
- `apps/ng-zt-ui/src/environments/` - Environment configs

### ng-zt-ui Core Files
- `apps/ng-zt-ui/src/main.ts` - Bootstrap
- `apps/ng-zt-ui/src/app/app.component.ts` - Root component
- `apps/ng-zt-ui/src/app/app.routes.ts` - Routes
- `libs/*/src/index.ts` - Library entry points

### ztna-agent-ai Configuration
- `docker/docker-compose.yml` - Service orchestration
- `opa/policies/policies.rego` - Security policies
- `terraform/deployment.tf` - Infrastructure
- `scripts/certgen.sh` - Certificate generation

### ztna-agent-ai Core Files
- `agent/main.py` - Client agent
- `mcp/app.py` - MCP service
- `dlp/app.py` - DLP service
- `mock_llm/app.py` - Mock LLM

## Common Issues and Solutions

### ng-zt-ui Issues

**Build Failures**:
- Clear cache: `nx reset`
- Reinstall dependencies: `rm -rf node_modules package-lock.json && npm install`
- Check Node.js version (requires 22.11.0+)
- Verify Nx version: `nx --version`

**Development Server Issues**:
- Check port 4200 is not in use
- Verify proxy configuration in `proxy.conf.json`
- Check backend API accessibility
- Review CORS configuration

**Authentication Issues**:
- Verify cookies are being set (AKASSO, AKATOKEN)
- Check contract header (ZT-CONTRACT-ID)
- Review authentication interceptor
- Validate token expiration

**Routing Issues**:
- Check route configuration in `app.routes.ts`
- Verify lazy loading configurations
- Review guard implementations
- Check legacy iframe integration

**Performance Issues**:
- Analyze bundle size: `npm run analyze`
- Check for memory leaks in components
- Review change detection strategy
- Optimize large lists with virtual scrolling

### ztna-agent-ai Issues

**Certificate Issues**:
- Regenerate certificates: `./scripts/certgen.sh`
- Check certificate CN matches policy (CN=agent-client)
- Verify certificate paths in docker-compose
- Review mTLS configuration in Nginx

**OPA Policy Issues**:
- Test policies with OPA CLI
- Check policy syntax in .rego files
- Verify policy loading in OPA container
- Review policy decision logs

**Service Communication Issues**:
- Check Docker network connectivity
- Verify service port mappings
- Review service URLs in configuration
- Check firewall/network policies

**JWT Token Issues**:
- Verify token generation: `python agent/jwt_sign.py`
- Check token expiration time
- Review JWT validation in OPA policy
- Validate token signature

## Version Information

**Current Release Branches:**
- ng-zt-ui: **develop**
- ztna-agent-ai: **develop**
- callisto-monorepo: **vc/26.01.00** (see CLAUDE-IDP.md)

**Component Versions:**
- ng-zt-ui: Angular 19.2.17, Nx 20.6.4, TypeScript 5.7.3
- ztna-agent-ai: Python 3.10, Flask, OPA

## UI Lifecycle

### ng-zt-ui User Flow

1. **Login**: User navigates to Enterprise Center
2. **Authentication**: Redirect to callisto-monorepo login portal
3. **SAML/OIDC**: Authentication via Identity Provider
4. **Session**: Cookie-based session (AKASSO, AKATOKEN)
5. **Contract Selection**: Select customer contract (multi-tenant)
6. **Dashboard**: Landing on unified dashboard
7. **Navigation**: Domain-specific features (EAA, ETP, MFA, IDP, AZTC)
8. **API Calls**: Backend integration via proxy (crux, leo, zt-core)
9. **Logout**: Session termination

### ztna-agent-ai Security Flow

1. **Certificate Generation**: Generate mTLS certificates
2. **Agent Authentication**: Client presents certificate and JWT
3. **Gateway Validation**: Nginx validates mTLS certificate
4. **ZTNA Check**: MCP queries OPA for access decision
5. **Content Filter**: DLP queries OPA for content validation
6. **AI Request**: Approved request forwarded to LLM
7. **Response**: AI response returned through security layers

## Integration Points

### ng-zt-ui Backend Integration
- **crux**: API proxy and gateway
- **leo**: Customer and contract management
- **zt-core**: Zero Trust policies and configuration
- **zt-ucs**: Client inventory and reporting
- **mgmt-apps**: EAA backend services
- **Authentication**: Cookie-based (AKASSO, AKATOKEN, XSRF-TOKEN)
- **Authorization**: Contract-based (ZT-CONTRACT-ID header)

### ztna-agent-ai Integration
- **Nginx**: mTLS gateway
- **OPA**: Policy enforcement
- **Flask Services**: MCP, DLP, Mock LLM
- **JWT**: Bearer token authentication
- **Terraform**: Infrastructure provisioning (Linode)

## UI Architecture Summary

### ng-zt-ui (Production Portal)
- **Purpose**: Enterprise Security management portal
- **Users**: IT administrators, security teams
- **Products**: EAA, ETP, MFA, IDP, AZTC
- **Architecture**: Angular 19 with Nx monorepo
- **State Management**: Angular Signals
- **UI Framework**: Material Design (@akamai/ng-akamai-core)
- **Backend**: REST APIs via proxy
- **Deployment**: Web server or CDN

### ztna-agent-ai (Security PoC)
- **Purpose**: Zero Trust AI security demonstration
- **Users**: Security architects, developers
- **Use Case**: Protecting AI/LLM access
- **Architecture**: Multi-layered security (Gateway → MCP → DLP → LLM)
- **Security**: mTLS + JWT + OPA policies
- **Deployment**: Docker Compose or Terraform

### callisto-monorepo (Login Portal)
- **Purpose**: User authentication and login experience
- **Architecture**: Angular 18 with Material Design
- **Authentication**: SAML, OIDC, Kerberos
- **Integration**: Works with ng-zt-ui for authenticated sessions
- **Details**: See CLAUDE-IDP.md
