import uuid

from pydantic import BaseModel, ConfigDict

from .database.models import ClinicalIdeaStatus, SourceType


# ClinicalIdea Schemas
class ClinicalIdeaBase(BaseModel):
    name: str
    clinical_description: str
    status: ClinicalIdeaStatus


class ClinicalIdeaCreate(ClinicalIdeaBase):
    pass


class ClinicalIdea(ClinicalIdeaBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# Source Schemas
class SourceBase(BaseModel):
    name: str
    type: SourceType


class SourceCreate(SourceBase):
    pass


class Source(SourceBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# ConceptSetItem Schemas
class ConceptSetItemBase(BaseModel):
    concept_id: int
    is_excluded: bool = False
    include_descendants: bool = False


class ConceptSetItemCreate(ConceptSetItemBase):
    pass


class ConceptSetItem(ConceptSetItemBase):
    concept_set_id: int
    model_config = ConfigDict(from_attributes=True)


# ConceptSet Schemas
class ConceptSetBase(BaseModel):
    clinical_idea_id: int
    source_id: int


class ConceptSetCreate(ConceptSetBase):
    items: list[ConceptSetItemCreate]


class ConceptSet(ConceptSetBase):
    id: int
    neutral_id: uuid.UUID
    items: list[ConceptSetItem] = []
    model_config = ConfigDict(from_attributes=True)
