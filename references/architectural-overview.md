# Akamai EAA Architectural Overview

This document defines the core components of the Enterprise Application Access (EAA) platform and their respective tech stacks. 



## 1. MPOP (Management Point of Presence)
The central management and control plane for the EAA system, deployed primarily on AWS EKS and Linode LKE via Terraform/Helm.
* **mgmt-apps**: The core Django-based management REST API. Handles multi-tenant database isolation.
* **mgmtorch**: Orchestration system (Python/Tornado). Includes `dpopgateway` (WebSocket server for Node Agents) and `mpopproxy` (RabbitMQ relay).
* **configsentry**: Python/Django service using Celery workers to asynchronously process and sync configurations.
* **agentsmith**: Rust-based telemetry service using the Axum framework to collect device logs and crash reports.
* **darkseid**: Go-based identity and login service.
* **vmpkgmgr**: Python/Celery service for building VM/Container packages for deployment.

## 2. DPOP & Proxy (Data Point of Presence)
The distributed edge infrastructure that handles actual user traffic proxying and policy enforcement.
* **bigbang / Cloud Proxy**: C/C++/Lua infrastructure based on Nginx. Uses custom `wapp-modules` and the Tapioca protocol for zero-trust proxying.
* **cm31**: Go-based dynamic DNS and load balancing service. Uses Weighted Round Robin and Least Connections algorithms.
* **hubble**: Go-based monitoring service. Polls Nginx workers via Unix domain sockets (NodeWatch) and aggregates at the POP level (PopWatch).

## 3. IDP (Identity and Policy)
The authorization and authentication brains of the network.
* **policy_engine**: TypeScript/Node.js engine. Evaluates access using the custom "Mortylang" language and communicates decisions via the Zero Trust Protocol (ZTP) using FlatBuffers.
* **titan**: Go-based SCIM 2.0 server. Acts as the central directory store, backed by PostgreSQL and Redis.
* **leda**: Go-based LDAP/AD sync service. Uses a WebSocket client/server model to sync customer directories into `titan` via SCIM.
* **europa**: Python/Tornado SAML 2.0 Service Provider. Integrates with the C-based `lasso` library.
* **callisto-monorepo**: Angular 18 Material Design login portal for end-users.

## 4. Connectors (Customer Premise)
Virtual machines or containers deployed in customer networks to bridge internal apps to the EAA cloud.
* **connector-bootstrapper**: Python service that registers the connector with EPMS and provisions RSA-4096 certificates.
* **zt-config**: Python service that syncs tokens and configuration from EPMS.
* **zt-nginx**: OpenResty/Lua reverse proxy that translates traffic to the internal network.
* **connector-dns-bridge**: Go-based WebSocket server for internal DNS resolution.
* **activation_server**: Go-based gRPC broker for agent activation.

## 5. Portal & UI (Enterprise Center)
The administrative frontend and API gateway.
* **ng-zt-ui**: Primary Angular 19/Nx monorepo frontend for IT administrators.
* **crux**: Java/Spring Boot proxy layer. Intercepts UI requests and transforms them for `mgmt-apps`.
* **leo**: Java/Spring Boot API managing Customer and Contract lifecycles.
* **zt-core**: Java/Spring Boot API orchestrating Zero Trust policies, connectors, and IDP configurations.
* **zt-ucs**: TypeScript/Node.js Unified Client Server tracking device inventory via PostgreSQL JSONB.
