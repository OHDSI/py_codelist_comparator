import pytest
from py_codelist_comparator.logic.comparison_logic import (
    _extract_concept_ids_from_expression,
    compare_n_way_concept_sets,
)
from py_codelist_comparator.database.models import ConceptSet
from py_codelist_comparator.models import NWayComparisonResult
import uuid


@pytest.mark.parametrize(
    "expression, expected_ids",
    [
        ({"items": [{"concept": {"CONCEPT_ID": 123}}]}, [123]),
        (
            {
                "items": [
                    {"concept": {"CONCEPT_ID": 123}},
                    {"concept": {"CONCEPT_ID": 456}},
                ]
            },
            [123, 456],
        ),
        ({}, []),
        ({"items": []}, []),
        ({"items": [{}]}, []),
        ({"items": [{"concept": {}}]}, []),
        (
            {
                "items": [
                    {"concept": {"CONCEPT_ID": 123}},
                    {"concept": {"CONCEPT_ID": 123}},
                ]
            },
            [123, 123],
        ),
        (None, []),
        ({"items": [{"concept": {"CONCEPT_ID": "123"}}]}, ["123"]),
    ],
)
def test_extract_concept_ids_from_expression(expression, expected_ids):
    assert _extract_concept_ids_from_expression(expression) == expected_ids


def test_compare_n_way_concept_sets_empty_list():
    assert compare_n_way_concept_sets([]) == NWayComparisonResult(
        all_concepts=[], concept_map={}, intersection=[], unique_by_set={}
    )


def create_concept_set(concept_ids):
    return ConceptSet(
        id=uuid.uuid4().int,
        neutral_id=uuid.uuid4(),
        expression={"items": [{"concept": {"CONCEPT_ID": id}} for id in concept_ids]},
    )


def test_compare_n_way_concept_sets_no_overlap():
    cs1 = create_concept_set([1, 2])
    cs2 = create_concept_set([3, 4])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2, 3, 4}
    assert result.intersection == []
    assert set(result.unique_by_set[str(cs1.neutral_id)]) == {1, 2}
    assert set(result.unique_by_set[str(cs2.neutral_id)]) == {3, 4}


def test_compare_n_way_concept_sets_some_overlap():
    cs1 = create_concept_set([1, 2, 3])
    cs2 = create_concept_set([2, 3, 4])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2, 3, 4}
    assert set(result.intersection) == {2, 3}
    assert set(result.unique_by_set[str(cs1.neutral_id)]) == {1}
    assert set(result.unique_by_set[str(cs2.neutral_id)]) == {4}
    assert result.concept_map[1] == [str(cs1.neutral_id)]
    assert set(result.concept_map[2]) == {str(cs1.neutral_id), str(cs2.neutral_id)}
    assert set(result.concept_map[3]) == {str(cs1.neutral_id), str(cs2.neutral_id)}
    assert result.concept_map[4] == [str(cs2.neutral_id)]


def test_compare_n_way_concept_sets_full_overlap():
    cs1 = create_concept_set([1, 2, 3])
    cs2 = create_concept_set([1, 2, 3])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2, 3}
    assert set(result.intersection) == {1, 2, 3}
    assert result.unique_by_set[str(cs1.neutral_id)] == []
    assert result.unique_by_set[str(cs2.neutral_id)] == []


def test_compare_n_way_concept_sets_one_set_empty():
    cs1 = create_concept_set([1, 2, 3])
    cs2 = create_concept_set([])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2, 3}
    assert result.intersection == []
    assert set(result.unique_by_set[str(cs1.neutral_id)]) == {1, 2, 3}
    assert result.unique_by_set[str(cs2.neutral_id)] == []


def test_compare_n_way_concept_sets_all_sets_empty():
    cs1 = create_concept_set([])
    cs2 = create_concept_set([])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert result.all_concepts == []
    assert result.intersection == []
    assert result.unique_by_set[str(cs1.neutral_id)] == []
    assert result.unique_by_set[str(cs2.neutral_id)] == []


def test_compare_n_way_concept_sets_with_duplicates_in_expression():
    cs1 = ConceptSet(
        id=uuid.uuid4().int,
        neutral_id=uuid.uuid4(),
        expression={
            "items": [{"concept": {"CONCEPT_ID": 1}}, {"concept": {"CONCEPT_ID": 1}}]
        },
    )
    cs2 = create_concept_set([1, 2])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2}
    assert set(result.intersection) == {1}
    assert result.unique_by_set[str(cs1.neutral_id)] == []
    assert set(result.unique_by_set[str(cs2.neutral_id)]) == {2}
