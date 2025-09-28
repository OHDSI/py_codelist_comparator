import uuid

from py_codelist_comparator.logic.comparison_logic import compare_n_way_concept_sets
from py_codelist_comparator.database.models import ConceptSet, ConceptSetItem
from py_codelist_comparator.models import NWayComparisonResult


def test_compare_n_way_concept_sets_empty_list():
    """Tests that an empty list of concept sets returns an empty result."""
    assert compare_n_way_concept_sets([]) == NWayComparisonResult(
        all_concepts=[], concept_map={}, intersection=[], unique_by_set={}
    )


def create_concept_set(concept_ids: list[int]) -> ConceptSet:
    """
    Helper function to create a ConceptSet with items based on the new model.
    Note: These are not database-persisted objects, just in-memory representations
    for testing the pure logic function.
    """
    items = [ConceptSetItem(concept_id=cid) for cid in concept_ids]
    # The comparison logic only cares about neutral_id and items, so we can
    # omit other database fields for this pure logic test.
    return ConceptSet(neutral_id=uuid.uuid4(), items=items)


def test_compare_n_way_concept_sets_no_overlap():
    """Tests comparison where there are no common concepts."""
    cs1 = create_concept_set([1, 2])
    cs2 = create_concept_set([3, 4])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2, 3, 4}
    assert result.intersection == []
    assert set(result.unique_by_set[str(cs1.neutral_id)]) == {1, 2}
    assert set(result.unique_by_set[str(cs2.neutral_id)]) == {3, 4}


def test_compare_n_way_concept_sets_some_overlap():
    """Tests comparison with a partial overlap of concepts."""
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
    """Tests comparison where all concepts are identical."""
    cs1 = create_concept_set([1, 2, 3])
    cs2 = create_concept_set([1, 2, 3])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2, 3}
    assert set(result.intersection) == {1, 2, 3}
    assert result.unique_by_set[str(cs1.neutral_id)] == []
    assert result.unique_by_set[str(cs2.neutral_id)] == []


def test_compare_n_way_concept_sets_one_set_empty():
    """Tests comparison where one of the concept sets is empty."""
    cs1 = create_concept_set([1, 2, 3])
    cs2 = create_concept_set([])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2, 3}
    assert result.intersection == []
    assert set(result.unique_by_set[str(cs1.neutral_id)]) == {1, 2, 3}
    assert result.unique_by_set[str(cs2.neutral_id)] == []


def test_compare_n_way_concept_sets_all_sets_empty():
    """Tests comparison where all concept sets are empty."""
    cs1 = create_concept_set([])
    cs2 = create_concept_set([])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert result.all_concepts == []
    assert result.intersection == []
    assert result.unique_by_set[str(cs1.neutral_id)] == []
    assert result.unique_by_set[str(cs2.neutral_id)] == []


def test_compare_n_way_concept_sets_with_duplicates_in_items():
    """
    Tests that duplicate concept IDs within a single set are handled correctly
    (the underlying Polars logic should already unique them).
    """
    cs1 = create_concept_set([1, 1])
    cs2 = create_concept_set([1, 2])
    result = compare_n_way_concept_sets([cs1, cs2])
    assert set(result.all_concepts) == {1, 2}
    assert set(result.intersection) == {1}
    assert result.unique_by_set[str(cs1.neutral_id)] == []
    assert set(result.unique_by_set[str(cs2.neutral_id)]) == {2}
