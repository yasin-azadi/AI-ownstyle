"""Pick the LLM provider selected in the settings."""
from app.core.config import Settings
from app.llm.api_provider import ApiProvider
from app.llm.base import BaseLLMProvider
from app.llm.local_provider import LocalProvider
from app.llm.mock_provider import MockProvider


def build_provider(settings: Settings) -> BaseLLMProvider:
    if settings.llm_provider == "api":
        return ApiProvider(settings)
    if settings.llm_provider == "local":
        return LocalProvider(settings)
    return MockProvider(outfit_count=settings.outfit_count)
