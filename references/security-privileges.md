# PostgreSQL Privileges and Role Management

**Impact: HIGH** -- Least-privilege access prevents accidental data exposure and limits blast radius

---

## 1. Role Hierarchy

```sql
-- Create roles for different access levels
CREATE ROLE app_readonly;
CREATE ROLE app_readwrite;
CREATE ROLE app_admin;

-- Grant hierarchy: admin inherits readwrite inherits readonly
GRANT app_readonly TO app_readwrite;
GRANT app_readwrite TO app_admin;

-- Create login users that inherit role privileges
CREATE USER api_service WITH LOGIN PASSWORD 'secret' IN ROLE app_readwrite;
CREATE USER analytics_service WITH LOGIN PASSWORD 'secret' IN ROLE app_readonly;
```

## 2. Table-Level Grants

```sql
-- Readonly: SELECT only
GRANT SELECT ON ALL TABLES IN SCHEMA public TO app_readonly;

-- Readwrite: CRUD operations
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_readwrite;

-- Admin: DDL + CRUD
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO app_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO app_admin;

-- Apply to future tables too
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO app_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_readwrite;
```

## 3. Column-Level Grants

```sql
-- Allow viewing orders but not the payment details
GRANT SELECT (id, customer_id, status, created_at) ON orders TO app_readonly;
-- Deny: GRANT SELECT on payment_method, card_last_four intentionally omitted
```

## 4. Schema-Level Grants

```sql
-- Restrict access to specific schemas
GRANT USAGE ON SCHEMA public TO app_readonly;
GRANT USAGE ON SCHEMA analytics TO app_readonly;

-- Deny access to internal schemas
REVOKE ALL ON SCHEMA internal FROM PUBLIC;
GRANT USAGE ON SCHEMA internal TO app_admin;
```

## 5. Revoking Privileges

```sql
-- Revoke specific privileges
REVOKE DELETE ON ALL TABLES IN SCHEMA public FROM app_readwrite;

-- Revoke the default PUBLIC privileges on new databases
REVOKE ALL ON DATABASE mydb FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;  -- PostgreSQL 15+ does this by default
```

## 6. Auditing Current Grants

```sql
-- View all table grants
SELECT grantee, table_schema, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE table_schema = 'public'
ORDER BY grantee, table_name, privilege_type;

-- View role memberships
SELECT r.rolname AS role, m.rolname AS member
FROM pg_auth_members am
JOIN pg_roles r ON r.oid = am.roleid
JOIN pg_roles m ON m.oid = am.member;
```

## References
- [PostgreSQL GRANT](https://www.postgresql.org/docs/current/sql-grant.html)
- [PostgreSQL Role Attributes](https://www.postgresql.org/docs/current/role-attributes.html)
- [Default Privileges](https://www.postgresql.org/docs/current/sql-alterdefaultprivileges.html)
