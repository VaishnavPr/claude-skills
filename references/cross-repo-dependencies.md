# Cross-Repository Dependencies and Data Flows



When modifying code in one repository, you must verify the downstream impact on the following communication paths.

## Flow 1: IT Admin Configuration Sync (Control Plane)
When an administrator saves a configuration in the UI, the data travels from the UI down to the customer's on-premise connector.
1.  **ng-zt-ui (Portal)**: Admin clicks "Save". App makes an HTTPS REST call.
2.  **crux (Portal-Backend)**: Acts as an API gateway, authenticates via Pulsar, and proxies the payload.
3.  **zt-core / leo (Portal-Backend)**: Updates local state and forwards configuration state to the legacy backend.
4.  **mgmt-apps (MPOP)**: Saves data into the multi-tenant PostgreSQL DB.
5.  **configsentry (MPOP)**: Celery workers pick up the configuration change via RabbitMQ.
6.  **mgmtorch (MPOP)**: `dpopgateway` pushes the update to active node agents via mTLS-secured WebSockets.
7.  **zt-config (Connector)**: Syncs the final JSON configuration and tokens locally onto the connector appliance.

## Flow 2: End-User Application Access (Data Plane)
How an end-user reaches an internal corporate application.
1.  **User Browser**: Attempts to hit the corporate application URL.
2.  **cm31 (Proxy)**: DNS load balances the request to the healthiest `bigbang` DPOP node.
3.  **bigbang / zt-nginx (DPOP/Connector)**: Nginx intercepts the request.
4.  **callisto-monorepo (IDP)**: If unauthenticated, the user is redirected to the login UI.
5.  **europa (IDP)**: Constructs the SAML AuthN request and validates the SAML response from the Identity Provider.
6.  **policy_engine (IDP)**: Evaluates the request against the configured Mortylang policy. If allowed, generates a ZTP authorization payload.
7.  **Tapioca Protocol**: `bigbang` translates the authorized request via the Tapioca protocol down through the Stitcher to the `zt-nginx` on the Connector, which forwards it to the internal application.

## Flow 3: Identity & Directory Provisioning
How customer AD/LDAP users get synced into the EAA platform.
1.  **Customer Active Directory**: Local directory storing users/groups.
2.  **leda client (Connector)**: Polls the local AD and computes deltas using a local SQLite database.
3.  **leda server (MPOP)**: Receives the deltas over a WebSocket connection.
4.  **titan (IDP)**: Receives SCIM 2.0 API requests from `leda server` to create/update Users and Groups in the global PostgreSQL directory.
5.  **policy_engine (IDP)**: Queries `titan` data to make real-time group-based access decisions.

## Critical Integration Boundaries
If you edit code at these boundaries, you must run integration tests across repos:
* **API Contracts**: Any changes to `mgmt-apps` TastyPie/DRF endpoints require immediate updates to the `crux` Feign clients.
* **Protobufs**: Any changes to gRPC or Protobuf definitions in `agent/server` (MPOP) must be identically compiled in `agent/client` (Connector).
* **Database Migrations**: `zt-ucs` uses Sequelize, `mgmt-apps` uses Django ORM, and `mgmtorch` uses Alembic. Migrations must not break read-replica pinning routers.
