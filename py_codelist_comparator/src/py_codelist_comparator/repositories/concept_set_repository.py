import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..database.models import ConceptSet
from ..schemas import ConceptSetCreate


class ConceptSetRepository:
    async def create_concept_set(
        self, db_session: AsyncSession, *, concept_set_in: ConceptSetCreate
    ) -> ConceptSet:
        db_concept_set = ConceptSet(**concept_set_in.model_dump())
        db_session.add(db_concept_set)
        await db_session.flush()
        return db_concept_set

    async def get_concept_set(
        self, db_session: AsyncSession, *, concept_set_id: int
    ) -> Optional[ConceptSet]:
        result = await db_session.execute(
            select(ConceptSet).filter(ConceptSet.id == concept_set_id)
        )
        return result.scalars().first()

    async def get_concept_set_by_neutral_id(
        self, db_session: AsyncSession, *, neutral_id: uuid.UUID
    ) -> Optional[ConceptSet]:
        result = await db_session.execute(
            select(ConceptSet).filter(ConceptSet.neutral_id == neutral_id)
        )
        return result.scalars().first()

    async def get_concept_sets_by_neutral_ids(
        self, db_session: AsyncSession, *, neutral_ids: List[uuid.UUID]
    ) -> List[ConceptSet]:
        if not neutral_ids:
            return []
        result = await db_session.execute(
            select(ConceptSet).filter(ConceptSet.neutral_id.in_(neutral_ids))
        )
        return list(result.scalars().all())
