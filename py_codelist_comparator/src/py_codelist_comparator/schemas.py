import uuid
from typing import Optional, Dict, Any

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


# ConceptSet Schemas
class ConceptSetBase(BaseModel):
    clinical_idea_id: int
    source_id: int
    expression: Optional[Dict[str, Any]] = None


class ConceptSetCreate(ConceptSetBase):
    pass


class ConceptSet(ConceptSetBase):
    id: int
    neutral_id: uuid.UUID
    model_config = ConfigDict(from_attributes=True)
