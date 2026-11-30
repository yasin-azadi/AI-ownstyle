"""Output models: what the stylist (LLM) returns and what the API sends back."""
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMPTY_MARKERS = {"", "none", "null", "n/a", "na", "no"}


def _as_list(value: Any) -> Any:
    """LLMs sometimes return null or a bare string where a list is expected."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    return value


class Outfit(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str
    top: str
    bottom: str
    outerwear: str | None = None
    footwear: str
    accessories: list[str] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    why_it_works: str

    @field_validator("accessories", "colors", mode="before")
    @classmethod
    def _coerce_lists(cls, value: Any) -> Any:
        return _as_list(value)

    @field_validator("outerwear", mode="before")
    @classmethod
    def _coerce_outerwear(cls, value: Any) -> Any:
        if isinstance(value, str) and value.strip().lower() in _EMPTY_MARKERS:
            return None
        return value


class StyleRecommendation(BaseModel):
    """The JSON document we ask the LLM to produce."""

    model_config = ConfigDict(str_strip_whitespace=True)

    style_name: str
    summary: str
    outfits: list[Outfit] = Field(min_length=1)
    tips: list[str] = Field(default_factory=list)

    @field_validator("tips", mode="before")
    @classmethod
    def _coerce_tips(cls, value: Any) -> Any:
        return _as_list(value)


class RecommendationResponse(BaseModel):
    id: int
    created_at: str
    provider: str
    recommendation: StyleRecommendation


class HistoryItem(RecommendationResponse):
    profile: dict[str, Any]
