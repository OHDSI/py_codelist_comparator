import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, MagicMock
import uuid
from datetime import datetime

from py_codelist_comparator.database.models import (
    ClinicalIdea,
    Source,
    ClinicalIdeaStatus,
    SourceType,
    ConceptSet,
)
from py_codelist_comparator.main import app
from py_codelist_comparator.database.session import get_db_session
from py_codelist_comparator.api.comparison import compare_n_way
from py_codelist_comparator.dependencies import get_concept_set_repository
from fastapi import HTTPException
from py_codelist_comparator.models import NWayComparisonResult


@pytest.mark.asyncio
async def test_create_concept_set_api(client: AsyncClient, db_session: AsyncSession):
    """
    Test the API for creating a concept set.
    """
    # Arrange
    idea = ClinicalIdea(
        name="API Test Idea",
        clinical_description="API Test Desc",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="API Test Source", type=SourceType.AI)
    db_session.add_all([idea, source])
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    payload = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "expression": {"items": [{"concept": {"CONCEPT_ID": 456}}]},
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
    idea = ClinicalIdea(
        name="Compare Idea",
        clinical_description="Compare Desc",
        status=ClinicalIdeaStatus.INGESTION,
    )
    source = Source(name="Compare Source", type=SourceType.GOLD_STANDARD)
    db_session.add_all([idea, source])
    await db_session.commit()
    await db_session.refresh(idea)
    await db_session.refresh(source)

    payload1 = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "expression": {
            "items": [{"concept": {"CONCEPT_ID": 1}}, {"concept": {"CONCEPT_ID": 2}}]
        },
    }
    res1 = await client.post("/api/v1/concept-sets", json=payload1)
    neutral_id1 = res1.json()["neutral_id"]

    payload2 = {
        "clinical_idea_id": idea.id,
        "source_id": source.id,
        "expression": {
            "items": [{"concept": {"CONCEPT_ID": 2}}, {"concept": {"CONCEPT_ID": 3}}]
        },
    }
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
    response = await client.post(
        "/api/v1/compare/n-way", json=[str(uuid.uuid4()), str(uuid.uuid4())]
    )
    # Assert
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_compare_n_way_api_too_few_ids(client: AsyncClient):
    """
    Test the n-way comparison API with fewer than two neutral IDs.
    """
    import uuid

    # Act
    response = await client.post("/api/v1/compare/n-way", json=[str(uuid.uuid4())])
    # Assert
    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "At least two concept set neutral_ids are required for comparison."
    )


@pytest.mark.asyncio
async def test_create_concept_set_api_mocked(client: AsyncClient, mocker):
    """
    Test the API for creating a concept set with a mocked repository.
    """
    # Arrange
    mock_repo = MagicMock()

    mock_concept_set = MagicMock(spec=ConceptSet)
    mock_concept_set.id = 1
    mock_concept_set.neutral_id = uuid.uuid4()
    mock_concept_set.clinical_idea_id = 1
    mock_concept_set.source_id = 1
    mock_concept_set.expression = {"items": [{"concept": {"CONCEPT_ID": 456}}]}
    mock_concept_set.created_at = datetime.now()
    mock_repo.create_concept_set = AsyncMock(return_value=mock_concept_set)

    async def get_mock_db_session():
        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        yield mock_session

    def get_mock_repo():
        return mock_repo

    app.dependency_overrides[get_db_session] = get_mock_db_session
    app.dependency_overrides[get_concept_set_repository] = get_mock_repo

    payload = {
        "clinical_idea_id": 1,
        "source_id": 1,
        "expression": {"items": [{"concept": {"CONCEPT_ID": 456}}]},
    }

    # Act
    response = await client.post("/api/v1/concept-sets", json=payload)

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["clinical_idea_id"] == 1
    assert data["source_id"] == 1
    assert data["expression"]["items"][0]["concept"]["CONCEPT_ID"] == 456
    mock_repo.create_concept_set.assert_called_once()

    # Clean up
    app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_read_root(client: AsyncClient):
    """
    Test the root endpoint.
    """
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Py Codelist Comparator API"}


@pytest.mark.asyncio
async def test_compare_n_way_success(mocker):
    """
    Test that compare_n_way returns the result from the logic function.
    """
    # Arrange
    mock_repo = MagicMock()
    id1 = uuid.uuid4()
    id2 = uuid.uuid4()

    mock_cs1 = MagicMock(spec=ConceptSet)
    mock_cs1.neutral_id = id1
    mock_cs2 = MagicMock(spec=ConceptSet)
    mock_cs2.neutral_id = id2

    mock_repo.get_concept_sets_by_neutral_ids = AsyncMock(
        return_value=[
            mock_cs1,
            mock_cs2,
        ]
    )

    mock_result = NWayComparisonResult(
        all_concepts=[], concept_map={}, intersection=[], unique_by_set={}
    )
    mocker.patch(
        "py_codelist_comparator.api.comparison.compare_n_way_concept_sets",
        return_value=mock_result,
    )

    # Act
    result = await compare_n_way(neutral_ids=[id1, id2], db=AsyncMock(), repo=mock_repo)

    # Assert
    assert result == mock_result


@pytest.mark.asyncio
async def test_compare_n_way_raises_not_found(mocker):
    """
    Test that compare_n_way raises HTTPException for missing IDs.
    """
    # Arrange
    mock_repo = MagicMock()
    id1 = uuid.uuid4()
    id2 = uuid.uuid4()

    mock_cs1 = MagicMock(spec=ConceptSet)
    mock_cs1.neutral_id = id1

    mock_repo.get_concept_sets_by_neutral_ids = AsyncMock(
        return_value=[
            mock_cs1,
        ]
    )

    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        await compare_n_way(neutral_ids=[id1, id2], db=AsyncMock(), repo=mock_repo)
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_compare_n_way_api_missing_ids(client: AsyncClient, mocker):
    """
    Test the n-way comparison API with some missing neutral IDs.
    """
    # Arrange
    mock_repo = MagicMock()

    id1 = uuid.uuid4()
    id2 = uuid.uuid4()
    id3 = uuid.uuid4()

    mock_cs1 = MagicMock(spec=ConceptSet)
    mock_cs1.neutral_id = id1
    mock_cs3 = MagicMock(spec=ConceptSet)
    mock_cs3.neutral_id = id3

    mock_repo.get_concept_sets_by_neutral_ids = AsyncMock(
        return_value=[
            mock_cs1,
            mock_cs3,
        ]
    )

    def get_mock_repo():
        return mock_repo

    async def get_mock_db_session():
        yield AsyncMock()

    app.dependency_overrides[get_db_session] = get_mock_db_session
    app.dependency_overrides[get_concept_set_repository] = get_mock_repo

    # Act
    response = await client.post(
        "/api/v1/compare/n-way", json=[str(id1), str(id2), str(id3)]
    )

    # Assert
    assert response.status_code == 404
    assert str(id2) in response.json()["detail"]

    # Clean up
    app.dependency_overrides = {}
