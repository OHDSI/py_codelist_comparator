import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from py_codelist_comparator.database.session import get_db_session


@pytest.mark.asyncio
async def test_get_db_session():
    """
    Test the get_db_session dependency.
    """
    async for session in get_db_session():
        assert isinstance(session, AsyncSession)
        await session.close()
        break  # We only need to check the first yielded session
