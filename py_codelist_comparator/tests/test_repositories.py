import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from py_codelist_comparator.repositories.concept_set_repository import ConceptSetRepository
from py_codelist_comparator.schemas import ConceptSetCreate
from py_codelist_comparator.database.models import ClinicalIdea, Source, ConceptSet, ClinicalIdeaStatus, SourceType

@pytest.mark.asyncio
async def test_create_concept_set(db_session: AsyncSession):
    """
    Test creating a concept set in the repository and persisting it correctly.
    """
    # Arrange
    idea = ClinicalIdea(name="Test Idea", clinical_description="Test Desc", status=ClinicalIdeaStatus.INGESTION)
    source = Source(name="Test Source", type=SourceType.HUMAN)
    db_session.add_all([idea, source])
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    repo = ConceptSetRepository()
    concept_set_in = ConceptSetCreate(
        clinical_idea_id=idea.id,
        source_id=source.id,
        expression={"items": [{"concept": {"CONCEPT_ID": 123}}]}
    )

    # Act
    db_concept_set = await repo.create_concept_set(db_session=db_session, concept_set_in=concept_set_in)
    await db_session.commit()

    # Refresh all objects needed for assertion after the final commit
    await db_session.refresh(db_concept_set)
    await db_session.refresh(idea)
    await db_session.refresh(source)

    # Assert
    assert db_concept_set.id is not None
    assert db_concept_set.clinical_idea_id == idea.id
    assert db_concept_set.source_id == source.id
    assert db_concept_set.expression["items"][0]["concept"]["CONCEPT_ID"] == 123

@pytest.mark.asyncio
async def test_get_concept_sets_by_neutral_ids(db_session: AsyncSession):
    """
    Test retrieving concept sets by a list of neutral IDs.
    """
    # Arrange: Create all necessary data directly
    idea = ClinicalIdea(name="Test Idea 2", clinical_description="Test Desc 2", status=ClinicalIdeaStatus.INGESTION)
    source = Source(name="Test Source 2", type=SourceType.HUMAN)

    cs1 = ConceptSet(clinical_idea=idea, source=source, expression={"items": [{"concept": {"CONCEPT_ID": 1}}]})
    cs2 = ConceptSet(clinical_idea=idea, source=source, expression={"items": [{"concept": {"CONCEPT_ID": 2}}]})

    db_session.add_all([idea, source, cs1, cs2])
    await db_session.commit()

    # Refresh objects to get their state after commit (e.g., generated neutral_id)
    await db_session.refresh(cs1)
    await db_session.refresh(cs2)

    neutral_ids_to_find = [cs1.neutral_id, cs2.neutral_id]

    # Act
    repo = ConceptSetRepository()
    retrieved_sets = await repo.get_concept_sets_by_neutral_ids(db_session=db_session, neutral_ids=neutral_ids_to_find)

    # Assert
    assert len(retrieved_sets) == 2
    retrieved_ids = {cs.neutral_id for cs in retrieved_sets}
    assert set(neutral_ids_to_find) == retrieved_ids
