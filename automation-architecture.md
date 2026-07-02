## Automation Project Group Overview

This workspace contains the test automation framework for Akamai's Enterprise Application Access (EAA) platform:

- **dyno**: Python-based test automation framework for Akamai products (EAA primary focus)

## Architecture Overview

### Testing Architecture

```
Test Execution
    ↓
[dyno Framework]
    ├── SSH Client (gwsh/paramiko)
    ├── REST API Client (auto-generated)
    ├── UI Automation (Selenium/Playwright)
    └── Test Orchestration (pytest)
    ↓
Target Systems
    ├── EAA Management APIs (EdgeGrid/Bearer)
    ├── EAA UI (ZTUI, Control Path)
    ├── Akamai Infrastructure (SSH)
    ├── Connectors & Agents
    └── Device Posture Services

Test Types
├── Smoke Tests (rosmoke.py)
├── Functional Tests
├── E2E Tests
├── Scale Tests (Locust)
├── Recovery Tests
└── Terraform IaC Tests
```

### Key Architectural Patterns

1. **Page Object Model**: UI testing with abstracted page objects
2. **API Client Generation**: Auto-generated clients from JSON specs
3. **Parallel Execution**: pytest-xdist for distributed testing
4. **Multi-Environment**: Support for sqa, alpha, admin, production
5. **SSH Automation**: gwsh-based infrastructure access
6. **Authentication**: EdgeGrid, Bearer tokens, JWT, session-based
7. **Containerization**: Docker images for reproducible test environments

## Project-Specific Commands

### dyno (Test Automation Framework)
**Location**: `dyno/`
**Branch**: master
**Language**: Python 3 (3.5-3.11 supported)

```bash
# Clone repository
git clone ssh://git@git.source.akamai.com:7999/dyno/dyno.git
cd dyno

# Install dependencies
make pip              # Core dependencies
make pip-selenium     # Selenium support
make pip-portal       # Portal testing
make pip-authgate     # Auth gateway testing

# Run dyno CLI
bin/dyno

# Run a test
./dyno ../tests/eaa/control_path/dps/rosmoke.py \
  -test_net portal.cloud_sqa2 \
  -token_type edge-grid \
  -test_params ../tests/eaa/config/contracts/contract.json

# Run with custom contract
./dyno test.py \
  -test_net portal.cloud_sqa2 \
  -token_type bearer \
  -contract_name "My Contract" \
  -test_params contract.json

# Parallel execution
./dyno test_suite.py -n 4  # 4 parallel workers

# Generate HTML report
./dyno test.py --html=report.html

# Docker Usage
docker pull docker.dyno.akamai.com/dyno

# Run interactive shell
docker run -ti --rm docker.dyno.akamai.com/dyno dyno

# Run with SSH keys
docker run -ti --rm \
  -v ${SSH_AUTH_SOCK}:/ssh_auth_sock \
  -e SSH_AUTH_SOCK=/ssh_auth_sock \
  docker.dyno.akamai.com/dyno

# Run documentation server
docker run -ti --rm -p 9090:80 docker.dyno.akamai.com/dyno dyno_docs

# Access docs at http://localhost:9090
```

**Key Details**:
- **Purpose**: Test automation framework for Akamai products (EAA, Edge, Auth)
- **Primary Use Case**: EAA testing (APIs, UI, infrastructure)
- **Test Types**: Smoke, functional, E2E, scale, recovery, Terraform IaC
- **Supported Products**: EAA (primary), Edge, Auth Gateway, GuardiCore, others
- **Execution**: Local, Docker, Jenkins CI/CD
- **Reporting**: HTML reports, pytest output, custom formatters

**Core Features**:

1. **SSH Automation**:
   - Automatic connection via gwsh (gateway shell)
   - Support for NAT gateways and custom SSH ports
   - Parallel command execution across machine clusters
   - Machine type detection and environment awareness

2. **REST API Testing**:
   - Dynamic API client generation from JSON specifications
   - Multiple authentication methods:
     - EdgeGrid (Akamai API authentication)
     - Bearer tokens with auto-renewal
     - JWT tokens
     - Service-to-service authentication
     - Basic authentication
     - Session-based authentication
   - Token caching and automatic regeneration
   - Support for v1, v2, v3 API versions

3. **UI Automation**:
   - Selenium WebDriver support
   - Playwright for modern browser automation
   - Page Object Model pattern
   - Support for EAA Admin UI and ZTUI

4. **Parallel Execution**:
   - pytest-xdist for distributed testing
   - Configurable worker count
   - Shared state management
   - Result aggregation

5. **Multi-Environment Support**:
   - sqa, sqa_shared, alpha, admin, production
   - Network configuration in `/config/names/`
   - Contract-based multi-tenancy
   - Environment-specific test data

**EAA Test Structure** (`/tests/eaa/`):

Organized into 18 subdirectories:
- `control_path/` - Control plane tests (applications, connectors, policies)
- `device_posture_service/` - DPS tests (client versions, risk tiers)
- `eaa_core/` - Core EAA functionality
- `eaaclient/` - Desktop client tests
- `terraform/` - Infrastructure as code tests
- `scale/` - Performance and load tests with Locust
- `recovery/` - Disaster recovery tests
- `ui/` - UI automation tests
- And more...

**EAA Open API Libraries** (`/lib/dyno/products/eaa/open_api/`):
- `applications.py` - Application management (v1, v2, v3)
- `connectors.py` - Connector management (v1, v3)
- `directories.py` - Directory integration
- `certificates.py` - Certificate management
- `device_posture.py` - Device posture and risk assessment
- `idp.py` - Identity provider APIs
- `keytabs.py` - Kerberos authentication
- `pops.py` - Point of presence management
- `tenants.py` - Multi-tenant management
- `reports.py` - Dashboard and analytics
- And 30+ more API modules

**EAA UI Testing** (`/lib/dyno/products/eaa/ui/`):
- Page object model for EAA admin UI
- ZTUI (Zero Trust UI) support
- Client connector management pages
- Device posture policy pages
- IdP access management pages
- Application and directory configuration

**Configuration Files**:
- `/tests/eaa/config/contracts/` - Contract-specific configurations
- `/tests/eaa/config/properties/` - Environment properties
- `/config/names/` - Network and machine type mappings
- `contract.json` - Authentication and test data

**Test Example**:
```python
from dyno.core.test import TestCase
from dyno.products.eaa.open_api.applications import ApplicationsApi

class EAASmokeTest(TestCase):
    def test_list_applications(self):
        # Initialize API client
        api = ApplicationsApi(
            host=self.test_net.host,
            token_type="edge-grid",
            client_token=self.config['client_token'],
            client_secret=self.config['client_secret'],
            access_token=self.config['access_token']
        )

        # Make API call
        apps = api.apps.applications.GET()

        # Assertions
        self.assertGreater(len(apps), 0, "Should have at least one application")
        self.info(f"Found {len(apps)} applications")

EAASmokeTest.Run(__name__)
```

## Common Development Patterns

### Writing Tests

**Test Case Structure**:
```python
from dyno.core.test import TestCase

class MyTest(TestCase):
    def setUp(self):
        """Setup before each test"""
        pass

    def test_something(self):
        """Test description"""
        # Test logic here
        self.assertEqual(actual, expected)

    def tearDown(self):
        """Cleanup after each test"""
        pass

MyTest.Run(__name__)
```

**API Testing Pattern**:
```python
from dyno.products.eaa.open_api.applications import ApplicationsApi

# Initialize client
api = ApplicationsApi(
    host="https://control.akamai.com",
    token_type="edge-grid",
    ...
)

# CRUD operations
app = api.apps.applications.POST(data={...})  # Create
apps = api.apps.applications.GET()             # List
app = api.apps.applications.app_id(id).GET()  # Read
api.apps.applications.app_id(id).PUT(data={...})  # Update
api.apps.applications.app_id(id).DELETE()     # Delete
```

**UI Testing Pattern**:
```python
from dyno.products.eaa.ui.applications import ApplicationsPage

page = ApplicationsPage(driver, test_net)
page.navigate()
page.click_add_application()
page.fill_form(name="Test App", ...)
page.save()
```

### Running Tests

**Local Execution**:
```bash
# Single test
./dyno test.py -test_net portal.cloud_sqa2 -token_type edge-grid

# Test suite
./dyno test_suite.py

# Parallel with 4 workers
./dyno test_suite.py -n 4

# With HTML report
./dyno test.py --html=report.html --self-contained-html
```

**Docker Execution**:
```bash
# Mount tests and run
docker run -ti --rm \
  -v $(pwd)/tests:/tests \
  -v $(pwd)/config:/config \
  docker.dyno.akamai.com/dyno \
  dyno /tests/eaa/smoke.py -test_net portal.cloud_sqa2
```

### Configuration Management

**Contract Configuration** (`contract.json`):
```json
{
  "host": "https://control.akamai.com",
  "client_token": "...",
  "client_secret": "...",
  "access_token": "...",
  "contract_id": "...",
  "test_data": {
    "connector_id": "...",
    "application_id": "..."
  }
}
```

**Test Network** (`-test_net`):
- `portal.cloud_sqa2` - SQA2 environment
- `portal.cloud_sqa_shared` - Shared SQA
- `portal.cloud_alpha` - Alpha environment
- `portal.cloud_admin` - Admin environment
- `portal.cloud` - Production

## Build Artifacts

### Docker Images

**Available Images**:
- `docker.dyno.akamai.com/dyno` - Base dyno image
- `docker.dyno.akamai.com/dyno:chrome` - With Chrome browser
- `docker.dyno.akamai.com/dyno:firefox` - With Firefox browser
- `docker.dyno.akamai.com/dyno:docs` - Documentation server

**Image Versioning**: YY.WW.D format (e.g., 26.05.1)

**Registry**: `registry.dyno.akadevqa.com`

## Environment Variables

### Common Variables
- `PYTHONPATH`: Automatically set by bin/dyno wrapper
- `SSH_AUTH_SOCK`: SSH agent socket for key forwarding
- `DYNO_HOME`: `/app/dyno` in Docker

### Test Execution
- `test_net`: Test network/environment
- `token_type`: Authentication type (edge-grid, bearer, jwt)
- `contract_name`: Optional contract selection
- `test_params`: Path to configuration file

### Docker Environment
- `P4PORT`: Perforce connection string
- `P4CONFIG`: `.perforce` for Perforce settings

## CI/CD

### Jenkins Integration

**Jenkins Pipelines** (`/jenkins_library/`):
- Multiple Jenkinsfiles for different build types
- Feature branch support
- Lite builds for faster feedback
- Automated test execution on commit

**Pipeline Stages**:
1. Checkout code
2. Build Docker images
3. Run unit tests
4. Run integration tests
5. Generate reports
6. Publish artifacts

## Key Files to Check

### Core Framework
- `bin/dyno` - Main CLI entry point
- `lib/dyno/core/test.py` - Base TestCase class
- `lib/dyno/core/ssh.py` - SSH client implementation
- `lib/dyno/core/api.py` - API client base classes

### EAA Testing
- `tests/eaa/control_path/dps/rosmoke.py` - Read-only smoke tests
- `lib/dyno/products/eaa/open_api/` - API client libraries
- `lib/dyno/products/eaa/ui/` - UI page objects
- `tests/eaa/config/contracts/` - Contract configurations

### Configuration
- `config/names/` - Network and machine type mappings
- `tests/eaa/config/properties/` - Environment properties
- `.perforce` - Perforce configuration (legacy)

### Documentation
- `docs/` - Sphinx documentation source
- `README.md` - Getting started guide
- `http://dyno.akamai.com` - Hosted documentation

## Common Issues and Solutions

### Authentication Issues
- **EdgeGrid**: Verify client_token, client_secret, access_token are correct
- **Bearer Token**: Check token expiration and renewal logic
- **JWT**: Validate token signature and claims
- **Session**: Ensure cookies are preserved across requests

### SSH Connection Issues
- **gwsh**: Verify gwsh is installed and accessible
- **NAT Gateway**: Check gateway configuration
- **SSH Keys**: Ensure SSH agent is running with keys loaded
- **Permissions**: Use `ssh-add` to add keys to agent

### Test Execution Issues
- **Import Errors**: Verify PYTHONPATH is set correctly
- **Module Not Found**: Run `make pip` to install dependencies
- **Parallel Failures**: Check for shared state conflicts
- **Timeout Issues**: Increase timeout values in test configuration

### Docker Issues
- **Image Pull**: Verify access to `docker.dyno.akamai.com`
- **SSH in Container**: Mount SSH_AUTH_SOCK volume
- **Network**: Ensure container can reach test environments
- **Volumes**: Check volume mounts for tests and config

### API Client Issues
- **Token Expiration**: Implement automatic token renewal
- **Rate Limiting**: Add delays or exponential backoff
- **Version Mismatch**: Verify API version compatibility
- **Schema Changes**: Update API spec and regenerate clients

## Version Information

**Current Branch**: master

**Supported Python Versions**: 3.5 through 3.11

**Key Dependencies**:
- pytest 7.x
- selenium 4.x
- playwright 1.x
- requests 2.x
- paramiko 3.x
- locust 2.x (performance testing)

**Docker Base**: Ubuntu 22.04 (Jammy)

## Testing Lifecycle

### EAA Test Workflow

1. **Setup Environment**:
   - Configure contract in `contract.json`
   - Set test network (`-test_net portal.cloud_sqa2`)
   - Choose authentication (`-token_type edge-grid`)

2. **Run Smoke Tests**:
   ```bash
   ./dyno tests/eaa/control_path/dps/rosmoke.py \
     -test_net portal.cloud_sqa2 \
     -token_type edge-grid \
     -test_params tests/eaa/config/contracts/contract.json
   ```

3. **Run Functional Tests**:
   ```bash
   ./dyno tests/eaa/control_path/applications/ \
     -test_net portal.cloud_sqa2 \
     -n 4  # Parallel execution
   ```

4. **Run E2E Tests**:
   ```bash
   ./dyno tests/eaa/e2e/full_workflow.py \
     -test_net portal.cloud_sqa2
   ```

5. **Generate Reports**:
   ```bash
   ./dyno test_suite.py --html=report.html --self-contained-html
   ```

6. **CI/CD Integration**:
   - Jenkins automatically runs smoke tests on commit
   - Full test suite runs nightly
   - Release gates require passing tests

## Integration Points

### EAA Platform
- **Management APIs**: All EAA control plane APIs (v1, v2, v3)
- **Admin UI**: Selenium/Playwright automation
- **ZTUI**: Zero Trust UI testing
- **Connectors**: Agent deployment and health checks
- **Device Posture**: Client version and risk assessment
- **IdP**: Directory sync and authentication flows

### Infrastructure
- **SSH Access**: Akamai infrastructure via gwsh
- **CI/CD**: Jenkins pipelines for automated testing
- **Artifact Storage**: S3 for test results and reports
- **Documentation**: Hosted at http://dyno.akamai.com

### External Services
- **EdgeGrid**: Akamai API authentication
- **Bearer Tokens**: EAA-specific authentication
- **LDAP/AD**: Directory integration testing
- **SCIM**: Identity provisioning testing
- **Kubernetes**: Infrastructure testing with Terraform

## Test Coverage

### EAA Test Areas

1. **Applications**: CRUD operations, deployment, configuration
2. **Connectors**: Registration, health, upgrade, pools
3. **Directories**: LDAP/AD sync, SCIM provisioning
4. **Device Posture**: Client versions, risk tiers, policies
5. **IdP**: Authentication flows, SSO, MFA
6. **Certificates**: Management, rotation, validation
7. **Policies**: Access policies, rules, evaluation
8. **Reports**: Analytics, dashboards, exports
9. **Terraform**: Infrastructure as code validation
10. **Scale**: Performance and load testing

### Test Types

- **Smoke Tests** (rosmoke.py): Read-only health checks, fast execution
- **Functional Tests**: Feature-specific validation with state changes
- **E2E Tests**: Full workflow testing across components
- **Scale Tests**: Load testing with Locust, performance metrics
- **Recovery Tests**: Disaster recovery, backup/restore
- **UI Tests**: Browser-based automation for admin interfaces
- **API Tests**: REST API validation, contract testing
- **Terraform Tests**: IaC validation, resource management
