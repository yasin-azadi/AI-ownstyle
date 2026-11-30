"""StyleService: build the prompt, call the provider, validate the answer (with one repair retry)."""
import logging

from app.core.exceptions import LLMOutputError
from app.llm.base import BaseLLMProvider
from app.llm.parser import parse_recommendation
from app.llm.prompts import build_messages
from app.schema import StyleRecommendation, UserProfile

logger = logging.getLogger("ownstyle.llm")


class StyleService:
    def __init__(self, provider: BaseLLMProvider, outfit_count: int = 3) -> None:
        self.provider = provider
        self.outfit_count = outfit_count

    async def recommend(self, profile: UserProfile) -> StyleRecommendation:
        messages = build_messages(profile, self.outfit_count)

        raw = await self.provider.complete(messages)
        try:
            recommendation = parse_recommendation(raw)
        except LLMOutputError as first_error:
            logger.warning("Invalid LLM output, retrying once: %s", first_error)
            messages = messages + [
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": (
                        f"Your previous reply was invalid: {first_error} "
                        "Reply again with ONLY the corrected JSON object that follows the schema."
                    ),
                },
            ]
            raw = await self.provider.complete(messages)
            recommendation = parse_recommendation(raw)  # raises LLMOutputError on a second failure

        recommendation.outfits = recommendation.outfits[: self.outfit_count]
        return recommendation
