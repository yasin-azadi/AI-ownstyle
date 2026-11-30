"""Input model: what the user tells OWNSTYLE about themselves."""
import re
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class Gender(str, Enum):
    male = "male"
    female = "female"
    non_binary = "non_binary"
    prefer_not_to_say = "prefer_not_to_say"


class BodyType(str, Enum):
    slim = "slim"
    average = "average"
    athletic = "athletic"
    broad = "broad"
    curvy = "curvy"
    plus_size = "plus_size"


class SkinUndertone(str, Enum):
    warm = "warm"
    cool = "cool"
    neutral = "neutral"


class Occasion(str, Enum):
    casual = "casual"
    work = "work"
    formal = "formal"
    party = "party"
    date = "date"
    sport = "sport"
    travel = "travel"


class Season(str, Enum):
    spring = "spring"
    summer = "summer"
    autumn = "autumn"
    winter = "winter"


class StylePreference(str, Enum):
    any = "any"
    minimalist = "minimalist"
    streetwear = "streetwear"
    classic = "classic"
    sporty = "sporty"
    bohemian = "bohemian"
    smart_casual = "smart_casual"


class Budget(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class UserProfile(BaseModel):
    """Everything the stylist needs to know. Optional fields may be omitted."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    age: int = Field(..., ge=10, le=100)
    gender: Gender
    height_cm: int = Field(..., ge=100, le=250)
    weight_kg: float | None = Field(None, ge=25, le=300)
    body_type: BodyType | None = None
    skin_undertone: SkinUndertone | None = None

    occasion: Occasion
    season: Season
    style_preference: StylePreference = StylePreference.any
    budget: Budget = Budget.medium

    favorite_colors: list[str] = Field(default_factory=list)
    notes: str | None = Field(None, max_length=300)

    @field_validator("favorite_colors")
    @classmethod
    def _clean_colors(cls, colors: list[str]) -> list[str]:
        cleaned: list[str] = []
        for color in colors:
            color = _CONTROL_CHARS.sub("", color).strip()
            if not color:
                continue
            if len(color) > 30:
                raise ValueError("each color must be at most 30 characters")
            cleaned.append(color)
        if len(cleaned) > 6:
            raise ValueError("at most 6 favorite colors are allowed")
        return cleaned

    @field_validator("notes")
    @classmethod
    def _clean_notes(cls, notes: str | None) -> str | None:
        if notes is None:
            return None
        notes = _CONTROL_CHARS.sub("", notes).strip()
        return notes or None
