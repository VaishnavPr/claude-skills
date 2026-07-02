# MPOP Architecture Diagrams

These diagrams can be rendered in:
- GitHub (native support)
- VS Code with Mermaid extension
- [mermaid.live](https://mermaid.live)
- Any Markdown viewer with Mermaid support

---

## 1. System Block Diagram

```mermaid
flowchart TB
    subgraph Portal["Management Portal"]
        MA[mgmt-apps<br/>Django API<br/>Multi-tenant SaaS]
    end
    
    subgraph Telemetry["Telemetry & Identity"]
        AS[agentsmith<br/>Rust/Axum<br/>Logs & Crashes]
        DS[darkseid<br/>Go<br/>Login Service]
    end
    
    subgraph Config["Configuration Sync"]
        CS[configsentry<br/>Django/Celery<br/>Config Distribution]
    end
    
    subgraph MPOP_Orch["mgmtorch — MPOP-side"]
        MP[Mpop Proxy<br/>Port 8890<br/>nginx mTLS :8443]
    end
    
    subgraph DPOP_Orch["mgmtorch — DPOP-side"]
        DG[DPOP Gateway<br/>Port 8899<br/>Private POP only]
        NA[Node Agent<br/>WebSocket Client]
    end
    
    subgraph Agent["Agent Infrastructure"]
        AGS[agent/server<br/>WebSocket Server<br/>Port 8888]
        EC[eaaclient<br/>Electron + Go<br/>Desktop App]
    end
    
    subgraph Packages["Package Management"]
        VM[vmpkgmgr<br/>Celery Workers<br/>VM/Container Packages]
    end
    
    MA -->|REST API| AS
    MA -->|REST API| DS
    MA -->|RabbitMQ/Celery| CS
    MA -->|Celery Tasks| VM
    MP -->|"RabbitMQ (dpop.sentry.* queues)"| CS
    CS -->|"RabbitMQ reply queue"| MP
    MP <-->|"WebSocket mTLS (Cloud/Public POP)"| NA
    NA <-->|"WebSocket mTLS (Private POP)"| DG
    MA -->|RabbitMQ/Celery| AGS
    AGS <-->|WebSocket| EC
    
    style MA fill:#4a90d9,color:#fff
    style CS fill:#50c878,color:#fff
    style AS fill:#ff6b6b,color:#fff
    style DS fill:#ff6b6b,color:#fff
    style DG fill:#ffa500,color:#fff
    style MP fill:#ffa500,color:#fff
    style AGS fill:#9b59b6,color:#fff
    style VM fill:#50c878,color:#fff
```

---

## 2. CI/CD Test Pipeline Flow

Based on `docker-compose-ci-test.yml`:

```mermaid
flowchart LR
    subgraph Infrastructure["Infrastructure Services"]
        PG[(PostgreSQL 15<br/>postgres_db)]
        RD[(Redis 6.2<br/>redis)]
        RMQ[(RabbitMQ 3.8<br/>rmq)]
    end
    
    subgraph Tests["Test Services"]
        T1[test<br/>Non-FIPS<br/>pytest -n auto]
        T2[test_fips<br/>FIPS Mode<br/>pytest]
        T3[test_cmms<br/>CMMS Tests<br/>pytest -n auto]
    end
    
    PG -->|healthy| T1
    PG -->|healthy| T2
    PG -->|healthy| T3
    RD -->|healthy| T1
    RD -->|healthy| T2
    RD -->|healthy| T3
    RMQ -->|healthy| T1
    RMQ -->|healthy| T2
    RMQ -->|healthy| T3
    
    style PG fill:#336791,color:#fff
    style RD fill:#dc382d,color:#fff
    style RMQ fill:#ff6600,color:#fff
    style T1 fill:#4a90d9,color:#fff
    style T2 fill:#50c878,color:#fff
    style T3 fill:#9b59b6,color:#fff
```

---

## 3. Test Execution Sequence

```mermaid
sequenceDiagram
    autonumber
    participant CI as CI Pipeline
    participant PG as PostgreSQL
    participant RD as Redis
    participant RMQ as RabbitMQ
    participant Test as Test Container

    CI->>PG: Start postgres_db
    CI->>RD: Start redis
    CI->>RMQ: Start rmq
    
    loop Health Checks
        PG-->>CI: pg_isready ✓
        RD-->>CI: redis-cli ping ✓
        RMQ-->>CI: rabbitmq-diagnostics ping ✓
    end
    
    CI->>Test: Start test service
    Test->>Test: manage.py check
    Test->>PG: manage.py makemigrations
    Test->>PG: manage.py migrate
    Test->>Test: loadconfigtemplates
    Test->>Test: pytest -n auto --dist loadgroup
    Test-->>CI: Test Results
```

---

## 4. Request Flow (User → DPOP Node, Cloud/Public POP)

```mermaid
sequenceDiagram
    autonumber
    participant User as User/Admin
    participant MA as mgmt-apps<br/>(Django)
    participant CS as configsentry<br/>(Celery)
    participant MP as mpopproxy<br/>(MPOP-side)
    participant NA as nodeagent<br/>(DPOP-side)

    User->>MA: REST API Request
    MA->>MA: Validate tenant_id
    MA->>CS: Queue config task (RabbitMQ)
    CS->>CS: Process configuration
    CS->>MP: RabbitMQ reply queue
    MP->>NA: WebSocket (mTLS via nginx :8443→:8890)
    NA-->>MP: Config status / app status
    MP-->>CS: RabbitMQ (dpop.sentry.config.rpc.app)
    CS-->>MA: Task complete
    MA-->>User: Response
```

> **Note:** For Private POP deployments, `nodeagent` connects to `dpopgateway` (port 8899)
> instead of `mpopproxy`. `dpopgateway` handles config state locally via Postgres + Redis
> and has **no** RabbitMQ / configsentry dependency.

---

## 4b. Request Flow (User → Connector Agent)

```mermaid
sequenceDiagram
    autonumber
    participant User as User/Admin
    participant MA as mgmt-apps<br/>(Django)
    participant AS as agent/server<br/>(WebSocket :8888)
    participant AC as Agent Client<br/>(Connector)

    User->>MA: REST API Request (agent command)
    MA->>AS: RabbitMQ (agent command)
    AS->>AC: WebSocket (forward to connector)
    AC-->>AS: Acknowledgment
    AS-->>MA: Status via RabbitMQ
    MA-->>User: Response
```

---

## 5. Multi-Tenant Database Flow

```mermaid
flowchart TB
    subgraph Request["Incoming Request"]
        REQ[API Request<br/>with tenant_id]
    end
    
    subgraph Django["mgmt-apps (Django)"]
        MW[Middleware<br/>Extract tenant_id]
        RR[PinningReplicaRouter]
    end
    
    subgraph Database["PostgreSQL"]
        M[(Master<br/>Read/Write)]
        R1[(Replica 1<br/>Read Only)]
        R2[(Replica 2<br/>Read Only)]
    end
    
    REQ --> MW
    MW --> RR
    RR -->|Write| M
    RR -->|Read| R1
    RR -->|Read| R2
    M -.->|Replication| R1
    M -.->|Replication| R2
    
    style M fill:#336791,color:#fff
    style R1 fill:#5a9bd4,color:#fff
    style R2 fill:#5a9bd4,color:#fff
```

---

## 6. Message Queue Architecture

```mermaid
flowchart LR
    subgraph Producers["Producers"]
        MA[mgmt-apps]
        MP[mpopproxy<br/>MPOP-side]
    end
    
    subgraph MgmtQueues["mgmt-apps Queues"]
        Q1[adminmgrQ]
        Q2[configmgrQ<br/>max_priority=10]
        Q3[commgrQ]
        Q6[agentmgrQ]
        Q7[directoryQ]
        Q8[mgmt.notify]
        Q9[pop.sync]
        Q10[matrixQ / indexQ]
        Q11[adminmgr.app.validate<br/>adminmgr.idp.validate]
    end
    
    subgraph VmpkgQueues["vmpkgmgr Queues"]
        Q4[vmpkmgr.rpc.ami]
        Q5[vmpkmgr.rpc.ovf]
        Q5b[vmpkmgr.rpc.docker]
    end
    
    subgraph DpopQueues["configsentry Queues (DPOP)"]
        QD1[dpop.sentry.config.rpc.app]
        QD2[dpop.sentry.config.rpc.log]
        QD3[dpop.sentry.debug.rpc]
        QD4[dpop.sentry.stats.rpc]
        QD5[dpop.sentry.health.rpc]
        QD6[dpop.sentry.config.keepalive]
    end
    
    subgraph AgentQueues["configsentry Queues (Agent)"]
        QA1[agent.sentry.config.rpc.agent]
        QA2[agent.sentry.config.rpc.app]
        QA3[agent.kms.sentry.rpc]
    end
    
    subgraph Workers["Celery Workers"]
        W1[mgmt-apps workers]
        W2[vmpkgmgr workers]
        W3[configsentry workers]
    end
    
    subgraph Backend["Results Backend"]
        RD[(Redis)]
    end
    
    MA --> Q1 & Q2 & Q3 & Q6 & Q7 & Q8 & Q9 & Q10 & Q11
    MA --> Q4 & Q5 & Q5b
    MP --> QD1 & QD2 & QD3 & QD4 & QD5 & QD6
    
    Q1 & Q2 & Q3 & Q6 & Q7 & Q8 & Q9 & Q10 & Q11 --> W1
    Q4 & Q5 & Q5b --> W2
    QD1 & QD2 & QD3 & QD4 & QD5 & QD6 --> W3
    QA1 & QA2 & QA3 --> W3
    
    W1 --> RD
    W2 --> RD
    W3 --> RD
    
    style RD fill:#dc382d,color:#fff
    style MP fill:#ffa500,color:#fff
```

---

## 7. FIPS vs Non-FIPS Test Comparison

```mermaid
flowchart TB
    subgraph NonFIPS["test (Non-FIPS)"]
        N1[Dockerfile.u2204]
        N2["uv run --group non-fips"]
        N3[pytest -n auto<br/>Parallel Execution]
    end
    
    subgraph FIPS["test_fips (FIPS Mode)"]
        F1[Dockerfile.u2204.fips]
        F2["uv run --only-group fips"]
        F3[re-encrypt fixtures]
        F4[pytest<br/>Sequential]
    end
    
    subgraph Env["Environment Variables"]
        E1[CRYPTOGRAPHY_OPENSSL_NO_LEGACY=1]
        E2[IS_FIPS_ENABLED=true]
    end
    
    FIPS --> Env
    
    style N1 fill:#4a90d9,color:#fff
    style F1 fill:#50c878,color:#fff
    style E1 fill:#ff6b6b,color:#fff
    style E2 fill:#ff6b6b,color:#fff
```

---

## How to View These Diagrams

1. **GitHub**: Push this file to GitHub - diagrams render automatically
2. **VS Code**: Install "Markdown Preview Mermaid Support" extension
3. **Online**: Copy diagram code to [mermaid.live](https://mermaid.live)
4. **Export**: Use mermaid.live to export as PNG/SVG

