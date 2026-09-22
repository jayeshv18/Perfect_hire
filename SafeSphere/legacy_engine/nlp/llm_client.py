"""Pluggable LLM client with strict schema-constrained output and safety.

No provider configured -> returns None so callers use deterministic fallbacks.
All document content passes through the untrusted-content wrapper.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Callable

from app.config import security as security_cfg
from app.security.prompt_safety import build_llm_payload

_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


class LLMUnavailableError(RuntimeError):
    pass


class LLMClient:
    def __init__(self) -> None:
        cfg = security_cfg()["nlp"]
        self.provider = cfg.get("llm_provider")
        self.model = cfg.get("llm_model")
        self.schema_retries = int(cfg.get("schema_retries", 1))
        self.redact = bool(cfg.get("pii_redact_before_llm", True))

    @property
    def available(self) -> bool:
        return bool(self.provider)

    # -- low-level ------------------------------------------------------------
    def chat(self, instruction: str, untrusted_content: str) -> str | None:
        if not self.available:
            return None
        messages = build_llm_payload(instruction, self.redact_pii(untrusted_content))
        if self.provider == "ollama":
            return self._call_ollama(messages)
        if self.provider == "openai":
            return self._call_openai(messages)
        raise LLMUnavailableError(f"unknown provider {self.provider}")

    def generate_structured(self, instruction: str, untrusted_content: str) -> dict[str, Any] | None:
        """Return a dict parsed from LLM JSON or None if unavailable/invalid."""
        if not self.available:
            return None
        for _ in range(max(1, self.schema_retries + 1)):
            raw = self.chat(instruction, untrusted_content)
            parsed = self._parse_json(raw)
            if parsed is not None:
                return parsed
        return None

    # -- helpers --------------------------------------------------------------
    def redact_pii(self, content: str) -> str:
        if not self.redact:
            return content
        content = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[EMAIL]", content)
        content = re.sub(r"\+?\d[0-9()\-\s\.]{7,}\d", "[PHONE]", content)
        return content

    @staticmethod
    def _parse_json(raw: str | None) -> dict[str, Any] | None:
        if not raw:
            return None
        m = _JSON_OBJECT.search(raw)
        if not m:
            return None
        try:
            obj = json.loads(m.group(0))
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            return None

    def _call_ollama(self, messages: list[dict]) -> str:
        import urllib.request

        payload = json.dumps(
            {"model": self.model, "messages": messages, "stream": False, "format": "json"}
        ).encode("utf-8")
        req = urllib.request.Request(
            "http://localhost:11434/api/chat", data=payload, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("message", {}).get("content", "") or data.get("response", "")

    def _call_openai(self, messages: list[dict]) -> str:
        from openai import OpenAI

        key = os.environ.get(security_cfg()["nlp"].get("llm_api_key_env") or "OPENAI_API_KEY", "")
        client = OpenAI(api_key=key)
        resp = client.chat.completions.create(model=self.model, messages=messages, temperature=0.0)
        return resp.choices[0].message.content or ""