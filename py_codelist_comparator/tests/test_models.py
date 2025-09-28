import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from py_codelist_comparator.database.models import (
    OMOPConcept,
    ConceptSet,
    ConceptSetItem,
    ClinicalIdea,
    Source,
    ClinicalIdeaStatus,
    SourceType,
)


@pytest.mark.asyncio
async def test_create_omop_concept(db_session: AsyncSession):
    """Test creating a single OMOPConcept."""
    concept = OMOPConcept(
        concept_id=1,
        concept_name="Hypertension",
        vocabulary_id="SNOMED",
        prevalence=0.15,
    )
    db_session.add(concept)
    await db_session.commit()

    retrieved_concept = await db_session.get(OMOPConcept, 1)
    assert retrieved_concept is not None
    assert retrieved_concept.concept_name == "Hypertension"
    assert retrieved_concept.prevalence == 0.15


@pytest.mark.asyncio
async def test_create_concept_set_with_items(db_session: AsyncSession):
    """Test creating a ConceptSet with related ConceptSetItems."""
    # 1. Create prerequisite objects
    clinical_idea = ClinicalIdea(
        name="Essential Hypertension",
        clinical_description="...",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Dr. Smith", type=SourceType.HUMAN)
    db_session.add_all([clinical_idea, source])
    await db_session.flush()

    concept1 = OMOPConcept(
        concept_id=101, concept_name="Concept A", vocabulary_id="SNOMED"
    )
    concept2 = OMOPConcept(
        concept_id=102, concept_name="Concept B", vocabulary_id="SNOMED"
    )
    db_session.add_all([concept1, concept2])
    await db_session.flush()

    # 2. Create the ConceptSet with items
    concept_set = ConceptSet(
        clinical_idea_id=clinical_idea.id,
        source_id=source.id,
        items=[
            ConceptSetItem(concept_id=concept1.concept_id, is_excluded=False),
            ConceptSetItem(concept_id=concept2.concept_id, include_descendants=True),
        ],
    )
    db_session.add(concept_set)
    await db_session.commit()
    await db_session.refresh(concept_set)

    # 3. Verify the relationships by re-fetching the object
    retrieved_set = await db_session.get(ConceptSet, concept_set.id)
    assert retrieved_set is not None
    # Eagerly load the 'items' relationship to prevent lazy load errors
    await db_session.refresh(retrieved_set, attribute_names=["items"])
    assert len(retrieved_set.items) == 2

    # Check item details
    item1 = next(item for item in retrieved_set.items if item.concept_id == 101)
    item2 = next(item for item in retrieved_set.items if item.concept_id == 102)
    assert not item1.is_excluded
    assert not item1.include_descendants
    assert item2.include_descendants

    # Verify back-population
    assert item1.concept_set == retrieved_set
    retrieved_concept1 = await db_session.get(OMOPConcept, 101)
    assert retrieved_concept1 is not None
    await db_session.refresh(retrieved_concept1, attribute_names=["concept_set_items"])
    assert len(retrieved_concept1.concept_set_items) == 1
    assert retrieved_concept1.concept_set_items[0].concept_set_id == retrieved_set.id


@pytest.mark.asyncio
async def test_concept_set_item_cascade_delete(db_session: AsyncSession):
    """Test that deleting a ConceptSet also deletes its ConceptSetItems."""
    # 1. Create data
    clinical_idea = ClinicalIdea(
        name="Diabetes Study",
        clinical_description="...",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="AI Model X", type=SourceType.AI)
    concept = OMOPConcept(
        concept_id=201, concept_name="Diabetes Mellitus", vocabulary_id="SNOMED"
    )
    db_session.add_all([clinical_idea, source, concept])
    await db_session.flush()

    concept_set = ConceptSet(
        clinical_idea_id=clinical_idea.id,
        source_id=source.id,
        items=[ConceptSetItem(concept_id=concept.concept_id)],
    )
    db_session.add(concept_set)
    await db_session.commit()
    await db_session.refresh(concept_set)

    concept_set_id = concept_set.id
    # Verify it exists
    assert (await db_session.get(ConceptSetItem, (concept_set_id, 201))) is not None

    # 2. Delete the parent ConceptSet
    await db_session.delete(concept_set)
    await db_session.commit()

    # 3. Verify items are also deleted
    query = select(ConceptSetItem).where(
        ConceptSetItem.concept_set_id == concept_set_id
    )
    result = await db_session.execute(query)
    items = result.scalars().all()
    assert len(items) == 0
