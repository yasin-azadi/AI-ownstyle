"""Provider 2: a GGUF model file stored inside the project, run in-process with llama-cpp-python."""
import asyncio
import logging
import threading
from typing import Any

from app.core.config import Settings
from app.core.exceptions import LLMConfigError, LLMError
from app.llm.base import BaseLLMProvider, Message

logger = logging.getLogger("ownstyle.llm.local")

# Loading a model is slow and memory hungry: load it once per process and reuse it.
_MODEL_CACHE: dict[str, Any] = {}
_LOAD_LOCK = threading.Lock()
# llama.cpp contexts are not thread-safe: serialize generation calls.
_INFERENCE_LOCK = threading.Lock()


class LocalProvider(BaseLLMProvider):
    name = "local"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        model_file = settings.local_model_file
        if not model_file.is_file():
            raise LLMConfigError(
                f"Local model file not found: {model_file}. "
                "Place a .gguf file there or change LLM_LOCAL_MODEL_PATH."
            )
        self._model_file = model_file

    def _load_model(self) -> Any:
        key = str(self._model_file)
        with _LOAD_LOCK:
            if key not in _MODEL_CACHE:
                try:
                    from llama_cpp import Llama
                except ImportError as exc:
                    raise LLMConfigError(
                        "llama-cpp-python is not installed. Run: pip install -r requirements-local.txt"
                    ) from exc
                logger.info("Loading local model %s ...", key)
                _MODEL_CACHE[key] = Llama(
                    model_path=key,
                    n_ctx=self._settings.llm_local_n_ctx,
                    n_threads=self._settings.llm_local_n_threads,
                    verbose=False,
                )
            return _MODEL_CACHE[key]

    def _complete_sync(self, messages: list[Message]) -> str:
        model = self._load_model()
        try:
            with _INFERENCE_LOCK:
                result = model.create_chat_completion(
                    messages=messages,
                    temperature=self._settings.llm_temperature,
                    response_format={"type": "json_object"},
                )
            return result["choices"][0]["message"]["content"] or ""
        except LLMError:
            raise
        except Exception as exc:  # llama.cpp raises a variety of RuntimeError/ValueError types
            raise LLMError(f"Local model inference failed: {exc.__class__.__name__}") from exc

    async def complete(self, messages: list[Message]) -> str:
        return await asyncio.to_thread(self._complete_sync, messages)
