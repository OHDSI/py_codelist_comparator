import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from py_codelist_comparator.database.models import (
    ClinicalIdea,
    Source,
    ClinicalIdeaStatus,
    SourceType,
    OMOPConcept,
)


@pytest.mark.asyncio
async def test_create_concept_set_api(client: AsyncClient, db_session: AsyncSession):
    """
    Test the API for creating a concept set with items.
    """
    # Arrange
    idea = ClinicalIdea(
        name="API Test Idea",
        clinical_description="API Test Desc",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="API Test Source", type=SourceType.AI)
    concept = OMOPConcept(
        concept_id=456, concept_name="Test Concept", vocabulary_id="SNOMED"
    )
    db_session.add_all([idea, source, concept])
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    payload = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "items": [
            {"concept_id": 456, "is_excluded": False, "include_descendants": True}
        ],
    }

    # Act
    response = await client.post("/api/v1/concept-sets", json=payload)

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["clinical_idea_id"] == idea.id
    assert data["source_id"] == source.id
    assert "neutral_id" in data
    assert "items" in data
    assert len(data["items"]) == 1
    assert data["items"][0]["concept_id"] == 456
    assert data["items"][0]["is_excluded"] is False
    assert data["items"][0]["include_descendants"] is True


@pytest.mark.asyncio
async def test_compare_n_way_api(client: AsyncClient, db_session: AsyncSession):
    """
    Test the n-way comparison API endpoint with the new data structure.
    """
    # Arrange
    # 1. Create shared resources
    idea = ClinicalIdea(
        name="Compare Idea",
        clinical_description="Compare Desc",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Compare Source", type=SourceType.GOLD_STANDARD)
    # 2. Create all necessary concepts beforehand
    concepts = [
        OMOPConcept(concept_id=1, concept_name="Aspirin", vocabulary_id="RxNorm"),
        OMOPConcept(concept_id=2, concept_name="Ibuprofen", vocabulary_id="RxNorm"),
        OMOPConcept(concept_id=3, concept_name="Hypertension", vocabulary_id="SNOMED"),
    ]
    db_session.add_all([idea, source] + concepts)
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    # 3. Create first concept set
    payload1 = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "items": [{"concept_id": 1}, {"concept_id": 2}],
    }
    res1 = await client.post("/api/v1/concept-sets", json=payload1)
    assert res1.status_code == 201
    neutral_id1 = res1.json()["neutral_id"]

    # 4. Create second concept set
    payload2 = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "items": [{"concept_id": 2}, {"concept_id": 3}],
    }
    res2 = await client.post("/api/v1/concept-sets", json=payload2)
    assert res2.status_code == 201
    neutral_id2 = res2.json()["neutral_id"]

    # Act
    compare_payload = [neutral_id1, neutral_id2]
    response = await client.post("/api/v1/compare/n-way", json=compare_payload)

    # Assert
    assert response.status_code == 200
    data = response.json()
    # Use sets for order-agnostic comparison
    assert set(data["all_concepts"]) == {1, 2, 3}
    assert set(data["intersection"]) == {2}
    assert set(data["unique_by_set"][neutral_id1]) == {1}
    assert set(data["unique_by_set"][neutral_id2]) == {3}


@pytest.mark.asyncio
async def test_compare_n_way_api_not_found(client: AsyncClient):
    """
    Test the n-way comparison API with non-existent neutral IDs.
    """
    response = await client.post(
        "/api/v1/compare/n-way", json=[str(uuid.uuid4()), str(uuid.uuid4())]
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_compare_n_way_api_too_few_ids(client: AsyncClient):
    """
    Test the n-way comparison API with fewer than two neutral IDs.
    """
    response = await client.post("/api/v1/compare/n-way", json=[str(uuid.uuid4())])
    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "At least two concept set neutral_ids are required for comparison."
    )


@pytest.mark.asyncio
async def test_read_root(client: AsyncClient):
    """
    Test the root endpoint.
    """
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Py Codelist Comparator API"}


@pytest.mark.asyncio
async def test_compare_n_way_api_missing_ids(client: AsyncClient, db_session):
    """
    Test the n-way comparison API with a mix of existing and non-existent IDs.
    """
    # Arrange
    # 1. Create a valid concept set to get a real neutral_id
    idea = ClinicalIdea(
        name="Missing ID Test",
        clinical_description="...",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Missing Source", type=SourceType.HUMAN)
    concept = OMOPConcept(concept_id=999, concept_name="...", vocabulary_id="...")
    db_session.add_all([idea, source, concept])
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    payload = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "items": [{"concept_id": 999}],
    }
    res = await client.post("/api/v1/concept-sets", json=payload)
    assert res.status_code == 201
    existing_id = res.json()["neutral_id"]
    missing_id = str(uuid.uuid4())

    # Act
    response = await client.post(
        "/api/v1/compare/n-way", json=[existing_id, missing_id]
    )

    # Assert
    assert response.status_code == 404
    assert missing_id in response.json()["detail"]
