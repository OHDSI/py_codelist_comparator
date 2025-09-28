import enum
import uuid
from typing import Optional, List, Dict, Any

from sqlalchemy import ForeignKey, Text, Enum, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ClinicalIdeaStatus(str, enum.Enum):
    INGESTION = "INGESTION"
    ADJUDICATION = "ADJUDICATION"
    COMPLETE = "COMPLETE"


class SourceType(str, enum.Enum):
    HUMAN = "HUMAN"
    AI = "AI"
    GOLD_STANDARD = "GOLD_STANDARD"


class ClinicalIdea(Base):
    __tablename__ = "clinical_idea"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    clinical_description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ClinicalIdeaStatus] = mapped_column(
        Enum(ClinicalIdeaStatus), nullable=False
    )

    concept_sets: Mapped[List["ConceptSet"]] = relationship(
        back_populates="clinical_idea"
    )


class Source(Base):
    __tablename__ = "source"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    type: Mapped[SourceType] = mapped_column(Enum(SourceType), nullable=False)

    concept_sets: Mapped[List["ConceptSet"]] = relationship(back_populates="source")


class ConceptSet(Base):
    __tablename__ = "concept_set"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinical_idea_id: Mapped[int] = mapped_column(
        ForeignKey("clinical_idea.id"), nullable=False
    )
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id"), nullable=False)
    neutral_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), default=uuid.uuid4, nullable=False, unique=True
    )
    expression: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    clinical_idea: Mapped["ClinicalIdea"] = relationship(back_populates="concept_sets")
    source: Mapped["Source"] = relationship(back_populates="concept_sets")
