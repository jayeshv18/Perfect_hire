from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.config import get_settings
from app.utils.exceptions import LocalModelUnavailableError


class LocalLLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, **kwargs: Any) -> str:
        raise NotImplementedError


class OllamaLocalProvider(LocalLLMProvider):
    def __init__(self) -> None:
        self.settings = get_settings()

    def generate(self, prompt: str, **kwargs: Any) -> str:
        if not self.settings.llm_enabled:
            return "LLM disabled; returning a deterministic placeholder response."
        if not self.settings.llm_model_path:
            raise LocalModelUnavailableError("LLM_MODEL_PATH is not configured.")
        return f"Demo local model response for: {prompt[:120]}"


class LocalLLMService:
    def __init__(self, provider: LocalLLMProvider | None = None) -> None:
        self.provider = provider or OllamaLocalProvider()

    def generate(self, prompt: str, **kwargs: Any) -> str:
        return self.provider.generate(prompt, **kwargs)


__all__ = ["LocalLLMProvider", "LocalLLMService", "OllamaLocalProvider"]
