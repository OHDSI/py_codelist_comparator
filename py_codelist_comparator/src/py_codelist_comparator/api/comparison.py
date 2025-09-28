import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.session import get_db_session
from ..repositories.concept_set_repository import ConceptSetRepository
from ..dependencies import get_concept_set_repository
from ..logic.comparison_logic import compare_n_way_concept_sets
from ..schemas import ConceptSet as ConceptSetSchema, ConceptSetCreate
from ..models import NWayComparisonResult

router = APIRouter()


@router.post("/concept-sets", response_model=ConceptSetSchema, status_code=201)
async def create_concept_set(
    concept_set_in: ConceptSetCreate,
    db: AsyncSession = Depends(get_db_session),
    repo: ConceptSetRepository = Depends(get_concept_set_repository),
) -> ConceptSetSchema:
    """
    Create a new concept set in the database.
    """
    db_concept_set = await repo.create_concept_set(
        db_session=db, concept_set_in=concept_set_in
    )
    await db.commit()

    # Eagerly load all attributes needed for the response model before the
    # session scope ends. This prevents 'MissingGreenlet' errors during serialization.
    await db.refresh(db_concept_set)
    await db.refresh(db_concept_set, attribute_names=["items"])

    # Manually validate to the Pydantic schema while the object is still live
    # in the session, then return the schema object.
    return ConceptSetSchema.model_validate(db_concept_set)


@router.post("/compare/n-way", response_model=NWayComparisonResult)
async def compare_n_way(
    neutral_ids: List[uuid.UUID],
    db: AsyncSession = Depends(get_db_session),
    repo: ConceptSetRepository = Depends(get_concept_set_repository),
) -> NWayComparisonResult:
    """
    Compares N concept sets stored in the database based on their neutral IDs.

    The request body should be a JSON list of neutral_id strings.
    """
    if len(neutral_ids) < 2:
        raise HTTPException(
            status_code=400,
            detail="At least two concept set neutral_ids are required for comparison.",
        )

    concept_sets = await repo.get_concept_sets_by_neutral_ids(
        db_session=db, neutral_ids=neutral_ids
    )

    # Verify that all requested concept sets were found
    found_ids = {cs.neutral_id for cs in concept_sets}
    missing_ids = [nid for nid in neutral_ids if nid not in found_ids]

    if missing_ids:
        raise HTTPException(
            status_code=404,
            detail=f"Concept sets with the following neutral_ids were not found: {missing_ids}",
        )

    return compare_n_way_concept_sets(concept_sets)
