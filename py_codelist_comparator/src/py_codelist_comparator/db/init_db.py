"""
This script provides functionality to initialize the database schema.

When run directly, it connects to the database defined by the DATABASE_URL
environment variable and creates all tables defined in the ORM models.
"""

import asyncio
import logging

from .database import async_engine, Base
from . import models  # noqa: F401, Ensure all models are imported

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def create_all_tables():
    """
    Connects to the database and creates all tables based on the ORM models.
    """
    logger.info("Connecting to the database...")
    async with async_engine.begin() as conn:
        logger.info("Dropping all existing tables...")
        await conn.run_sync(Base.metadata.drop_all)
        logger.info("Creating all new tables...")
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created successfully.")


if __name__ == "__main__":
    logger.info("Starting database initialization...")
    asyncio.run(create_all_tables())
