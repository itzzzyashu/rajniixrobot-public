import sys
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker

from RajniiRobot import BOT_NAME, LOGGER, SQL_DATABASE

BASE = declarative_base()
engine = None


def start() -> scoped_session:
    global engine
    # ✅ FIX: Added pool recovery params to prevent stale SSL handshake timeouts
    engine = create_engine(
        SQL_DATABASE,
        client_encoding="utf8",
        pool_pre_ping=True,       # Verifies connection viability before running queries
        pool_recycle=300,         # Recycle connections every 5 minutes
        pool_size=10,             # Keep baseline pool size controlled
        max_overflow=20,          # Allow temporary burst overhead allocations
    )
    LOGGER.info(f"[{BOT_NAME}] | Postgre SQL Connecting to database with Pre-Ping validation pools...")
    BASE.metadata.create_all(bind=engine)
    return scoped_session(sessionmaker(bind=engine, autoflush=True))


try:
    SESSION: scoped_session = start()
except Exception as e:
    LOGGER.exception(f"[{BOT_NAME}] | Postgre SQL Failed to connect due to {e}")
    sys.exit()

LOGGER.info(f"[{BOT_NAME}] | Postgre SQL Connection successful, session started.")