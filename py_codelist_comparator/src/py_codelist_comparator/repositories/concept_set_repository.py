import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..database.models import ConceptSet, ConceptSetItem
from ..schemas import ConceptSetCreate


class ConceptSetRepository:
    async def create_concept_set(
        self, db_session: AsyncSession, *, concept_set_in: ConceptSetCreate
    ) -> ConceptSet:
        # Separate the items from the concept set data
        items_data = concept_set_in.model_dump().pop("items", [])
        concept_set_data = concept_set_in.model_dump(exclude={"items"})

        # Create the ConceptSet instance
        db_concept_set = ConceptSet(**concept_set_data)
        db_session.add(db_concept_set)
        await db_session.flush()  # Flush to get the concept_set_id

        # Create ConceptSetItem instances
        db_items = [
            ConceptSetItem(
                concept_set_id=db_concept_set.id, **item_data
            )
            for item_data in items_data
        ]
        db_session.add_all(db_items)
        await db_session.flush()

        # The relationship on db_concept_set should now be populated
        # because of the flush and SQLAlchemy's identity map.
        # We can refresh to be explicit.
        await db_session.refresh(db_concept_set, attribute_names=["items"])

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
        query = (
            select(ConceptSet)
            .filter(ConceptSet.neutral_id.in_(neutral_ids))
            .options(selectinload(ConceptSet.items))
        )
        result = await db_session.execute(query)
        return list(result.scalars().unique().all())
