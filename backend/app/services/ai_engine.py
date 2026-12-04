from __future__ import annotations

import json
import re
from typing import Any

import httpx

from ..config import get_settings


class AIEngine:
    """Unified LLM client supporting Gemini, OpenAI, and deterministic local fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def active_provider(self) -> str:
        return self.settings.ai_provider_name

    def generate_json(self, system_prompt: str, user_prompt: str, fallback: dict[str, Any]) -> tuple[dict[str, Any], str]:
        if self.settings.gemini_api_key.strip():
            result = self._call_gemini(system_prompt, user_prompt)
            if result is not None:
                return result, f"gemini:{self.settings.gemini_model}"
        if self.settings.openai_api_key.strip():
            result = self._call_openai(system_prompt, user_prompt)
            if result is not None:
                return result, f"openai:{self.settings.openai_model}"
        return fallback, "local_heuristic"

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
        )
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"{system_prompt}\n\n{user_prompt}\n\nReturn valid JSON only."}],
                }
            ],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4},
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return self._parse_json_blob(text)
        except Exception:
            return None

    def _call_openai(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.openai_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.4,
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"]
                return self._parse_json_blob(text)
        except Exception:
            return None

    @staticmethod
    def _parse_json_blob(text: str) -> dict[str, Any] | None:
        cleaned = text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None
