"""Versioned, application-owned H2 textbook contexts and misconception choices."""

import hashlib
from functools import lru_cache
from importlib import resources
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

CONCEPT_CATALOGUE_VERSION = "chem-h2-9476-concepts/0.1"
_Text = Annotated[str, Field(min_length=1, max_length=500)]


def answer_identity(value: str) -> str:
    return " ".join(value.casefold().replace("−", "-").rstrip(".").split())


class ConceptContext(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    id: str = Field(pattern=r"^[a-z0-9-]+$", max_length=64)
    family: str = Field(pattern=r"^[a-z0-9_]+$", max_length=64)
    topic: str = Field(pattern=r"^\d+(\.\d+)?$")
    topic_title: _Text
    question: _Text
    answer: _Text
    alternatives: list[_Text] = Field(min_length=3, max_length=6)

    @model_validator(mode="after")
    def require_distinct_choices(self) -> "ConceptContext":
        identities = {
            answer_identity(value) for value in (self.answer, *self.alternatives)
        }
        if "" in identities or len(identities) != len(self.alternatives) + 1:
            raise ValueError("concept catalogue choices must be nonempty and distinct")
        return self


@lru_cache(maxsize=1)
def load_concepts() -> tuple[dict[str, ConceptContext], str]:
    from pydantic import TypeAdapter

    payload = resources.files(__package__).joinpath("concepts.json").read_bytes()
    records = TypeAdapter(list[ConceptContext]).validate_json(payload)
    entries = {record.id: record for record in records}
    if len(entries) != len(records):
        raise ValueError("concept context ids must be unique")
    return entries, hashlib.sha256(payload).hexdigest()


def resolve_contexts(family: str, ids: list[str]) -> list[ConceptContext]:
    catalogue, _ = load_concepts()
    contexts = []
    for context_id in ids:
        entry = catalogue.get(context_id)
        if entry is None or entry.family != family:
            raise ValueError(
                f"Unknown concept context {context_id!r} for family {family!r}"
            )
        contexts.append(entry)
    return contexts
