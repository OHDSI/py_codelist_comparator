"""Core Pydantic models for the Codelist Comparator application."""

from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ClinicalIdeaStatus(StrEnum):
    """Enum for the status of a clinical idea."""

    INGESTION = "INGESTION"
    ADJUDICATION = "ADJUDICATION"
    COMPLETE = "COMPLETE"


class SourceType(StrEnum):
    """Enum for the type of a source."""

    HUMAN = "HUMAN"
    AI = "AI"
    GOLD_STANDARD = "GOLD_STANDARD"


class ClinicalIdea(BaseModel):
    """Represents a clinical idea being adjudicated."""

    id: int = Field(..., description="Primary key")
    name: str
    clinical_description: str
    status: ClinicalIdeaStatus


class Source(BaseModel):
    """Represents the source of a concept set (e.g., Human, AI)."""

    id: int = Field(..., description="Primary key")
    name: str
    type: SourceType


class OMOPConcept(BaseModel):
    """Represents a standard OMOP concept."""

    model_config = ConfigDict(strict=True)

    concept_id: int = Field(..., description="Primary key")
    concept_name: str
    vocabulary_id: str
    prevalence: float | None = Field(None, description="Pre-loaded network prevalence")


class ConceptSetExpressionItem(BaseModel):
    """
    Represents a single item within an ATLAS Concept Set Expression.
    It includes the concept and the rules applied to it.
    """

    model_config = ConfigDict(strict=True)

    concept: OMOPConcept
    is_excluded: bool = Field(False, description="Is the concept excluded?")
    include_descendants: bool = Field(
        False, description="Should descendants be included?"
    )
    include_mapped: bool = Field(
        False, description="Should mapped concepts be included?"
    )


class ResolvedConceptSetExpression(BaseModel):
    """A concept set expression containing a simple list of resolved concepts."""

    items: list[OMOPConcept]


class DefinitionConceptSetExpression(BaseModel):
    """A concept set expression containing a structured list of definition items."""

    items: list[ConceptSetExpressionItem]


class ConceptSet(BaseModel):
    """Represents a set of concepts for a clinical idea."""

    id: int = Field(..., description="Internal primary key")
    clinical_idea_id: int = Field(..., description="Foreign key to CLINICAL_IDEA")
    source_id: int = Field(..., description="Foreign key to SOURCE")
    neutral_id: UUID | None = Field(
        default=None, description="Blinded identifier used in public APIs"
    )
    expression: ResolvedConceptSetExpression | DefinitionConceptSetExpression | None = (
        Field(None, description="Optional ATLAS concept set expression")
    )


class BlindingKey(BaseModel):
    """Stores the encrypted mapping between source and neutral IDs."""

    clinical_idea_id: int = Field(
        ..., description="Primary key, foreign key to CLINICAL_IDEA"
    )
    encrypted_mapping: bytes = Field(
        ..., description="Encrypted JSON/IPC map of {SourceID: NeutralID}"
    )
    kms_key_ref: str = Field(
        ..., description="Reference to the key used for encryption"
    )


class Adjudicator(BaseModel):
    """Represents an adjudicator participating in the session."""

    id: UUID = Field(..., description="Primary key")
    identifier: str = Field(..., description="e.g., Table ID or Name")


class EvaluationRecord(BaseModel):
    """Represents an evaluation submitted by an adjudicator for a concept set."""

    id: UUID = Field(..., description="Primary key")
    adjudicator_id: UUID = Field(..., description="Foreign key to ADJUDICATOR")
    concept_set_neutral_id: UUID = Field(
        ..., description="Links to CONCEPT_SET via Neutral ID"
    )
    score_validity: int
    score_completeness: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ComparisonResult(BaseModel):
    """Holds the result of comparing two concept sets."""

    unique_to_set1: list[int] = Field(
        ..., description="List of concept_ids unique to the first set"
    )
    unique_to_set2: list[int] = Field(
        ..., description="List of concept_ids unique to the second set"
    )
    common_concepts: list[int] = Field(
        ..., description="List of concept_ids common to both sets"
    )


class NWayComparisonResult(BaseModel):
    """Holds the result of comparing N concept sets."""

    all_concepts: list[int] = Field(
        ..., description="A union of all concept IDs from all sets."
    )
    concept_map: dict[int, list[str]] = Field(
        ...,
        description=(
            "A map where each concept ID is linked to a list of set names it "
            "appears in."
        ),
    )
    intersection: list[int] = Field(
        ..., description="A list of concept IDs present in all sets."
    )
    unique_by_set: dict[str, list[int]] = Field(
        ...,
        description=(
            "A map where each set name is linked to a list of concept IDs unique to "
            "that set."
        ),
    )
