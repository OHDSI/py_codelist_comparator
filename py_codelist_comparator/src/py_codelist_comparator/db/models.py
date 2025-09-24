"""
This module defines the SQLAlchemy ORM models for the database schema.

Each class corresponds to a table in the database and is defined using the
declarative base from `database.py`. The models are based on the
Entity-Relationship Diagram (ERD) from the Functional Requirements Document (FRD).
"""

import datetime
from typing import Any, List

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..models import (
    ClinicalIdeaStatus as ClinicalIdeaStatusEnum,
    SourceType as SourceTypeEnum,
)
from .database import Base


class ClinicalIdea(Base):
    """ORM model for the CLINICAL_IDEA table."""

    __tablename__ = "clinical_ideas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    clinical_description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ClinicalIdeaStatusEnum] = mapped_column(
        Enum(ClinicalIdeaStatusEnum),
        nullable=False,
        default=ClinicalIdeaStatusEnum.INGESTION,
    )

    concept_sets: Mapped[List["ConceptSet"]] = relationship(
        back_populates="clinical_idea"
    )
    blinding_key: Mapped["BlindingKey"] = relationship(
        back_populates="clinical_idea", uselist=False
    )


class Source(Base):
    """ORM model for the SOURCE table."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[SourceTypeEnum] = mapped_column(Enum(SourceTypeEnum), nullable=False)

    concept_sets: Mapped[List["ConceptSet"]] = relationship(back_populates="source")


class ConceptSet(Base):
    """ORM model for the CONCEPT_SET table."""

    __tablename__ = "concept_sets"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, comment="Internal ID"
    )
    clinical_idea_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clinical_ideas.id"), nullable=False
    )
    source_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sources.id"),
        nullable=False,
        comment="Internal use only - NOT exposed in public APIs",
    )
    neutral_id: Mapped[str] = mapped_column(
        Uuid,
        unique=True,
        index=True,
        nullable=True,
        comment="Blinded Identifier (UUIDv4) - Used in public APIs",
    )
    expression: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=True, comment="Optional ATLAS expression"
    )

    clinical_idea: Mapped["ClinicalIdea"] = relationship(back_populates="concept_sets")
    source: Mapped["Source"] = relationship(back_populates="concept_sets")


class BlindingKey(Base):
    """ORM model for the BLINDING_KEY table."""

    __tablename__ = "blinding_keys"

    clinical_idea_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clinical_ideas.id"), primary_key=True
    )
    encrypted_mapping: Mapped[bytes] = mapped_column(
        LargeBinary,
        nullable=False,
        comment="Encrypted JSON/IPC map of {SourceID: NeutralID}",
    )
    kms_key_ref: Mapped[str] = mapped_column(
        String, nullable=False, comment="Reference to the key used for encryption"
    )

    clinical_idea: Mapped["ClinicalIdea"] = relationship(
        back_populates="blinding_key"
    )


class OMOPConcept(Base):
    """ORM model for the OMOP_CONCEPT table."""

    __tablename__ = "omop_concepts"

    concept_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    concept_name: Mapped[str] = mapped_column(String, nullable=False)
    vocabulary_id: Mapped[str] = mapped_column(String, nullable=False)
    prevalence: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="Pre-loaded network prevalence (F1.6)"
    )


class Adjudicator(Base):
    """ORM model for the ADJUDICATOR table."""

    __tablename__ = "adjudicators"

    id: Mapped[str] = mapped_column(Uuid, primary_key=True)
    identifier: Mapped[str] = mapped_column(
        String, nullable=False, comment="e.g., Table ID or Name"
    )


class EvaluationRecord(Base):
    """ORM model for the EVALUATION_RECORD table."""

    __tablename__ = "evaluation_records"

    id: Mapped[str] = mapped_column(Uuid, primary_key=True)
    adjudicator_id: Mapped[str] = mapped_column(
        Uuid, ForeignKey("adjudicators.id"), nullable=False
    )
    concept_set_neutral_id: Mapped[str] = mapped_column(
        Uuid,
        ForeignKey("concept_sets.neutral_id"),
        nullable=False,
        comment="Links to CONCEPT_SET via Neutral ID",
    )
    score_validity: Mapped[int] = mapped_column(Integer, nullable=False)
    score_completeness: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.datetime.now(datetime.timezone.utc),
    )

    adjudicator: Mapped["Adjudicator"] = relationship()
    concept_set: Mapped["ConceptSet"] = relationship()
