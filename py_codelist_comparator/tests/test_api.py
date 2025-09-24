import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from py_codelist_comparator.database.models import ClinicalIdea, Source, ClinicalIdeaStatus, SourceType

@pytest.mark.asyncio
async def test_create_concept_set_api(client: AsyncClient, db_session: AsyncSession):
    """
    Test the API for creating a concept set.
    """
    # Arrange
    idea = ClinicalIdea(name="API Test Idea", clinical_description="API Test Desc", status=ClinicalIdeaStatus.INGESTION)
    source = Source(name="API Test Source", type=SourceType.AI)
    db_session.add_all([idea, source])
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    payload = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "expression": {"items": [{"concept": {"CONCEPT_ID": 456}}]}
    }

    # Act
    response = await client.post("/api/v1/concept-sets", json=payload)

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["clinical_idea_id"] == idea.id
    assert data["source_id"] == source.id
    assert data["expression"]["items"][0]["concept"]["CONCEPT_ID"] == 456
    assert "neutral_id" in data

@pytest.mark.asyncio
async def test_compare_n_way_api(client: AsyncClient, db_session: AsyncSession):
    """
    Test the n-way comparison API endpoint.
    """
    # Arrange
    idea = ClinicalIdea(name="Compare Idea", clinical_description="Compare Desc", status=ClinicalIdeaStatus.INGESTION)
    source = Source(name="Compare Source", type=SourceType.GOLD_STANDARD)
    db_session.add_all([idea, source])
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    payload1 = {"clinical_idea_id": idea.id, "source_id": source.id, "expression": {"items": [{"concept": {"CONCEPT_ID": 1}}, {"concept": {"CONCEPT_ID": 2}}]}}
    res1 = await client.post("/api/v1/concept-sets", json=payload1)
    neutral_id1 = res1.json()["neutral_id"]

    payload2 = {"clinical_idea_id": idea.id, "source_id": source.id, "expression": {"items": [{"concept": {"CONCEPT_ID": 2}}, {"concept": {"CONCEPT_ID": 3}}]}}
    res2 = await client.post("/api/v1/concept-sets", json=payload2)
    neutral_id2 = res2.json()["neutral_id"]

    # Act
    compare_payload = [neutral_id1, neutral_id2]
    response = await client.post("/api/v1/compare/n-way", json=compare_payload)

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert set(data["all_concepts"]) == {1, 2, 3}
    # Note: Polars might not guarantee order, so we test with sets where order doesn't matter.
    assert set(data["intersection"]) == {2}
    assert set(data["unique_by_set"][neutral_id1]) == {1}
    assert set(data["unique_by_set"][neutral_id2]) == {3}

@pytest.mark.asyncio
async def test_compare_n_way_api_not_found(client: AsyncClient):
    """
    Test the n-way comparison API with a non-existent neutral ID.
    """
    import uuid
    # Act
    response = await client.post("/api/v1/compare/n-way", json=[str(uuid.uuid4()), str(uuid.uuid4())])
    # Assert
    assert response.status_code == 404
