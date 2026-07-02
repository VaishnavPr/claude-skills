# Architecture Document Template — Section Details

Detailed per-section guidance for the 14-section architecture document template.

---

## Section 1: Executive Summary

**Purpose:** Provide a concise overview of the problem, scope, constraints, and strategic positioning. This is the one section where prose is appropriate.

**Required subsections:**
- Problem statement (1-2 paragraphs)
- Scope boundaries (in-scope / out-of-scope table)
- Key constraints (technical, regulatory, organizational)
- Strategic positioning (how this fits the broader architecture)
- MVP vs future scope (what ships first vs later)

**Format requirements:**
- Prose for problem statement and strategic positioning
- Table for scope boundaries and constraints
- Keep to 1 page max

**Common mistakes:**
- Writing too much — this is a summary, not the full document
- Mixing solution details into the problem statement
- Omitting out-of-scope items, leading to scope creep
- Failing to distinguish MVP from future phases

**Example:**

| Category | In Scope | Out of Scope |
|----------|----------|--------------|
| Data ingestion | Real-time event streaming | Batch file import |
| Storage | Hot storage (30 days) | Cold archive |
| Auth | Service-to-service mTLS | End-user SSO |

---

## Section 2: Interfaces

**Purpose:** Define every API contract with typed schemas so that client code, contract tests, and mock servers can be generated automatically.

**Required subsections:**
- API inventory table (endpoint, method, auth, rate limit)
- Request/response schemas per endpoint (typed JSON with field names, types, required/optional)
- Error code catalog (code, meaning, retry guidance)
- Authentication model (mechanism, token format, scopes)

**Format requirements:**
- Full typed schemas for every request and response body
- Field-level detail: name, type, required/optional, constraints, example value
- Error codes as a table, not prose

**Common mistakes:**
- Describing APIs in prose ("the client sends a request with the session ID")
- Omitting error responses — only documenting the happy path
- Missing authentication details on individual endpoints
- Not specifying field types or constraints

**Example:**

| Endpoint | Method | Auth | Rate Limit | Description |
|----------|--------|------|------------|-------------|
| /v1/events | POST | Bearer token | 100 req/min | Ingest event batch |
| /v1/events/{id} | GET | Bearer token | 500 req/min | Retrieve single event |

---

## Section 3: Data Flows

**Purpose:** Document how data moves through the system with numbered steps, explicit payloads at each step, and formal state transition tables.

**Required subsections:**
- Primary data flow (numbered steps with component, action, input, output)
- State transition tables for any stateful processing
- Mermaid sequence or flow diagrams
- Error/alternative flows

**Format requirements:**
- Numbered steps table with columns: Step, Component, Action, Input, Output
- State machines as formal tables: Current State, Trigger, Guard, Next State, Action
- Mermaid diagrams for visual representation

**Common mistakes:**
- Describing flows in prose paragraphs instead of numbered steps
- Omitting payloads — saying "sends data" without specifying what data
- Drawing diagrams without accompanying structured tables
- Ignoring error flows and only documenting the happy path

**Example:**

| Step | Component | Action | Input | Output |
|------|-----------|--------|-------|--------|
| 1 | API Gateway | Authenticate and route | HTTP POST /v1/events + Bearer token | Validated EventBatch |
| 2 | Ingestion Service | Validate schema | EventBatch | ValidatedEvents[] + RejectedEvents[] |
| 3 | Queue | Buffer for processing | ValidatedEvents[] | Queued message ID |

---

## Section 4: Data Model

**Purpose:** Define all data schemas, entity relationships, and storage engine choices in a format that can generate migration scripts and model code.

**Required subsections:**
- Entity definitions (as DDL or structured tables with column, type, constraints)
- Entity relationship summary (which entities reference which)
- Storage engine choices (engine, rationale, retention policy)
- Index strategy (index name, columns, type, purpose)

**Format requirements:**
- DDL or structured tables — not prose descriptions
- Every field must have: name, type, nullable, default, constraints
- Relationships must specify cardinality (1:1, 1:N, M:N)

**Common mistakes:**
- Describing the data model in prose ("events have a timestamp and a type")
- Omitting index strategy — leads to performance problems
- Not specifying storage engine or retention policy
- Missing constraints (unique, foreign key, check)

**Example:**

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|-------------|
| id | UUID | No | gen_random_uuid() | PRIMARY KEY |
| tenant_id | UUID | No | — | FOREIGN KEY → tenants(id) |
| event_type | VARCHAR(50) | No | — | CHECK (event_type IN ('page_view','click','custom')) |
| created_at | TIMESTAMPTZ | No | now() | — |

---

## Section 5: Configuration

**Purpose:** Enumerate every configuration parameter as a structured table so that config validation code, Helm values, and environment variable documentation can be generated.

**Required subsections:**
- Configuration parameter table (name, type, default, valid range, consuming component)
- Environment-specific overrides (dev, staging, prod)
- Secret parameters (flagged separately, with rotation requirements)

**Format requirements:**
- Every parameter in a table row — no prose lists
- Include type, default value, valid range/options, and which component uses it
- Flag secrets distinctly from non-secret configuration

**Common mistakes:**
- Listing configs as bullet points without types or defaults
- Omitting valid ranges — leading to invalid config values in production
- Not distinguishing secrets from regular config
- Missing the consuming component — unclear who uses what

**Example:**

| Name | Type | Default | Valid Range | Component | Secret |
|------|------|---------|-------------|-----------|--------|
| BATCH_SIZE | integer | 1000 | 100-50000 | Ingestion Service | No |
| FLUSH_INTERVAL_MS | integer | 5000 | 1000-30000 | Ingestion Service | No |
| DB_PASSWORD | string | — | — | Storage Writer | Yes |

---

## Section 6: Deployment Topology

**Purpose:** Define the deployment architecture in enough detail to generate Kubernetes manifests, Helm charts, and Terraform modules.

**Required subsections:**
- Service inventory (service name, replicas, resource requests/limits, namespace)
- Namespace strategy
- Scaling rules (metric, threshold, min/max replicas)
- Network topology (ingress, service mesh, DNS)
- GitOps flow (repo structure, promotion pipeline)

**Format requirements:**
- Services as a table with resource specifications
- Scaling rules as a table with metric, threshold, and replica range
- Network policies as structured rules, not prose

**Common mistakes:**
- Describing deployment in prose without specifying resource limits
- Omitting scaling rules — defaults to no autoscaling
- Not specifying namespace strategy or network policies
- Missing the GitOps promotion flow

**Example:**

| Service | Replicas | CPU Request | CPU Limit | Memory Request | Memory Limit | Namespace |
|---------|----------|-------------|-----------|----------------|--------------|-----------|
| ingestion-api | 3-10 | 500m | 2000m | 512Mi | 2Gi | data-pipeline |
| storage-writer | 2-5 | 1000m | 4000m | 1Gi | 4Gi | data-pipeline |

---

## Section 7: Security & Compliance

**Purpose:** Document the threat model, trust boundaries, authentication/authorization flows, and secret handling so that security tests and RBAC configs can be generated.

**Required subsections:**
- STRIDE threat model table (threat category, threat, component, mitigation, status)
- Trust boundary diagram or table
- Authentication flow (step-by-step)
- Authorization model (roles, permissions, resources)
- Secret inventory (secret name, rotation frequency, storage mechanism)

**Format requirements:**
- STRIDE as a formal table — one row per identified threat
- Auth flows as numbered steps, not prose
- RBAC as a permission matrix table

**Common mistakes:**
- Writing "we use TLS" without specifying trust boundaries
- Omitting the STRIDE analysis entirely
- Describing auth in prose instead of step-by-step flows
- Not inventorying secrets or specifying rotation requirements

**Example:**

| Category | Threat | Component | Mitigation | Status |
|----------|--------|-----------|------------|--------|
| Spoofing | Forged API tokens | API Gateway | mTLS + JWT validation with key rotation | Implemented |
| Tampering | Modified event payloads | Ingestion Service | Schema validation + HMAC signature | Planned |
| Info Disclosure | Leaked PII in logs | All services | Log scrubbing filter + audit policy | In Progress |

---

## Section 8: Failure Modes

**Purpose:** Enumerate every failure scenario in a structured table so that chaos tests, alerting rules, and operational runbooks can be generated.

**Required subsections:**
- Failure mode table (ID, failure, trigger, behavior, detection, mitigation, recovery, severity)
- Dependency failure matrix (which failures cascade to which components)
- Degraded mode definitions (what the system does when partially failed)

**Format requirements:**
- Every failure as a table row with all columns filled
- Severity levels: Critical, High, Medium, Low
- Each failure must have detection AND mitigation — not just the failure description

**Common mistakes:**
- Listing failures as bullet points without detection or mitigation
- Only covering infrastructure failures — missing application-level failures
- Omitting cascade effects between components
- Not defining degraded mode behavior

**Example:**

| ID | Failure | Trigger | Behavior | Detection | Mitigation | Recovery | Severity |
|----|---------|---------|----------|-----------|------------|----------|----------|
| F1 | Queue full | Burst traffic exceeding drain rate | New events rejected with 503 | Queue depth > 80% threshold | Autoscale consumers, backpressure to API | Scale consumers, drain queue | High |
| F2 | Schema registry down | Registry service crash | Events accepted but not validated | Health check failure | Local schema cache (TTL 1h) | Restart registry, cache refresh | Medium |

---

## Section 9: Capacity Model

**Purpose:** Define parameterized formulas with named variables, units, defaults, and ranges so that load test scripts and capacity calculators can be generated.

**Required subsections:**
- Variable table (variable, description, unit, default, range)
- Throughput formulas (with worked examples)
- Latency model (p50, p95, p99 targets and formulas)
- Resource sizing (CPU, memory, storage per tier)
- Tier definitions (small, medium, large with variable values)

**Format requirements:**
- Every variable in a table with unit, default, and valid range
- Formulas written out with variable substitution shown
- Worked examples with actual numbers

**Common mistakes:**
- Stating capacity as fixed numbers ("we handle 10K events/sec") without showing how
- Omitting units on variables
- Not providing ranges — only defaults
- Missing tier sizing for different deployment scales

**Example:**

| Variable | Description | Unit | Default | Range |
|----------|-------------|------|---------|-------|
| N_tenants | Active tenant count | tenants | 50 | 10-500 |
| E_tenant | Events per tenant per minute | events/min | 200 | 50-2000 |

Formula: `Total_EPS = N_tenants * E_tenant / 60`
Default: `50 * 200 / 60 = 167 EPS`
Max: `500 * 2000 / 60 = 16,667 EPS`

---

## Section 10: Test Scenarios

**Purpose:** Define a structured test matrix so that test code, test data generators, and CI pipeline configs can be generated.

**Required subsections:**
- Test scenario matrix (ID, scenario, type, preconditions, input, expected output, pass criteria)
- Coverage mapping (which scenarios cover which interfaces and failure modes)
- Test data requirements (what data is needed, how to generate it)

**Format requirements:**
- Every scenario as a table row — not prose descriptions
- Test type specified: unit, integration, e2e, chaos, performance
- Explicit pass criteria — not "should work correctly"

**Common mistakes:**
- Describing tests in prose paragraphs
- Only covering happy-path scenarios
- Vague pass criteria ("verify it works")
- Not mapping tests to interfaces or failure modes

**Example:**

| ID | Scenario | Type | Preconditions | Input | Expected Output | Pass Criteria |
|----|----------|------|---------------|-------|-----------------|---------------|
| T1 | Valid event batch | Integration | Auth token valid, service running | POST /v1/events with 100 valid events | 200 OK, accepted: 100 | accepted == input count |
| T2 | Oversized payload | Integration | Auth token valid | POST /v1/events with 11KB payload | 413 Payload Too Large | HTTP 413, body not persisted |
| T3 | Queue full backpressure | Chaos | Queue at 95% capacity | POST /v1/events | 503 Service Unavailable | HTTP 503, no data loss |

---

## Section 11: Operational Lifecycle

**Purpose:** Document provisioning, upgrade, rollback, secret rotation, and deprovisioning as numbered steps so that runbooks and automation scripts can be generated.

**Required subsections:**
- Provisioning steps (new environment setup)
- Upgrade procedure (rolling update, blue-green, canary)
- Rollback procedure (how to revert, decision criteria)
- Secret rotation procedure (per-secret steps)
- Deprovisioning steps (teardown and data cleanup)

**Format requirements:**
- Every procedure as numbered steps with responsible component
- Include rollback decision criteria (what metrics trigger rollback)
- Secret rotation must reference secrets from section 5

**Common mistakes:**
- Describing operations in prose instead of numbered steps
- Omitting rollback procedures
- Not specifying who or what executes each step
- Skipping deprovisioning — leads to orphaned resources

**Example:**

**Upgrade Procedure:**

| Step | Action | Component | Validation | Rollback Trigger |
|------|--------|-----------|------------|------------------|
| 1 | Deploy canary (10% traffic) | ArgoCD | Error rate < 0.1% for 10 min | Error rate > 0.5% |
| 2 | Increase to 50% traffic | ArgoCD | Latency p99 < 500ms for 10 min | p99 > 1000ms |
| 3 | Full rollout (100%) | ArgoCD | All health checks green for 15 min | Any health check failure |

---

## Section 12: Risks & Decisions

**Purpose:** Capture architecture decisions in ADR format and maintain a risk register so that decision logs and risk tracking can be generated.

**Required subsections:**
- Architecture Decision Records (using ADR format — see `adr-writer` skill)
- Risk register table (ID, risk, probability, impact, mitigation, owner, status)

**Format requirements:**
- ADRs with: status, context, decision, options considered (table), consequences
- Risk register as a table with probability and impact ratings
- Each risk must have a mitigation and an owner

**Common mistakes:**
- Recording decisions without context or alternatives considered
- Missing the risk register entirely
- Not linking decisions to the specific sections they affect
- Omitting risk owners and mitigation status

**Example:**

| ID | Risk | Probability | Impact | Mitigation | Owner | Status |
|----|------|-------------|--------|------------|-------|--------|
| R1 | Event volume exceeds capacity model | Medium | High | Autoscaling + backpressure + overflow to S3 | Platform team | Mitigated |
| R2 | Schema registry single point of failure | Low | High | Local cache + multi-replica deployment | Infra team | Accepted |

---

## Section 13: Phasing

**Purpose:** Define MVP scope, phases, and deferred items so that sprint plans and backlog structures can be generated.

**Required subsections:**
- Phase summary table (phase, scope, target date, dependencies)
- MVP feature list (explicit in/out/deferred)
- Phase dependency matrix (which phases depend on which)
- Deferred items with rationale

**Format requirements:**
- Features categorized as MVP / Phase 2 / Phase 3 / Deferred
- Dependencies between phases explicitly stated
- Each deferred item must have a rationale for deferral

**Common mistakes:**
- Not defining MVP explicitly — everything appears equally important
- Deferred items without rationale — they get lost or re-debated
- Missing dependencies between phases — leads to blocked work
- Phasing that contradicts the data flows (MVP depends on Phase 2 component)

**Example:**

| Feature | Phase | Dependency | Rationale |
|---------|-------|------------|-----------|
| Real-time event ingestion | MVP | None | Core value proposition |
| Event replay API | Phase 2 | MVP storage | Requires stable storage layer |
| Multi-region replication | Phase 3 | Phase 2 replay | Needs replay for consistency |
| Batch file import | Deferred | — | Low customer demand, high effort |

---

## Section 14: Glossary

**Purpose:** Define domain-specific and technical terms so that all readers (human and AI) share a common vocabulary. This section is essential for AI consumption — LLMs need unambiguous term definitions to generate consistent artifacts. Aligns with arc42 §12.

**Required subsections:**
- Term definition table (Term, Definition, Context/Usage)
- Acronyms and abbreviations
- Domain-specific jargon that might be ambiguous

**Format requirements:**
- Alphabetically sorted table with Term, Definition, and optional Context columns
- Every acronym used in the document must appear here
- Definitions must be self-contained (no "see above" references)
- Include both domain terms (business concepts) and technical terms (protocols, tools)

**Common mistakes:**
- Omitting the glossary entirely — the most common gap across all architecture documents
- Defining terms inconsistently across sections (e.g., "tenant" means different things in different sections)
- Missing acronyms — readers (and AI) shouldn't have to guess what DPOP, HEC, or RLS means
- Overly technical definitions that non-engineers can't understand
- Not including terms that are obvious to the author but not to a new team member

**Example:**

| Term | Definition | Context |
|------|-----------|---------|
| CASB | Cloud Access Security Broker — software that monitors and controls access to cloud SaaS applications | Product category |
| CEL | Common Expression Language — Google's sandboxed expression language used for evaluating SSPM rules | Sky rule evaluation engine |
| Horizon | Global control plane of the Offline CASB platform. Stores configuration and metadata only, no customer PII. | Architecture component |
| PII | Personally Identifiable Information — data that can identify an individual (email, name, IP address) | Data classification |
| RLS | Row-Level Security — PostgreSQL feature that enforces per-tenant data isolation at the database query level | Tenant isolation mechanism |
| Sky | Regional data plane of the Offline CASB platform. Processes and stores all customer SaaS data within the designated region. | Architecture component |
| SSPM | SaaS Security Posture Management — continuous assessment of SaaS application security configurations against best practices | Product capability |

**Why this matters for AI:** When `code-scaffold-generator` produces code, it needs to know that "Sky" is a namespace prefix, not a generic term. When `test-plan-generator` creates test cases, it needs to know that "RLS" means database-level isolation, not application-level filtering. The glossary is the shared vocabulary that makes all generated artifacts consistent.
