## Portal-Backend Project Group Overview

This workspace contains four interconnected projects that form the backend infrastructure for Akamai's Enterprise Center portal:

- **leo**: Java/Spring Boot Enterprise Center API for customer and contract management
- **crux**: Java/Spring Boot proxy layer between UI and mgmt-apps backend
- **zt-ucs**: TypeScript/Node.js Unified Client Server for device inventory
- **zt-core**: Java/Spring Boot Zero Trust core portal APIs

## Architecture Overview

### Service Communication Pattern

```
Portal UI (ng-zt-ui)
    ↓ HTTPS
[crux] ← Proxy/Gateway Layer
    ├─→ [leo] ← Customer/Contract Management
    ├─→ [zt-core] ← ZT Policies & Configuration
    │       ↓
    │   [zt-ucs] ← Client Inventory
    └─→ mgmt-apps ← EAA Backend

Customer/Contract Flow:
[leo] ← Customer onboarding, contracts, preferences
    ↓
[zt-core] ← Queries customer context
    ↓
Policy enforcement

Device Inventory Flow:
Connectors → Device Signals → [zt-ucs] ← Inventory updates
                                   ↓
                            [zt-core] ← Client KPIs
                                   ↓
                            Portal UI ← Reports/CSV
```

### Key Architectural Patterns

1. **Proxy Pattern**: Crux acts as API gateway with request transformation
2. **Service Mesh**: Distributed services with Feign client communication
3. **Multi-Tenancy**: Customer isolation at database and service level
4. **API Versioning**: v1, v2, v3 API endpoints with backward compatibility
5. **Async Messaging**: RabbitMQ for background job processing
6. **Caching**: Redis for session state and performance
7. **Metrics**: Micrometer/Prometheus for observability
8. **Authorization**: Pulsar platform for centralized auth

## Project-Specific Commands

### leo (Enterprise Center API)
**Location**: `leo/`
**Branch**: develop
**Language**: Java (Spring Boot 3.x)

```bash
# Build project
mvn clean install

# Code formatting
mvn spotless:apply
mvn spotless:check

# Enable git hooks
chmod +x hooks/pre-push

# Run locally (requires Oracle DB)
# Set environment variables first:
# SPRING_DATASOURCE_URL, SPRING_DATASOURCE_USERNAME, SPRING_DATASOURCE_PASSWORD
mvn spring-boot:run
```

**Key Details**:
- Customer and contract lifecycle management
- Account and preferences services
- Dashboard and widget services
- Auto-onboarding for GuardiCore
- User access control and authorization
- Deployment management

**Module Structure**:
- `leo-api/` - REST API layer (controllers)
- `leo-service/` - Business logic layer
- `leo-dao/` - Data access layer (MyBatis)
- `leo-internal/` - Internal services

**Key Controllers**:
- `CustomerController.java` - Customer management (`/v2/customers`)
- `ContractMoveController.java` - Contract operations (`/v1/customers/{id}/op/contract-move`)
- `DashboardController.java` - Dashboard services
- `AutoOnboardController.java` - GuardiCore auto-onboarding (`/v1/internal/gc`)

**Dependencies**:
- Parent: `ent-common` (v3.4.0)
- Database: Oracle (ojdbc8)
- Auth: InnerGrid filters, ScopeFilter
- Logging: Akamai logging-servlet-filters, Brave tracing

### crux (Proxy Service)
**Location**: `crux/`
**Branch**: develop
**Language**: Java (Spring Boot 3.x)

```bash
# Build project
mvn clean install

# Code formatting
mvn spotless:apply
mvn spotless:check

# Enable git hooks
chmod +x hooks/pre-push

# Run locally (requires Oracle DB, RabbitMQ)
mvn spring-boot:run
```

**Key Details**:
- Proxy layer between Enterprise Center UI and mgmt-apps
- API request proxying and transformation
- Request intercepting and response modification
- Bootstrap services for initial setup
- Session management
- GuardiCore integration
- Enterprise Browser services
- KPI aggregation

**Module Structure**:
- `crux-controller/` - REST API controllers
- `crux-service/` - Business logic and proxy services
- `crux-dao/` - Data access layer
- `crux-internal/` - Internal services
- `crux-jobs/` - Scheduled sync jobs

**Key Controllers**:
- `APIProxyController.java` - Main proxy endpoint for mgmt-apps
- `BootstrapService.java` - Initial setup and configuration
- `MgmtProxyService.java` - Proxy service orchestration
- `GuardicoreController.java` - GuardiCore endpoints
- `EnterpriseBrowserController.java` - EB services (`/v1/enterprise-browser`)

**Dependencies**:
- Parent: `ent-common` (v4.1.0-SNAPSHOT)
- Database: Oracle (ojdbc8)
- Messaging: RabbitMQ (v3.1.7), AMQP (v5.21.0)
- HTTP Client: Apache HttpClient (v4.5.13), Feign Client
- Metrics: Micrometer (v1.15.2) with Prometheus
- Auth: Pulsar `core-authz`, `core-persistence`

**Logging**:
- Kibana: https://kibana.sqa2.akamaiportal.cloud/app/discover
- Kibana: https://kibana.sqa-shared.akamaiportal.cloud/app/discover

### zt-ucs (Unified Client Server)
**Location**: `zt-ucs/`
**Branch**: develop
**Language**: TypeScript/Node.js

```bash
# Install Node.js (recommended via nvm)
nvm install 22
nvm use 22

# Install dependencies
npm install
npm install -g nodemon jest

# Setup PostgreSQL (Docker)
docker run --name postgres_ucs_dev -ti -d --restart always \
  -p 5438:5432 \
  -v postgres_ucs_dev:/var/lib/postgresql/data \
  -e POSTGRES_USER=ucs \
  -e POSTGRES_PASSWORD=ucs \
  -e POSTGRES_DB=ucs \
  postgres:10

# Environment variables
export UCS_PGHOST=localhost
export UCS_PGPORT=5438
export UCS_PGDBNAME=ucs
export UCS_PGUSER=ucs
export UCS_PGPASSWORD=ucs
export UCS_NODE_ENV=test
export LOG_LEVEL=INFO

# Build and run
npm run build
npm run start

# Development with auto-reload
nodemon src/app.ts

# Run tests
npm test
jest --watch
jest --coverage
```

**Key Details**:
- Unified Client Server for device inventory management
- Handles client device create/update operations
- Device signal processing from connectors
- KPI aggregation (active, inactive, total clients)
- Client listing with pagination and filtering
- Client decommissioning/recommissioning
- Group assignment for clients
- CSV export functionality
- Stale record detection

**Key API Endpoints**:
- `PUT /v1/inventory/customers/:customer_id/clients` - Create/update inventory
- `PUT /v1/inventory/clients` - Device signal processing
- `POST /v1/inventory/customers/:customer_id/list` - List clients with pagination
- `GET /v1/inventory/customers/:customer_id/kpi` - Fetch KPIs
- `POST /v1/inventory/customers/:customer_id/clients/:connector_id/op/decomission` - Decommission
- `POST /v1/inventory/customers/:customer_id/clients/:connector_id/op/recomission` - Recommission
- `GET /v1/inventory/customers/client-count` - Total client counts
- `PUT /v1/inventory/customers/:customer_id/groups/:group_id/op/assign-clients` - Assign to groups

**Core Files**:
- `src/app.ts` - Express application setup
- `src/inventory_report_controller.ts` - Main controller
- `src/models/uc_device_inventory.ts` - Sequelize model with JSONB

**Dependencies**:
- `express` (v4.21.2) - Web framework
- `sequelize` (v6.37.7) - ORM for PostgreSQL
- `pg` (v8.16.3) - PostgreSQL driver
- `winston` (v3.18.3) - Logging
- `ajv` (v8.17.1) - JSON schema validation
- `json-2-csv` (v5.0.1) - CSV export
- `uuid` (v8.3.2) - UUID generation

**Database**:
- PostgreSQL 10+ with SSL support (production)
- JSONB columns for flexible inventory data
- GIN indexes for JSON query performance

### zt-core (Zero Trust Core Portal API)
**Location**: `zt-core/`
**Branch**: develop
**Language**: Java (Spring Boot 3.x)

```bash
# Build project
mvn clean install

# Code formatting
mvn spotless:apply
mvn spotless:check

# Enable git hooks
chmod +x hooks/pre-push

# Run locally (requires Oracle DB, RabbitMQ, Redis)
mvn spring-boot:run
```

**Key Details**:
- Portal-facing APIs for Zero Trust functionality
- Policy and policy rules management
- Client device management (unified clients)
- Connector and connector pool management
- Identity Provider (IDP) configuration
- DNS resolver configuration
- Trust store management
- Tags and metadata
- Enterprise Browser integration
- GuardiCore security integration
- DPS (Device Posture Service) management
- Outbound allow lists
- Advanced policy rules
- Deployment services
- KPI and reporting

**Module Structure**:
- `zt-api/` - REST API controllers
- `zt-service/` - Business logic (50+ service classes)
- `zt-jobs/` - Scheduled jobs and background tasks
- `zt-reports/` - Reporting services

**Key Controllers**:
- `PolicyController.java` - Policy management (`/v1/policies`)
- `ClientController.java` - Client device management (`/v1`)
- `ConnectorController.java` - Connector management (`/v1`)
- `ConnectorPoolController.java` - Connector pools (`/v1/connector-pools`)
- `IDPController.java` - Identity Provider config (`/v1`)
- `DPSController.java` - Device Posture Service (`/v{version}/dps`)
- `EnterpriseBrowserController.java` - EB services (`/v1/enterprise-browser`)
- `GuardicoreController.java` - GuardiCore integration
- `TrustStoreController.java` - Trust store management
- `TagController.java` - Tag management
- `InternalToolsController.java` - Internal utilities (`/v1/internal`)

**Key Services** (Large implementations):
- `PolicyService.java` - Policy orchestration (66K+ lines)
- `ConnectorService.java` - Connector lifecycle (37K+ lines)
- `ConnectorPoolService.java` - Pool management (33K+ lines)
- `GuardicoreService.java` - GuardiCore integration (40K+ lines)
- `EBSyncService.java` - Enterprise Browser sync (43K+ lines)
- `CruxService.java` - Integration with Crux (34K+ lines)
- `ClientService.java` - Client operations (19K+ lines)
- `UnifiedClientService.java` - Unified client management

**Dependencies**:
- Parent: `ent-common` (v4.1.0-SNAPSHOT)
- Database: Oracle (ojdbc8)
- Messaging: RabbitMQ (v3.1.7), AMQP (v5.21.0)
- HTTP Client: Feign Client with OkHttp
- DNS: DNS Java Resolver (v3.6.0)
- Cryptography: Bouncy Castle (v1.81)
- Cloud: AWS SDK for S3 (v2.41.10)
- Metrics: Micrometer with Prometheus
- Auth: Pulsar `core-authz`, `core-identity-configuration`

**Integration Points**:
- Leo service - Customer/contract data
- Crux service - UI proxy
- UCS service - Unified client inventory
- GuardiCore - Security posture
- PAPI - Property management
- PM client (v4.4.2) - Policy Manager

**Logging**:
- Kibana: https://kibana.sqa2.akamaiportal.cloud/app/discover
- Kibana: https://kibana.sqa-shared.akamaiportal.cloud/app/discover
- Query: `pulsar_app: "zt" and level: "ERROR"`

## Common Development Patterns

### Testing Philosophy
- **leo**: JUnit tests, integration tests with Oracle
- **crux**: JUnit tests, Mockito for mocking
- **zt-ucs**: Jest unit tests, integration tests with PostgreSQL
- **zt-core**: JUnit tests, extensive service layer testing

### Docker Development
- **leo**: Dockerfile with Oracle JDBC driver
- **crux**: Multi-stage Docker builds
- **zt-ucs**: Docker for PostgreSQL development database
- **zt-core**: Docker with Oracle and RabbitMQ dependencies

### Database Migrations
- **Java services**: Liquibase or Flyway migrations (if used)
- **zt-ucs**: Sequelize migrations for PostgreSQL schema changes

### Code Quality
All Java projects use:
- **Spotless**: Code formatting
- **Checkstyle**: Code style validation
- **PMD**: Static code analysis
- **Git hooks**: Pre-push validation

zt-ucs uses:
- **ESLint**: TypeScript linting
- **Prettier**: Code formatting
- **Jest**: Unit and integration testing

### Multi-Tenant Considerations
- Always include `customer_id` in database queries
- Use tenant-specific authorization checks
- Validate contract access for all operations
- Database-level isolation where applicable

## Build Artifacts

### Java Projects (leo, crux, zt-core)
- **Format**: JAR files (Spring Boot executable JARs)
- **Build**: Maven with `spring-boot-maven-plugin`
- **Artifacts**: Stored in S3 buckets or Artifactory

### TypeScript Project (zt-ucs)
- **Format**: Node.js application with compiled JS
- **Build**: TypeScript compiler (tsc) via npm
- **Deployment**: Docker container with Node.js runtime

## Environment Variables

### Common Across Java Projects
- `SPRING_DATASOURCE_URL`: Oracle JDBC URL
- `SPRING_DATASOURCE_USERNAME`: Database username
- `SPRING_DATASOURCE_PASSWORD`: Database password
- `SPRING_RABBITMQ_HOST`: RabbitMQ host
- `SPRING_RABBITMQ_PORT`: RabbitMQ port (5672)
- `SPRING_REDIS_HOST`: Redis host
- `SPRING_REDIS_PORT`: Redis port (6379)

### zt-ucs Specific
- `UCS_PGHOST`: PostgreSQL host
- `UCS_PGPORT`: PostgreSQL port (5432)
- `UCS_PGDBNAME`: PostgreSQL database name
- `UCS_PGUSER`: PostgreSQL username
- `UCS_PGPASSWORD`: PostgreSQL password
- `UCS_NODE_ENV`: Environment (development, test, production)
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARN, ERROR)
- `UCS_ENABLE_SSL`: Enable SSL for PostgreSQL (true/false)

### Pulsar Integration (Java services)
- `PULSAR_ENV`: Pulsar environment
- `PULSAR_CONTRACT_HEADER`: Contract ID header name

## CI/CD

All projects use Jenkins pipelines:
- **Build files**: `Jenkinsfile`, `Jenkinsfile.build-*`
- **Build automation**: Maven (Java), npm (TypeScript)
- **Code coverage**: JaCoCo (Java), Jest coverage (TypeScript)
- **Security scanning**: Coverity, Snyk, Blackduck
- **Artifact storage**: S3 buckets or Artifactory
- **Container registry**: Akamai internal Docker registry

## Key Files to Check

### Configuration
- `leo/leo-api/src/main/resources/application.properties`: Leo config
- `crux/crux-controller/src/main/resources/application.properties`: Crux config
- `zt-ucs/src/config.ts`: UCS configuration
- `zt-core/zt-api/src/main/resources/application.properties`: ZT-Core config

### Core Entry Points
- `leo/leo-api/src/main/java/com/akamai/ec/leo/MainApplication.java`
- `crux/crux-controller/src/main/java/com/akamai/ec/crux/MainApplication.java`
- `zt-ucs/src/app.ts`
- `zt-core/zt-api/src/main/java/com/akamai/ec/zt/api/MainApplication.java`

### Database Models
- Java: Entity classes in `*/model/` or `*/entity/` packages
- zt-ucs: `src/models/uc_device_inventory.ts`

## Common Issues and Solutions

### Database Connection Issues
- Verify Oracle/PostgreSQL is running and accessible
- Check JDBC URL format and credentials
- Ensure SSL certificates are present (production)
- Review connection pool settings

### Proxy/Gateway Issues (crux)
- Verify target backend (mgmt-apps) is accessible
- Check Feign client timeout configurations
- Review request/response transformation logic
- Validate authentication token forwarding

### Client Inventory Issues (zt-ucs)
- Check PostgreSQL connectivity and schema
- Verify JSONB column indexes for query performance
- Review device signal format from connectors
- Check stale record detection intervals

### Integration Issues
- Verify Pulsar authorization configuration
- Check RabbitMQ queue connectivity
- Review Redis cache configuration
- Validate Feign client service discovery

### Test Failures
- Ensure test databases are properly initialized
- Check mock service configurations
- Verify test data fixtures
- Review integration test dependencies (Docker, databases)

### Performance Issues
- Review database query performance (N+1 queries)
- Check Redis cache hit rates
- Monitor RabbitMQ queue depths
- Review HTTP client timeout settings
- Analyze Prometheus metrics

## Architecture Overview

### Service Flow
```
Portal UI
    ↓
CRUX (Proxy/Gateway)
    ├── LEO (Customer/Contract Management)
    ├── ZT-CORE (ZT Policies & Config)
    │     ├── UCS (Client Inventory)
    │     ├── GuardiCore (Security)
    │     └── Enterprise Browser
    └── mgmt-apps (EAA Backend)
```

### Data Flow
1. **Customer Onboarding**: LEO manages customer accounts and contracts
2. **API Proxying**: CRUX intercepts and transforms UI requests
3. **Policy Management**: ZT-CORE manages policies, connectors, clients
4. **Device Inventory**: UCS tracks device inventory across EAA/ETP
5. **KPI Reporting**: ZT-CORE queries UCS for client statistics

### Integration Points
- **LEO ↔ ZT-CORE**: Customer context and authorization
- **CRUX ↔ mgmt-apps**: Proxy and API transformation
- **ZT-CORE ↔ UCS**: Client inventory and KPI queries
- **All ↔ RabbitMQ**: Async job processing
- **All ↔ Redis**: Session management and caching
- **All ↔ Pulsar**: Centralized authorization
