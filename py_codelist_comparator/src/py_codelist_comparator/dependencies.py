from .repositories.concept_set_repository import ConceptSetRepository


def get_concept_set_repository() -> ConceptSetRepository:
    return ConceptSetRepository()
