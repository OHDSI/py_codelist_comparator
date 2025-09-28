"""This module contains the core logic for comparing concept sets."""

import polars as pl
from typing import List, Dict
from ..database.models import ConceptSet
from ..models import NWayComparisonResult


def compare_n_way_concept_sets(
    concept_sets: List[ConceptSet],
) -> NWayComparisonResult:
    """
    Compares N concept sets from the database and identifies intersections and differences.

    Args:
        concept_sets: A list of ConceptSet ORM objects, eagerly loaded with their items.

    Returns:
        An NWayComparisonResult object with a detailed breakdown of the comparison.
    """
    if not concept_sets:
        return NWayComparisonResult(
            all_concepts=[], concept_map={}, intersection=[], unique_by_set={}
        )

    all_dfs = []
    for cs in concept_sets:
        set_name = str(cs.neutral_id)

        # Extract concept IDs from the new .items relationship
        concept_ids = [item.concept_id for item in cs.items]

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
