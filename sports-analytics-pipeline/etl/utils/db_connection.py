"""
Database connection management
Provides connection pooling and context managers for PostgreSQL
"""

import psycopg2
from psycopg2 import pool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from typing import Generator
import logging

from etl.utils.config import get_database_config

logger = logging.getLogger(__name__)


class DatabaseConnectionPool:
    """PostgreSQL connection pool singleton"""

    _instance = None
    _pool = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._pool is None:
            config = get_database_config()
            try:
                self._pool = pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=10,
                    user=config.user,
                    password=config.password,
                    host=config.host,
                    port=config.port,
                    database=config.database
                )
                logger.info("Database connection pool created successfully")
            except Exception as e:
                logger.error(f"Failed to create connection pool: {e}")
                raise

    def get_connection(self):
        """Get a connection from the pool"""
        return self._pool.getconn()

    def return_connection(self, conn):
        """Return a connection to the pool"""
        self._pool.putconn(conn)

    def close_all(self):
        """Close all connections in the pool"""
        if self._pool:
            self._pool.closeall()
            logger.info("All database connections closed")


@contextmanager
def get_db_connection():
    """
    Context manager for database connections

    Usage:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM table")
    """
    pool_manager = DatabaseConnectionPool()
    conn = pool_manager.get_connection()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        pool_manager.return_connection(conn)


@contextmanager
def get_db_cursor():
    """
    Context manager for database cursor

    Usage:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM table")
            results = cursor.fetchall()
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            yield cursor
        finally:
            cursor.close()


# SQLAlchemy Engine and Session
_engine = None
_SessionLocal = None


def get_sqlalchemy_engine():
    """Get SQLAlchemy engine singleton"""
    global _engine
    if _engine is None:
        config = get_database_config()
        _engine = create_engine(
            config.connection_string,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
            echo=False
        )
        logger.info("SQLAlchemy engine created")
    return _engine


def get_session_local():
    """Get SQLAlchemy session factory"""
    global _SessionLocal
    if _SessionLocal is None:
        engine = get_sqlalchemy_engine()
        _SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine
        )
    return _SessionLocal


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Context manager for SQLAlchemy sessions

    Usage:
        with get_db_session() as session:
            results = session.execute(query)
    """
    SessionLocal = get_session_local()
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Session error: {e}")
        raise
    finally:
        session.close()


def execute_query(query: str, params: dict = None, fetch: bool = True):
    """
    Execute a SQL query with optional parameters

    Args:
        query: SQL query string
        params: Query parameters (for parameterized queries)
        fetch: Whether to fetch results (SELECT) or not (INSERT/UPDATE/DELETE)

    Returns:
        List of tuples if fetch=True, None otherwise
    """
    with get_db_cursor() as cursor:
        cursor.execute(query, params or {})
        if fetch:
            return cursor.fetchall()
        return None


def execute_many(query: str, data: list):
    """
    Execute a query with multiple parameter sets (bulk insert)

    Args:
        query: SQL query string with placeholders
        data: List of tuples/dicts with parameter values
    """
    with get_db_cursor() as cursor:
        cursor.executemany(query, data)
        logger.info(f"Bulk inserted {len(data)} records")


def test_connection():
    """Test database connection"""
    try:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT version();")
            version = cursor.fetchone()
            logger.info(f"Database connection successful: {version[0]}")
            return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False
