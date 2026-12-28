from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import settings


class LLMNotConfiguredError(RuntimeError):
    """Raised when no LLM provider or API key is configured."""


class LLMProviderError(RuntimeError):
    """Raised when an upstream LLM API call fails."""


@dataclass
class ChatTurn:
    role: str  # user | assistant
    content: str


class LLMProvider(Protocol):
    def generate_json(
        self,
        *,
        system_prompt: str,
        history: list[ChatTurn],
        user_message: str,
    ) -> str: ...


class GeminiProvider:
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.model = model or "gemini-2.5-flash"

    def generate_json(
        self,
        *,
        system_prompt: str,
        history: list[ChatTurn],
        user_message: str,
    ) -> str:
        contents = [
            {
                "role": "model" if turn.role == "assistant" else "user",
                "parts": [{"text": turn.content}],
            }
            for turn in history
        ]
        contents.append({"role": "user", "parts": [{"text": user_message}]})

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(url, params={"key": self.api_key}, json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"Gemini request failed: {exc}") from exc

        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMProviderError("Gemini returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(part.get("text", "") for part in parts).strip()


class OpenAIProvider:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key
        self.model = model or "gpt-4o-mini"

    def generate_json(
        self,
        *,
        system_prompt: str,
        history: list[ChatTurn],
        user_message: str,
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend({"role": turn.role, "content": turn.content} for turn in history)
        messages.append({"role": "user", "content": user_message})

        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": 0.2,
                        "response_format": {"type": "json_object"},
                    },
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"OpenAI request failed: {exc}") from exc

        choices = data.get("choices") or []
        if not choices:
            raise LLMProviderError("OpenAI returned no choices.")
        return str(choices[0].get("message", {}).get("content", "")).strip()


class AnthropicProvider:
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-latest") -> None:
        self.api_key = api_key
        self.model = model or "claude-3-5-sonnet-latest"

    def generate_json(
        self,
        *,
        system_prompt: str,
        history: list[ChatTurn],
        user_message: str,
    ) -> str:
        messages = [{"role": turn.role, "content": turn.content} for turn in history]
        messages.append({"role": "user", "content": user_message})

        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                    },
                    json={
                        "model": self.model,
                        "max_tokens": 1400,
                        "system": system_prompt,
                        "messages": messages,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"Anthropic request failed: {exc}") from exc

        blocks = data.get("content") or []
        return "".join(
            block.get("text", "") for block in blocks if block.get("type") == "text"
        ).strip()


def get_llm_provider() -> LLMProvider:
    """Instantiate the configured external LLM provider from environment settings."""
    if not settings.llm_configured:
        raise LLMNotConfiguredError(
            "No LLM API key is configured. Set LLM_PROVIDER and LLM_API_KEY in .env to chat with Copilot."
        )

    provider = settings.llm_provider
    api_key = settings.llm_api_key.strip()
    model = settings.llm_model.strip()

    if provider == "gemini":
        return GeminiProvider(api_key=api_key, model=model or "gemini-2.5-flash")
    if provider == "openai":
        return OpenAIProvider(api_key=api_key, model=model or "gpt-4o-mini")
    if provider == "anthropic":
        return AnthropicProvider(api_key=api_key, model=model or "claude-3-5-sonnet-latest")

    raise LLMNotConfiguredError("Unsupported LLM provider.")
