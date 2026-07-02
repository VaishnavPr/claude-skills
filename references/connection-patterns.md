# PostgreSQL Connection Patterns

## Overview

This document covers common PostgreSQL connection patterns used across services, based on real implementations in the codebase.

---

## Connection Pooling with psycopg3

### Pool Configuration

```python
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

def create_postgres_connection_pool(
    dbname: str,
    host: str,
    password: str,
    port: int,
    user: str,
    pool_size: int = 5
) -> ConnectionPool:
    """Create a connection pool with automatic health checking."""
    return ConnectionPool(
        min_size=1,
        max_size=pool_size,
        timeout=30,  # Connection acquisition timeout
        open=True,   # Open connections immediately
        check=ConnectionPool.check_connection,
        kwargs={
            "dbname": dbname,
            "host": host,
            "password": password,
            "port": port,
            "user": user,
            "row_factory": dict_row,  # Return results as dicts
        },
    )
```

### Singleton Pattern

```python
_postgres_connection_pool: ConnectionPool | None = None

def init_postgres_connection_pool(config: AppConfiguration) -> ConnectionPool:
    """Initialize pool once, reuse across requests."""
    global _postgres_connection_pool
    if _postgres_connection_pool is not None:
        return _postgres_connection_pool

    _postgres_connection_pool = create_postgres_connection_pool(
        dbname=config.postgres.dbname,
        host=config.postgres.host,
        password=config.postgres.password.get_secret_value(),
        port=config.postgres.port,
        user=config.postgres.user,
        pool_size=config.postgres.connection_pool_size,
    )
    return _postgres_connection_pool

def get_postgres_connection_pool() -> ConnectionPool:
    """Get the initialized pool."""
    if _postgres_connection_pool is None:
        raise RuntimeError("Connection pool not initialized")
    return _postgres_connection_pool
```

---

## Configuration with Pydantic

### Environment-Based Configuration

```python
from pydantic import BaseSettings, Field, SecretStr
from pydantic_settings import SettingsConfigDict

class PostgresConnectionParameters(BaseSettings):
    """PostgreSQL connection configuration from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="APP_POSTGRES_",
        env_parse_none_str="None",
        extra="ignore"
    )

    dbname: str = Field(
        default="mydb",
        description="Database name"
    )
    host: str = Field(
        default="localhost",
        description="PostgreSQL hostname"
    )
    password: SecretStr = Field(
        description="Database password"
    )
    port: int = Field(
        default=5432,
        description="PostgreSQL port"
    )
    user: str = Field(
        description="Database username"
    )
    connection_pool_size: int = Field(
        default=5,
        description="Maximum pool connections"
    )
```

### Environment Variables

```bash
# .env file
APP_POSTGRES_DBNAME=production
APP_POSTGRES_HOST=postgresql-cluster.postgres-operator.svc.cluster.local
APP_POSTGRES_PASSWORD=secret
APP_POSTGRES_PORT=5432
APP_POSTGRES_USER=app_user
APP_POSTGRES_CONNECTION_POOL_SIZE=10
```

---

## Repository Pattern

### Base Repository

```python
from psycopg_pool import ConnectionPool
from functools import wraps
import psycopg

def log_postgres_errors(fn):
    """Decorator to log PostgreSQL errors with diagnostics."""
    @wraps(fn)
    def wrapper(self, *args, **kwargs):
        try:
            return fn(self, *args, **kwargs)
        except psycopg.Error as err:
            logger.error(
                "PostgreSQL error",
                error_message=str(err),
                sqlstate=err.diag.sqlstate,
                severity=err.diag.severity,
                table_name=err.diag.table_name,
            )
            raise
    return wrapper

class BaseRepository:
    def __init__(self, connection_pool: ConnectionPool):
        self._connection_pool = connection_pool

    @log_postgres_errors
    def execute_query(self, query: str, params: dict = None) -> list[dict]:
        """Execute a query and return results as list of dicts."""
        with self._connection_pool.connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()

    @log_postgres_errors
    def execute_command(self, query: str, params: dict = None) -> int:
        """Execute a command and return affected row count."""
        with self._connection_pool.connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                conn.commit()
                return cursor.rowcount
```

### Domain Repository

```python
from typing import Final

GET_CUSTOMER_SQL: Final = """
    SELECT customer_id, name, email, created_at
    FROM customers
    WHERE customer_id = %(customer_id)s
"""

CHECK_EXISTS_SQL: Final = """
    SELECT 1 FROM customers WHERE customer_id = %(customer_id)s
"""

class CustomerRepository(BaseRepository):

    @log_postgres_errors
    def customer_exists(self, customer_id: str) -> bool:
        with self._connection_pool.connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(CHECK_EXISTS_SQL, {"customer_id": customer_id})
                return cursor.fetchone() is not None

    @log_postgres_errors
    def get_customer(self, customer_id: str) -> Customer | None:
        with self._connection_pool.connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(GET_CUSTOMER_SQL, {"customer_id": customer_id})
                row = cursor.fetchone()

        if row is None:
            return None

        return Customer(
            customer_id=row["customer_id"],
            name=row["name"],
            email=row["email"],
            created_at=row["created_at"],
        )

    @log_postgres_errors
    def save_customer(self, customer: Customer) -> None:
        with self._connection_pool.connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO customers (customer_id, name, email, created_at)
                    VALUES (%(customer_id)s, %(name)s, %(email)s, %(created_at)s)
                    ON CONFLICT (customer_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        email = EXCLUDED.email
                    """,
                    customer.to_dict()
                )
                conn.commit()
```

---

## SQLAlchemy ORM Pattern

### Model Definition

```python
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import declarative_base, relationship, Mapped
from sqlalchemy.sql import func
from datetime import datetime
from typing import List

Base = declarative_base()

class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String)
    active = Column(Boolean, default=True)
    metadata = Column(JSONB, default={})
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    orders: Mapped[List["Order"]] = relationship("Order", back_populates="customer")

class Order(Base):
    __tablename__ = "orders"

    order_id = Column(UUID(as_uuid=True), primary_key=True)
    customer_id = Column(String, ForeignKey("customers.customer_id"))
    status = Column(String, default="pending")
    items = Column(JSONB)
    created_at = Column(DateTime(timezone=True), default=func.now())

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="orders")
```

### Database Initialization

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

def init_database(db_uri: str) -> Session:
    """Initialize database connection and create tables."""
    try:
        engine = create_engine(
            db_uri,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,  # Health check connections
        )
        Base.metadata.create_all(engine)
        SessionLocal = sessionmaker(bind=engine)
        return SessionLocal()
    except SQLAlchemyError as e:
        logger.error(f"Database initialization failed: {e}")
        raise

# Usage
db_uri = "postgresql://user:pass@host:5432/dbname"
session = init_database(db_uri)
```

### Upsert Pattern

```python
from sqlalchemy.dialects.postgresql import insert

def upsert_customers(session: Session, customers: list[dict]) -> None:
    """Bulk upsert customers using ON CONFLICT."""
    if not customers:
        return

    stmt = insert(Customer).values(customers)
    stmt = stmt.on_conflict_do_update(
        index_elements=["customer_id"],
        set_={
            "name": stmt.excluded.name,
            "email": stmt.excluded.email,
            "active": stmt.excluded.active,
            "metadata": stmt.excluded.metadata,
            "updated_at": func.now(),
        }
    )

    session.execute(stmt)
    session.commit()
```

---

## Testing Patterns

### Docker-Based Test Fixtures

```python
import pytest
from psycopg_pool import ConnectionPool
import psycopg

# Test database configuration
TEST_DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 5432,
    "user": "postgres",
    "password": "testpass",
    "dbname": "postgres",
}

@pytest.fixture(scope="session")
def test_database_name() -> str:
    """Generate unique test database name."""
    return f"test_db_{uuid.uuid4().hex[:8]}"

@pytest.fixture(scope="session")
def admin_connection():
    """Admin connection for database management."""
    conn = psycopg.connect(**TEST_DB_CONFIG, autocommit=True)
    yield conn
    conn.close()

@pytest.fixture(scope="session")
def initialize_database(admin_connection, test_database_name):
    """Create test database and schema."""
    with admin_connection.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE {test_database_name}")

    # Connect to test database and create schema
    test_conn = psycopg.connect(
        **{**TEST_DB_CONFIG, "dbname": test_database_name},
        autocommit=True
    )
    with test_conn.cursor() as cursor:
        cursor.execute(open("schema.sql").read())
    test_conn.close()

    yield

    # Cleanup
    with admin_connection.cursor() as cursor:
        cursor.execute(f"DROP DATABASE {test_database_name}")

@pytest.fixture(scope="session")
def connection_pool(test_database_name, initialize_database):
    """Connection pool for tests."""
    pool = create_postgres_connection_pool(
        **{**TEST_DB_CONFIG, "dbname": test_database_name},
        pool_size=2
    )
    yield pool
    pool.close()

@pytest.fixture
def clean_database(connection_pool):
    """Clean database between tests."""
    yield

    with connection_pool.connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM orders; DELETE FROM customers;")
            conn.commit()
```

---

## Connection String Formats

### Standard Format

```
postgresql://user:password@host:port/database
```

### With Options

```
postgresql://user:password@host:port/database?sslmode=require&connect_timeout=10
```

### Kubernetes Service

```
postgresql://app_user:secret@postgresql-cluster.postgres-operator.svc.cluster.local:5432/production
```

---

## Best Practices

1. **Use connection pooling** - Never create connections per request
2. **Use parameterized queries** - Prevent SQL injection
3. **Use context managers** - Ensure connections are returned to pool
4. **Configure timeouts** - Avoid hanging connections
5. **Enable SSL in production** - Use `sslmode=require`
6. **Use SecretStr for passwords** - Prevent accidental logging
7. **Log errors with diagnostics** - Include sqlstate and table info
