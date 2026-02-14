"""
LLM adapter: single interface for chat completion; swap providers via implementation.

Supported: OpenAI. Optional: Anthropic, Ollama (add later).
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Optional

# Lazy import so the package works without openai installed
# def _openai_client():
#     import openai
#     return openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


class LLMAdapter(ABC):
    """Abstract adapter for chat completion."""

    @abstractmethod
    def complete(
        self,
        user_content: str,
        system_content: Optional[str] = None,
        max_tokens: int = 2000,
    ) -> str:
        """Return the model's text response. Raises on API/key errors."""
        ...


class OpenAIAdapter(LLMAdapter):
    """OpenAI Chat Completions API (gpt-4o-mini or gpt-4o)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
    ) -> None:
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.model = model

    def complete(
        self,
        user_content: str,
        system_content: Optional[str] = None,
        max_tokens: int = 2000,
    ) -> str:
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not set. Set OPENAI_API_KEY in the environment or pass api_key= to OpenAIAdapter."
            )
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("Install the openai package: pip install openai") from None

        client = OpenAI(api_key=self.api_key)
        messages = []
        if system_content:
            messages.append({"role": "system", "content": system_content})
        messages.append({"role": "user", "content": user_content})
        resp = client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
        )
        choice = resp.choices[0] if resp.choices else None
        if not choice or not getattr(choice, "message", None):
            return ""
        return (choice.message.content or "").strip()


def get_default_llm() -> Optional[LLMAdapter]:
    """Return an LLM adapter if a supported API key is set, else None."""
    if os.environ.get("OPENAI_API_KEY"):
        return OpenAIAdapter()
    return None
