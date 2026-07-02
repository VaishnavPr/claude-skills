# Lowercase Identifiers

**Impact: MEDIUM** -- Consistent lowercase identifiers prevent quoting issues and cross-tool compatibility bugs

---

## 1. PostgreSQL Identifier Folding

PostgreSQL folds unquoted identifiers to lowercase. Quoted identifiers preserve case but require quoting everywhere.

Incorrect:
```sql
-- Creates a table with lowercase name "Users" stored as "users"
CREATE TABLE Users (ID serial PRIMARY KEY);
-- But THIS creates a case-sensitive "Users" that requires quotes forever:
CREATE TABLE "Users" ("ID" serial PRIMARY KEY);

-- Now you must always quote:
SELECT "ID" FROM "Users";  -- Works
SELECT ID FROM Users;       -- Also works (refers to lowercase "users", different table!)
```

Correct:
```sql
-- Use lowercase snake_case everywhere
CREATE TABLE users (id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY);
CREATE TABLE order_items (order_id UUID NOT NULL, product_id UUID NOT NULL);

-- No quoting needed, consistent across all tools
SELECT id FROM users;
SELECT order_id FROM order_items;
```

## 2. Common Problems with Mixed Case

```sql
-- ORMs/tools that generate quoted identifiers cause portability issues:
-- ❌ Sequelize/TypeORM might generate: SELECT "createdAt" FROM "Users"
-- ❌ pg_dump output may differ from application queries
-- ❌ psql tab-completion doesn't find "CamelCase" tables

-- Migration tools may create mismatches:
-- Application expects "userId" but PostgreSQL folded to "userid"
```

## 3. Naming Conventions

```sql
-- Tables: plural, lowercase, snake_case
CREATE TABLE order_items (...);    -- ✅
CREATE TABLE OrderItems (...);     -- ❌
CREATE TABLE order_item (...);     -- ⚠️ (singular is acceptable but be consistent)

-- Columns: lowercase, snake_case
ALTER TABLE users ADD COLUMN created_at TIMESTAMPTZ;  -- ✅
ALTER TABLE users ADD COLUMN "createdAt" TIMESTAMPTZ;  -- ❌

-- Indexes: idx_tablename_columns
CREATE INDEX idx_orders_customer_id ON orders(customer_id);  -- ✅

-- Constraints: tablename_description_type
ALTER TABLE users ADD CONSTRAINT users_email_unique UNIQUE (email);  -- ✅
```

## References
- [PostgreSQL Identifiers](https://www.postgresql.org/docs/current/sql-syntax-lexical.html#SQL-SYNTAX-IDENTIFIERS)
