"""
This module contains logic for standardizing codelists.

The primary function, `standardize_codelist`, takes a raw `ConceptSet` object,
validates its structure, and converts the list of resolved concepts into a
standardized, sorted, and unique Polars DataFrame. This ensures that codelists
are in a consistent format for downstream comparison and analysis.
"""

import polars as pl

from ..models import (
    ConceptSet,
    DefinitionConceptSetExpression,
)


def standardize_resolved_codelist(concept_set: ConceptSet) -> pl.DataFrame:
    """
    Standardizes a concept set containing a simple resolved list of concepts.

    This function performs the following steps:
    1.  Extracts the concept items from the `expression` field of the `ConceptSet`.
    2.  Validates the items against the `OMOPConcept` model.
    3.  Converts the list of concepts into a Polars DataFrame.
    4.  Ensures the DataFrame has a standard schema, even if the input is empty.
    5.  Removes any duplicate concepts based on `concept_id`.
    6.  Sorts the DataFrame by `concept_id` to ensure idempotency.

    Args:
        concept_set: The raw `ConceptSet` object to standardize.

    Returns:
        A standardized Polars DataFrame containing the unique, sorted concepts.
        Returns an empty DataFrame with the correct schema if the input expression
        is missing or contains no items.

    Raises:
        ValidationError: If the items in the concept set expression do not
                         conform to the list[OMOPConcept] structure.
    """
    # Define the standard schema for the output DataFrame, matching OMOPConcept
    schema = {
        "concept_id": pl.Int64,
        "concept_name": pl.Utf8,
        "vocabulary_id": pl.Utf8,
        "prevalence": pl.Float64,
    }

    # The router logic in `process_concept_set` ensures that expression and
    # items exist, so we can access them directly.
    assert concept_set.expression is not None
    concepts = concept_set.expression.items

    # Convert Pydantic models to a list of dictionaries for Polars
    concept_dicts = [c.model_dump() for c in concepts]

    # Create the Polars DataFrame with a defined schema
    df = pl.DataFrame(concept_dicts, schema=schema)

    # Ensure idempotency and uniqueness
    df = df.unique(subset=["concept_id"], keep="first").sort("concept_id")

    return df


def process_concept_set(concept_set: ConceptSet) -> pl.DataFrame:
    """
    Processes a concept set, handling both resolved lists and structured expressions.

    This function determines the type of concept set expression and routes to the
    appropriate standardization logic.

    - If the expression is a simple list of resolved concepts (OMOPConcept),
      it standardizes them into a DataFrame of resolved concepts.
    - If the expression is a structured list with rules (ConceptSetExpressionItem),
      it standardizes them into a DataFrame representing the definition.

    Args:
        concept_set: The ConceptSet object to process.

    Returns:
        A Polars DataFrame representing either the resolved concepts or the
        concept set definition, depending on the input type.
    """
    if not concept_set.expression:
        # If there's no expression, we can't know the intended schema.
        # Returning a completely empty DF. The caller can decide how to handle.
        return pl.DataFrame()

    if not concept_set.expression.items:
        # We will assume DEFINITION_SCHEMA for empty lists.
        return pl.DataFrame(
            schema={
                "concept_id": pl.Int64,
                "concept_name": pl.Utf8,
                "is_excluded": pl.Boolean,
                "include_descendants": pl.Boolean,
                "include_mapped": pl.Boolean,
            }
        )

    # Check the type of the expression model to decide the processing path
    if isinstance(concept_set.expression, DefinitionConceptSetExpression):
        # This is a structured concept set expression
        return _standardize_expression_definition(concept_set)
    # The only other valid type is ResolvedConceptSetExpression
    else:
        return standardize_resolved_codelist(concept_set)


def _standardize_expression_definition(concept_set: ConceptSet) -> pl.DataFrame:
    """
    Standardizes a structured concept set expression into a DataFrame.

    This function is for expressions that follow the ConceptSetExpressionItem
    model, capturing the definition logic (e.g., inclusion/exclusion rules).

    Args:
        concept_set: The ConceptSet containing the structured expression.

    Returns:
        A Polars DataFrame representing the definition of the concept set.
    """
    schema = {
        "concept_id": pl.Int64,
        "concept_name": pl.Utf8,
        "is_excluded": pl.Boolean,
        "include_descendants": pl.Boolean,
        "include_mapped": pl.Boolean,
    }

    # The router logic in `process_concept_set` ensures that expression and
    # items exist, so we can access them directly.
    assert concept_set.expression is not None
    items = [item.model_dump() for item in concept_set.expression.items]

    # Flatten the nested 'concept' dictionary
    records = []
    for item in items:
        record = {
            "concept_id": item["concept"]["concept_id"],
            "concept_name": item["concept"]["concept_name"],
            "is_excluded": item["is_excluded"],
            "include_descendants": item["include_descendants"],
            "include_mapped": item["include_mapped"],
        }
        records.append(record)

    df = pl.DataFrame(records, schema=schema)

    # Ensure idempotency and uniqueness
    df = df.unique(subset=["concept_id"], keep="first").sort("concept_id")

    return df
