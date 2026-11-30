"""Schema: Pydantic models for requests and responses."""
from app.schema.profile import (
    BodyType,
    Budget,
    Gender,
    Occasion,
    Season,
    SkinUndertone,
    StylePreference,
    UserProfile,
)
from app.schema.recommendation import (
    HistoryItem,
    Outfit,
    RecommendationResponse,
    StyleRecommendation,
)

__all__ = [
    "BodyType",
    "Budget",
    "Gender",
    "HistoryItem",
    "Occasion",
    "Outfit",
    "RecommendationResponse",
    "Season",
    "SkinUndertone",
    "StylePreference",
    "StyleRecommendation",
    "UserProfile",
]
