"""Exceptions shared between the LLM layer and the API layer."""


class LLMError(Exception):
    """Base class for every failure that happens while talking to a language model."""


class LLMConfigError(LLMError):
    """The selected LLM provider is missing configuration (API key, model file, package...)."""


class LLMOutputError(LLMError):
    """The model answered, but not with valid JSON matching the expected schema."""
