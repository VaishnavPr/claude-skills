## Proxy Project Group Overview

This workspace contains projects that form the proxy and gateway infrastructure for Akamai's Enterprise Application Access (EAA) platform. The group includes services from both the IDP group and dedicated proxy services:

**Dedicated Proxy Services:**
- **hubble**: Go-based monitoring and metrics collection for proxy infrastructure
- **cm31**: Go-based dynamic DNS and load balancing service
- **bigbang**: C/C++/Python proxy infrastructure with nginx and Scribe/Thrift logging

**Shared from IDP Group** (documented in CLAUDE-IDP.md):
- **europa**: SAML 2.0 service provider
- **policy_engine**: Policy evaluation engine
- **callisto-monorepo**: Login portal UI
- **krb5**: Kerberos authentication
- **lasso**: SAML library

## Architecture Overview

### Service Communication Pattern

```
Client Traffic
    ↓ DNS Query
[cm31] ← DNS Load Balancer
    ↓ Load-balanced IP
CloudProxy/LoginProxy Nodes (bigbang)
    ↓ nginx + Tapioca
[hubble] ← Monitors health/metrics
    ↓ Metrics forwarding
PopWatch/CloudWatch ← Aggregation
    ↓
Metrics Storage (InfluxDB)

Service Discovery Flow:
Application Nodes → Register → [cm31] ← Service Registry
                                  ↓
Client DNS Query → [cm31] → Weighted Round Robin
                                  ↓
                         Load-balanced IP address

Monitoring Flow:
nginx Workers ← RPC Poll ← [hubble] NodeWatch
    ↓ Metrics
[hubble] PopWatch ← Aggregation
    ↓ Forwarding
CloudWatch ← Cloud-level visibility
```

### Key Architectural Patterns

1. **DNS-Based Load Balancing**: cm31 provides service discovery and routing
2. **Health Monitoring**: hubble tracks node health and performance
3. **Metrics Collection**: hubble aggregates statistics at node, POP, and cloud levels
4. **Dynamic Service Registry**: Applications register nodes with cm31
5. **Unix Domain Sockets**: IPC for nginx metric polling
6. **Weighted Round Robin**: Client traffic distribution
7. **Least Connections**: Dial-in traffic routing
8. **Sensor-Based Alerting**: Threat and SLA violation detection

## Project-Specific Commands

### hubble (Monitoring & Metrics)
**Location**: `hubble/`
**Branch**: vc/26.01.00
**Language**: Go 1.20

```bash
# Build
make                    # Build hubble binary
make hubble-fips        # Build FIPS-compliant version
make install            # Install to output directory
make clean              # Clean build artifacts

# Docker Build
docker build -f Dockerfile --target runtime --build-arg VERSION=x.x.x .
docker build -f Dockerfile.fips --target runtime --build-arg VERSION=x.x.x .  # FIPS

# Run
/opt/wapp/hubble/bin/hubble
```

**Key Details**:
- Monitoring and metrics collection for EAA proxy infrastructure
- Three monitoring levels:
  - **NodeWatch**: Monitors CloudProxy/HAProxy nodes by polling nginx workers
  - **PopWatch**: Aggregates metrics across Point of Presence (POP) locations
  - **CloudWatch**: Provides cloud-level visibility and sensor aggregation
- Metrics collected:
  - Active connections and streams
  - Dial-in statistics
  - Event sensors (threats, SLA violations)
  - HAProxy statistics
- Ticker-based polling: 10 second intervals (TICKER_INTERVAL)
- Communicates with nginx via Unix domain sockets (`/var/run/nginx/socket`)
- REST API on port 9911 for PopWatch

**Core Files**:
- `src/hubble.go` - Main program with monitoring loop
- `src/nodewatch/nodewatch.go` - Node health monitoring
- `src/nodewatch/monitor.go` - Nginx worker RPC monitoring
- `src/popwatch/popwatch.go` - POP-level aggregation with REST API
- `src/cloudwatch/cloudwatch.go` - Cloud-level monitoring
- `src/nginx/nginx.go` - Nginx RPC interface client
- `src/optics/sensorarray.go` - Sensor event processing
- `src/configure/configure.go` - Configuration management

**Configuration**:
- `conf/hubble.ini` - Runtime configuration
- `sensors/` - Sensor definitions (threats, SLA)

**Dependencies**:
- `github.com/emicklei/go-restful` - RESTful services
- `github.com/dns` (miekg/dns) - DNS client/server
- `github.com/vaughan0/go-ini` - INI parsing
- `github.com/go-simplejson` - JSON parsing
- Custom packages: mlog, optics, nginx, nodewatch, popwatch, cloudwatch

**Integration**:
- Nginx: Unix socket RPC (`/var/run/nginx/socket`)
- HAProxy: Stats via socket (`/var/run/haproxy.sock`)
- Consul: Service discovery (`.popwatch.service.consul`)
- InfluxDB: Time-series storage (optional, commented in code)
- PopWatch Service: Forwards metrics to POP aggregator (port 9911)

### cm31 (DNS Load Balancer)
**Location**: `cm31/`
**Branch**: vc/26.01.00
**Language**: Go 1.20

```bash
# Build
make                    # Build cm31 binary
make cm31-fips          # Build FIPS-compliant version
make install            # Install to output directory
make clean              # Clean build artifacts
make ext_pkg_install    # Install external Go packages

# Docker Build
docker build -f Dockerfile --target runtime --build-arg VERSION_NUMBER=x.x.x .
docker build -f Dockerfile.fips --target runtime --build-arg VERSION_NUMBER=x.x.x .  # FIPS

# Run
/opt/wapp/cm31/bin/cm31 -conf /opt/wapp/cm31/etc/config.json
```

**Key Details**:
- Dynamic DNS and load balancing service
- Service registry for application nodes with health tracking
- Load balancing algorithms:
  - **Weighted Round Robin**: For client traffic
  - **Least Connections**: For dial-in traffic
- Cloud ID management for multi-cloud deployments
- Stale node cleanup: Marks nodes stale after 15 seconds (every 10s check)
- Cloud ID cleanup: Every 30 seconds
- Metrics ticker: Every 300 seconds (5 minutes)

**Service Interfaces**:

1. **DNS Server** (port 8081, TCP/UDP):
   - Responds to A record queries
   - Returns load-balanced IP addresses

2. **HTTP API** (port 8080):
   - `POST /api/v1/applications` - Register application nodes
   - `GET /api/v1/applications?app=<name>` - Query service registry
   - `GET /api/v1/displayhits?app=<name>` - View hit counters
   - `POST /api/v1/cloudid` - Register cloud ID
   - `GET /api/v1/cloudid` - Query cloud IDs

3. **Web Interface** (port 8080):
   - `/` - Admin dashboard
   - `/static/*` - CSS, JS, fonts

**Core Files**:
- `src/cm31.go` - Main program with HTTP/DNS servers
- `src/dnslb/dnslb.go` - DNS query handler with load balancing
- `src/app/service.go` - Service registry management
- `src/lb/lb.go` - Load balancing framework
- `src/lb/weighted_rr.go` - Weighted round-robin algorithm
- `src/lb/least_conn.go` - Least connections algorithm
- `src/cloudid/cloudid.go` - Cloud ID tracking
- `src/controllers/route.go` - HTTP/DNS routing
- `src/controllers/api.go` - REST API handlers
- `src/config/config.go` - Configuration management

**Configuration**:
- `etc/config.json` - JSON configuration file

**Web Assets**:
- `templates/` - HTML templates for admin UI
- `static/` - CSS, JS, fonts

**Dependencies**:
- `github.com/gorilla/mux` - HTTP router
- `github.com/gorilla/handlers` - HTTP middleware (CORS, logging)
- `github.com/gorilla/schema` - Form parsing
- `github.com/miekg/dns` - DNS server library
- `github.com/lumberjack.v2` - Log rotation
- Custom packages: app, dnslb, lb, cloudid, config

**Log Rotation**: 10MB max size, 3 backups, 10 days retention

### bigbang (Proxy Infrastructure)
**Location**: `bigbang/`
**Branch**: vc/26.01.00
**Language**: Mixed (C, C++, Python, Lua)

```bash
# Note: bigbang submodules require SSH access to github.com/BubblewrApp
# Submodules: thrift, scribe (not accessible without specific credentials)

# Build thirdparty components
cd thirdparty
make

# Docker build
docker build -f Dockerfile .
```

**Key Details**:
- Nginx-based proxy infrastructure
- Lua module support for nginx
- Thrift and Scribe for distributed logging
- Custom nginx modules in `nginx/wapp-modules/`:
  - headers-more-nginx-module - HTTP header manipulation
  - ngx_brotli, ngx_unbrotli - Brotli compression
  - ngx-http-wapp-* modules - Custom Akamai modules
  - ngx-wapp-kbs-module - Key-Based Security module
  - ngx-http-geoip2-module - GeoIP support
  - ngx-http-proxy-connect - CONNECT method proxy
  - ngx-http-upstream-ntlm - NTLM upstream auth

**Submodules** (require BubblewrApp GitHub access):
- `thirdparty/thrift` - Apache Thrift RPC framework
- `thirdparty/scribe` - Distributed logging (Twitter/Facebook fork)

**Build System**:
- `thirdparty/Makefile` - Builds thrift and scribe with patches
- `nginx/wapp-modules/Makefile` - Builds custom nginx modules

**Patches**:
- `thirdparty/thrift.patch` - Thrift customizations
- `thirdparty/scribe.patch` - Scribe customizations

**Go Dependencies** (vendored in nginx modules):
- Go packages for KBS module in `nginx/wapp-modules/ngx-wapp-kbs-module/kbsd/src/github.com/`:
  - gorilla/mux, context, schema, sessions, handlers
  - emicklei/go-restful
  - dns libraries
  - justinas/nosurf - CSRF protection

## Common Development Patterns

### Language Breakdown
- **Go**: hubble, cm31
- **C/C++**: bigbang (nginx, thrift, scribe)
- **Python**: bigbang build scripts
- **Lua**: bigbang nginx modules

### Testing Approaches
- **hubble**: Go unit tests with race detector
- **cm31**: Go unit tests, integration tests
- **bigbang**: Component-level testing

### Docker Deployment
All projects support Docker with multi-stage builds:
- Base images: golang:1.20+, ubuntu:22.04
- FIPS variants available for hubble and cm31
- Health checks and liveness probes

### Build Systems
- **Go projects**: Makefile with go build
- **bigbang**: GNU Make with autotools for thirdparty

### Configuration Management
- **hubble**: INI files with hot-reload
- **cm31**: JSON configuration files
- **bigbang**: nginx.conf style configuration

## Environment Variables

### hubble
- `HUBBLE_VERSION`: Version number
- `HUBBLE_JENKINS_INSTALL_DIR`: Installation directory
- `GOPATH`, `GOROOT`: Go environment

### cm31
- `CM31_CONF`: Configuration file path

### bigbang
- `BUILDROOT`: Build root directory for thirdparty
- `PREFIX`: Installation prefix (default: `$BUILDROOT/build/usr`)

## CI/CD

All projects use Jenkins pipelines:
- **Build files**: `Jenkinsfile`
- **Artifact storage**: S3 buckets, internal registries
- **Security scanning**: Coverity, Snyk
- **Container registries**: Akamai internal Docker registry

## Key Files to Check

### Configuration
- `hubble/conf/hubble.ini`: Hubble configuration
- `hubble/sensors/`: Sensor definitions
- `cm31/etc/config.json`: cm31 configuration
- `bigbang/thirdparty/Makefile`: Thirdparty build config

### Core Entry Points
- `hubble/src/hubble.go`: Hubble main
- `cm31/src/cm31.go`: cm31 main
- `bigbang/nginx/`: Nginx configuration and modules

### Monitoring & Health
- `hubble/src/nodewatch/monitor.go`: Nginx RPC monitoring
- `hubble/src/popwatch/popwatch.go`: POP aggregation
- `cm31/src/lb/`: Load balancing algorithms

## Common Issues and Solutions

### Hubble Monitoring Issues
- Verify nginx is running and Unix socket is accessible
- Check RPC interface is enabled in nginx configuration
- Review PopWatch service connectivity (port 9911)
- Validate sensor definitions in `sensors/` directory
- Check Consul service discovery for PopWatch endpoints

### cm31 Service Discovery Issues
- Verify DNS server is listening on port 8081 (TCP/UDP)
- Check application node registration via API
- Review stale node cleanup intervals (15 seconds)
- Validate load balancing algorithm selection
- Check cloud ID mappings for multi-cloud deployments

### bigbang Build Issues
- Ensure SSH keys for github.com/BubblewrApp are configured
- Verify thrift and scribe submodules are initialized
- Check patch application for thirdparty components
- Review nginx module compilation dependencies
- Validate Go toolchain for KBS module builds

### Integration Issues
- Check Unix socket permissions for nginx RPC
- Verify HAProxy stats socket accessibility
- Review Consul service registry configuration
- Validate DNS resolver configuration
- Check Influx DB connectivity for metrics storage

### Performance Issues
- Monitor nginx worker connection counts
- Review load balancing algorithm effectiveness
- Check DNS query response times
- Analyze PopWatch aggregation overhead
- Review metrics collection intervals

## Version Information

**Current Release Branches:**
- hubble: **vc/26.01.00**
- cm31: **vc/26.01.00**
- bigbang: **vc/26.01.00**

**Component Versions:**
- hubble: Go 1.20
- cm31: Go 1.20
- bigbang: Nginx with custom modules, Thrift, Scribe

## Proxy Infrastructure Lifecycle

1. **Service Registration**: Application nodes register with cm31
2. **DNS Resolution**: Clients query cm31 for service IPs
3. **Load Balancing**: cm31 returns weighted round-robin IPs
4. **Traffic Routing**: nginx proxies traffic with Tapioca protocol
5. **Health Monitoring**: hubble polls nginx workers for metrics
6. **Metric Aggregation**: hubble forwards to PopWatch/CloudWatch
7. **Stale Detection**: cm31 marks inactive nodes as stale
8. **Sensor Processing**: hubble processes threat/SLA sensors

## Integration Points

- **cm31**: DNS-based service discovery and load balancing
- **hubble**: Health monitoring and metrics collection
- **bigbang**: Nginx-based proxy with custom modules
- **Consul**: Service registry for PopWatch endpoints
- **InfluxDB**: Time-series metrics storage
- **nginx**: Unix socket RPC for metrics
- **HAProxy**: Statistics collection
- **PopWatch**: POP-level metric aggregation (port 9911)

## Monitoring Architecture

### hubble Monitoring Levels

1. **NodeWatch** (Node-level):
   - Polls nginx workers via Unix socket RPC
   - Collects connection, stream, and dial-in stats
   - Monitors individual CloudProxy/HAProxy nodes
   - 10-second polling interval

2. **PopWatch** (POP-level):
   - Aggregates metrics from all nodes in a POP
   - Exposes REST API on port 9911
   - Forwards aggregated data upstream
   - Service discovery via Consul

3. **CloudWatch** (Cloud-level):
   - Cloud-wide visibility across all POPs
   - Sensor event processing (threats, SLA)
   - Long-term trend analysis
   - Capacity planning data

### cm31 Load Balancing

1. **Service Registry**:
   - In-memory map of applications to nodes
   - Health status tracking
   - Automatic stale node removal

2. **Load Balancing Algorithms**:
   - **Weighted Round Robin**: Distributes client traffic based on weights
   - **Least Connections**: Routes dial-in traffic to least loaded nodes

3. **DNS Server**:
   - Responds to A record queries
   - Returns load-balanced IP addresses
   - TCP and UDP support on port 8081

4. **HTTP API**:
   - Node registration and querying
   - Cloud ID management
   - Hit counter visibility
   - Web-based admin dashboard
