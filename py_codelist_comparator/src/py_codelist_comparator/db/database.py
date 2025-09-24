"""
This module sets up the asynchronous database connection using SQLAlchemy.

It defines the database engine, the session factory for creating new
database sessions, and the declarative base class for the ORM models.
The database URL is configured via an environment variable for flexibility.
"""

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

# Retrieve the database URL from environment variables.
# The default value is an in-memory SQLite database, useful for testing.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./test.db")

# Create the asynchronous engine.
# `echo=True` can be useful for debugging to see the generated SQL.
async_engine = create_async_engine(DATABASE_URL, echo=False)

# Create a configured "Session" class.
# This is a factory for creating new AsyncSession objects.
AsyncSessionLocal = sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)  # type: ignore

# Create a base class for declarative class definitions.
# All ORM models will inherit from this class.
Base = declarative_base()
