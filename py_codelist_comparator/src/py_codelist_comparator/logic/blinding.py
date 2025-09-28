"""
This module contains the logic for the Blinding Protocol.

It provides functions to assign neutral identifiers to concept sets
and to create an encrypted mapping between the original source identifiers
and the new neutral identifiers, as per FRD sections F1.4 and F1.5.
"""

from uuid import uuid4, UUID
from ..models import ConceptSet


def create_blinded_map(concept_sets: list[ConceptSet]) -> dict[int, UUID]:
    """
    Assigns a unique neutral_id to each concept set and returns a mapping.

    This function modifies the `ConceptSet` objects in the list in-place by
    assigning a new `UUIDv4` to their `neutral_id` attribute. It also checks
    for duplicate source_ids to prevent ambiguity in the returned map.

    Args:
        concept_sets: A list of `ConceptSet` objects to be blinded.
                      The `neutral_id` attribute of each object will be updated.

    Returns:
        A dictionary mapping the original `source_id` of each concept set
        to its newly generated `neutral_id`.

    Raises:
        ValueError: If duplicate `source_id` values are found in the input list,
                    as this would create an ambiguous mapping.
    """
    source_ids = [cs.source_id for cs in concept_sets]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError(
            "Duplicate source_ids found. Cannot create a unique blind map."
        )

    key_map: dict[int, UUID] = {}

    for cs in concept_sets:
        neutral_id = uuid4()
        cs.neutral_id = neutral_id
        key_map[cs.source_id] = neutral_id

    return key_map
