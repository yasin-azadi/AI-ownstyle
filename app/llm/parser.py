"""Turn raw LLM text into a validated StyleRecommendation."""
import json
import re
from typing import Any

from pydantic import ValidationError

from app.core.exceptions import LLMOutputError
from app.schema import StyleRecommendation

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_json(text: str) -> dict[str, Any]:
    """Find a JSON object in model output, tolerating code fences and surrounding prose."""
    candidate = text.strip()

    fenced = _FENCE.search(candidate)
    if fenced:
        candidate = fenced.group(1).strip()

    try:
        data = json.loads(candidate)
    except json.JSONDecodeError:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start == -1 or end <= start:
            raise LLMOutputError("The model reply does not contain a JSON object.") from None
        try:
            data = json.loads(candidate[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMOutputError(f"The model reply is not valid JSON: {exc}") from None

    if not isinstance(data, dict):
        raise LLMOutputError("The model reply must be a JSON object.")
    return data


def parse_recommendation(text: str) -> StyleRecommendation:
    """Parse and validate the model reply against the StyleRecommendation schema."""
    data = extract_json(text)
    try:
        return StyleRecommendation.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()[:5]
        )
        raise LLMOutputError(f"The model JSON does not match the schema ({problems}).") from None
