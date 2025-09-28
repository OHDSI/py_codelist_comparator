import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from py_codelist_comparator.repositories.concept_set_repository import (
    ConceptSetRepository,
)
from py_codelist_comparator.schemas import ConceptSetCreate, ConceptSetItemCreate
from py_codelist_comparator.database.models import (
    ClinicalIdea,
    Source,
    ClinicalIdeaStatus,
    SourceType,
    OMOPConcept,
)


@pytest.mark.asyncio
async def test_create_concept_set(db_session: AsyncSession):
    """
    Test creating a concept set with items in the repository.
    """
    # Arrange
    idea = ClinicalIdea(
        name="Test Idea",
        clinical_description="...",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Test Source", type=SourceType.HUMAN)
    concept = OMOPConcept(concept_id=123, concept_name="...", vocabulary_id="...")
    db_session.add_all([idea, source, concept])
    # Flush to assign IDs without committing the transaction
    await db_session.flush()

    repo = ConceptSetRepository()
    concept_set_in = ConceptSetCreate(
        clinical_idea_id=idea.id,
        source_id=source.id,
        items=[
            ConceptSetItemCreate(
                concept_id=concept.concept_id, include_descendants=True
            )
        ],
    )

    # Act
    db_concept_set = await repo.create_concept_set(
        db_session=db_session, concept_set_in=concept_set_in
    )
    # Commit everything at the end of the action
    await db_session.commit()

    # Assert
    assert db_concept_set.id is not None
    assert db_concept_set.clinical_idea_id == idea.id
    assert db_concept_set.source_id == source.id
    assert len(db_concept_set.items) == 1
    assert db_concept_set.items[0].concept_id == concept.concept_id
    assert db_concept_set.items[0].include_descendants is True


@pytest.mark.asyncio
async def test_get_concept_set(db_session: AsyncSession):
    """
    Test retrieving a concept set by its ID.
    """
    # Arrange
    idea = ClinicalIdea(
        name="Get Test Idea",
        clinical_description="...",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Get Test Source", type=SourceType.AI)
    concept = OMOPConcept(concept_id=101, concept_name="...", vocabulary_id="...")
    db_session.add_all([idea, source, concept])
    await db_session.flush()

    repo = ConceptSetRepository()
    concept_set_in = ConceptSetCreate(
        clinical_idea_id=idea.id,
        source_id=source.id,
        items=[ConceptSetItemCreate(concept_id=concept.concept_id)],
    )
    created_cs = await repo.create_concept_set(
        db_session=db_session, concept_set_in=concept_set_in
    )
    await db_session.commit()
    created_cs_id = created_cs.id

    # Act
    retrieved_cs = await repo.get_concept_set(
        db_session=db_session, concept_set_id=created_cs_id
    )

    # Assert
    assert retrieved_cs is not None
    assert retrieved_cs.id == created_cs_id
    assert len(retrieved_cs.items) == 1
    assert retrieved_cs.items[0].concept_id == concept.concept_id


@pytest.mark.asyncio
async def test_get_concept_set_by_neutral_id(db_session: AsyncSession):
    """
    Test retrieving a concept set by its neutral ID.
    """
    # Arrange
    idea = ClinicalIdea(
        name="Get Neutral Test Idea",
        clinical_description="...",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Get Neutral Test Source", type=SourceType.AI)
    concept = OMOPConcept(concept_id=102, concept_name="...", vocabulary_id="...")
    db_session.add_all([idea, source, concept])
    await db_session.flush()

    repo = ConceptSetRepository()
    concept_set_in = ConceptSetCreate(
        clinical_idea_id=idea.id,
        source_id=source.id,
        items=[ConceptSetItemCreate(concept_id=concept.concept_id)],
    )
    created_cs = await repo.create_concept_set(
        db_session=db_session, concept_set_in=concept_set_in
    )
    await db_session.commit()
    created_cs_neutral_id = created_cs.neutral_id

    # Act
    retrieved_cs = await repo.get_concept_set_by_neutral_id(
        db_session=db_session, neutral_id=created_cs_neutral_id
    )

    # Assert
    assert retrieved_cs is not None
    assert retrieved_cs.neutral_id == created_cs_neutral_id


@pytest.mark.asyncio
async def test_get_concept_sets_by_neutral_ids_empty(db_session: AsyncSession):
    repo = ConceptSetRepository()
    retrieved_cs_list = await repo.get_concept_sets_by_neutral_ids(
        db_session=db_session, neutral_ids=[]
    )
    assert retrieved_cs_list == []


@pytest.mark.asyncio
async def test_get_concept_sets_by_neutral_ids(db_session: AsyncSession):
    """
    Test retrieving concept sets by a list of neutral IDs, with eager loading.
    """
    # Arrange
    idea = ClinicalIdea(
        name="Get List Test Idea",
        clinical_description="...",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Get List Test Source", type=SourceType.AI)
    c1 = OMOPConcept(concept_id=201, concept_name="c1", vocabulary_id="SNOMED")
    c2 = OMOPConcept(concept_id=202, concept_name="c2", vocabulary_id="SNOMED")
    db_session.add_all([idea, source, c1, c2])
    await db_session.flush()

    repo = ConceptSetRepository()
    cs_in1 = ConceptSetCreate(
        clinical_idea_id=idea.id,
        source_id=source.id,
        items=[ConceptSetItemCreate(concept_id=c1.concept_id)],
    )
    cs_in2 = ConceptSetCreate(
        clinical_idea_id=idea.id,
        source_id=source.id,
        items=[ConceptSetItemCreate(concept_id=c2.concept_id)],
    )

    created_cs1 = await repo.create_concept_set(
        db_session=db_session, concept_set_in=cs_in1
    )
    created_cs2 = await repo.create_concept_set(
        db_session=db_session, concept_set_in=cs_in2
    )
    await db_session.commit()

    created_cs1_neutral_id = created_cs1.neutral_id
    created_cs2_neutral_id = created_cs2.neutral_id

    # Act
    retrieved_cs_list = await repo.get_concept_sets_by_neutral_ids(
        db_session=db_session,
        neutral_ids=[created_cs1_neutral_id, created_cs2_neutral_id],
    )

    # Assert
    assert len(retrieved_cs_list) == 2
    retrieved_ids = {cs.neutral_id for cs in retrieved_cs_list}
    assert {created_cs1_neutral_id, created_cs2_neutral_id} == retrieved_ids
    for cs in retrieved_cs_list:
        assert "items" in cs.__dict__
        assert len(cs.items) > 0
