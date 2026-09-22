from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Any

from app.config import get_settings
from app.utils.exceptions import LocalModelUnavailableError

logger = logging.getLogger(__name__)

class LocalLLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, **kwargs: Any) -> str:
        raise NotImplementedError

class OllamaLocalProvider(LocalLLMProvider):
    def __init__(self) -> None:
        self.settings = get_settings()
        # Normalizing URL to ensure it points to /api/chat
        base = self.settings.ollama_base_url.rstrip("/")
        base = base.removesuffix("/api/generate")
        if base.endswith("/api/chat"):
            self.base_url = base
        else:
            self.base_url = f"{base}/api/chat"
            
        self.model = self.settings.llm_model_path if self.settings.llm_model_path else self.settings.llm_model
        self.last_metrics: dict[str, Any] = {}

    def generate(self, prompt: str, **kwargs: Any) -> str:
        if not self.settings.llm_enabled:
            raise LocalModelUnavailableError("LLM is disabled via settings.")
        
        task_profile = kwargs.get("task_profile", "SUMMARY")
        
        # Profile Configuration
        think = False
        num_predict = 500
        temperature = 0.1
        
        if task_profile == "EXTRACTION":
            num_predict = 1500
            temperature = 0.0
        elif task_profile == "INTERVIEW":
            num_predict = 800
            temperature = 0.3
            
        # Overrides if explicitly provided
        num_predict = kwargs.get("num_predict", num_predict)
        
        data = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "think": think,
            "options": {
                "temperature": temperature,
                "num_predict": num_predict
            }
        }
        
        if "format" in kwargs:
            data["format"] = kwargs["format"]
            
        req = urllib.request.Request(
            self.base_url,
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        
        try:
            with urllib.request.urlopen(req, timeout=self.settings.llm_timeout_seconds) as response:
                result = json.loads(response.read().decode("utf-8"))
                
                # Extract metrics
                self.last_metrics = {
                    "model": result.get("model"),
                    "endpoint": self.base_url,
                    "task_profile": task_profile,
                    "prompt_eval_count": result.get("prompt_eval_count"),
                    "eval_count": result.get("eval_count"),
                    "total_duration": result.get("total_duration"),
                    "load_duration": result.get("load_duration"),
                    "eval_duration": result.get("eval_duration"),
                    "response_size": len(result.get("message", {}).get("content", ""))
                }
                
                return str(result.get("message", {}).get("content", ""))
        except (urllib.error.URLError, TimeoutError) as e:
            raise LocalModelUnavailableError(f"Local model unavailable/configuration error: {e}")

class LocalLLMService:
    def __init__(self, provider: LocalLLMProvider | None = None) -> None:
        self.provider = provider or OllamaLocalProvider()

    def generate(self, prompt: str, **kwargs: Any) -> str:
        return self.provider.generate(prompt, **kwargs)

__all__ = ["LocalLLMProvider", "LocalLLMService", "OllamaLocalProvider"]
