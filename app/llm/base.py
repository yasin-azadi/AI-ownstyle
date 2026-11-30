"""Common interface every LLM backend implements."""
from abc import ABC, abstractmethod

# A chat message in the OpenAI-style format: {"role": "system" | "user" | "assistant", "content": "..."}
Message = dict[str, str]


class BaseLLMProvider(ABC):
    """To add a new backend: subclass this, implement `complete`, register it in factory.py."""

    #: Short identifier stored with every recommendation in the database.
    name: str = "base"

    @abstractmethod
    async def complete(self, messages: list[Message]) -> str:
        """Send chat messages to the model and return the raw text of its reply."""
