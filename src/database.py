"""Database connection and utilities."""

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import SimpleConnectionPool
from contextlib import contextmanager
from typing import Generator, Optional

from src.config import get_config


class Database:
    """Database connection manager with connection pooling."""
    
    _pool: Optional[SimpleConnectionPool] = None
    
    @classmethod
    def initialize(cls, minconn: int = 1, maxconn: int = 10) -> None:
        """Initialize the connection pool."""
        config = get_config()
        cls._pool = SimpleConnectionPool(
            minconn,
            maxconn,
            host=config.DB_HOST,
            port=config.DB_PORT,
            database=config.DB_NAME,
            user=config.DB_USER,
            password=config.DB_PASSWORD
        )
    
    @classmethod
    def close(cls) -> None:
        """Close all connections in the pool."""
        if cls._pool:
            cls._pool.closeall()
            cls._pool = None
    
    @classmethod
    @contextmanager
    def get_connection(cls) -> Generator:
        """Get a connection from the pool (context manager)."""
        if cls._pool is None:
            cls.initialize()
        
        conn = cls._pool.getconn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cls._pool.putconn(conn)
    
    @classmethod
    @contextmanager
    def get_cursor(cls, cursor_factory=RealDictCursor) -> Generator:
        """Get a cursor from a pooled connection (context manager)."""
        with cls.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=cursor_factory)
            try:
                yield cursor
            finally:
                cursor.close()


def execute_schema(schema_file: str = "database/schema.sql") -> None:
    """Execute the schema SQL file to set up the database."""
    with open(schema_file, 'r') as f:
        schema_sql = f.read()
    
    with Database.get_cursor() as cursor:
        cursor.execute(schema_sql)
    
    print(f"Schema from {schema_file} executed successfully.")
