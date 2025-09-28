"""This module contains the core logic for comparing concept sets."""

import polars as pl
from typing import List, Dict, Any
from ..database.models import ConceptSet
from ..models import NWayComparisonResult


def _extract_concept_ids_from_expression(expression: Dict[str, Any]) -> List[int]:
    """
    Extracts concept IDs from a concept set expression (ATLAS format).
    Assumes the expression has an 'items' key.
    """
    if expression is None:
        return []
    concept_ids = []
    items = expression.get("items", [])
    for item in items:
        concept = item.get("concept", {})
        if "CONCEPT_ID" in concept:
            concept_ids.append(concept["CONCEPT_ID"])
    return concept_ids


def compare_n_way_concept_sets(
    concept_sets: List[ConceptSet],
) -> NWayComparisonResult:
    """
    Compares N concept sets from the database and identifies intersections and differences.

    Args:
        concept_sets: A list of ConceptSet ORM objects.

    Returns:
        An NWayComparisonResult object with a detailed breakdown of the comparison.
    """
    if not concept_sets:
        return NWayComparisonResult(
            all_concepts=[], concept_map={}, intersection=[], unique_by_set={}
        )

    all_dfs = []
    set_name_map = {}
    for cs in concept_sets:
        set_name = str(cs.neutral_id)
        set_name_map[set_name] = cs.id

        if cs.expression and isinstance(cs.expression, dict):
            concept_ids = _extract_concept_ids_from_expression(cs.expression)
            if concept_ids:
                df = pl.DataFrame(
                    {
                        "concept_id": concept_ids,
                        "set_name": [set_name] * len(concept_ids),
                    }
                ).unique(subset=["concept_id", "set_name"])
                all_dfs.append(df)

    if not all_dfs:
        empty_unique_by_set: Dict[str, List[int]] = {
            str(cs.neutral_id): [] for cs in concept_sets
        }
        return NWayComparisonResult(
            all_concepts=[],
            concept_map={},
            intersection=[],
            unique_by_set=empty_unique_by_set,
        )

    combined_df = pl.concat(all_dfs)
    all_concepts = combined_df["concept_id"].unique().to_list()

    concept_map_agg = (
        combined_df.group_by("concept_id")
        .agg(pl.col("set_name").alias("sets"))
        .to_dict(as_series=False)
    )
    concept_map = dict(zip(concept_map_agg["concept_id"], concept_map_agg["sets"]))

    num_sets = len(concept_sets)
    concept_counts = combined_df.group_by("concept_id").len()

    intersection = concept_counts.filter(pl.col("len") == num_sets)[
        "concept_id"
    ].to_list()

    unique_concepts_df = concept_counts.filter(pl.col("len") == 1)
    unique_map_df = combined_df.join(unique_concepts_df, on="concept_id", how="inner")

    unique_by_set_agg = (
        unique_map_df.group_by("set_name")
        .agg(pl.col("concept_id").alias("concepts"))
        .to_dict(as_series=False)
    )
    unique_by_set_dict = dict(
        zip(unique_by_set_agg["set_name"], unique_by_set_agg["concepts"])
    )

    final_unique_by_set = {
        str(cs.neutral_id): unique_by_set_dict.get(str(cs.neutral_id), [])
        for cs in concept_sets
    }

    return NWayComparisonResult(
        all_concepts=all_concepts,
        concept_map=concept_map,
        intersection=intersection,
        unique_by_set=final_unique_by_set,
    )
