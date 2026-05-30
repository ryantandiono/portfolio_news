"""OpenAI-compatible client for Alibaba DashScope Qwen models."""

from __future__ import annotations

import os

from openai import OpenAI

DEFAULT_QWEN_BASE_URL = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
DEFAULT_QWEN_MODEL = "qwen3.6-flash"


def _resolve_api_key(api_key: str | None = None) -> str | None:
    return api_key or os.getenv("QWEN_API_KEY") or os.getenv("DASHSCOPE_API_KEY")


def get_qwen_client(
    api_key: str | None = None,
    base_url: str | None = None,
) -> OpenAI | None:
    key = _resolve_api_key(api_key)
    if not key:
        return None
    return OpenAI(
        api_key=key,
        base_url=base_url or os.getenv("QWEN_BASE_URL", DEFAULT_QWEN_BASE_URL),
    )


def qwen_chat(
    system: str,
    user: str,
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
) -> str:
    client = get_qwen_client(api_key=api_key, base_url=base_url)
    if client is None:
        return ""

    response = client.chat.completions.create(
        model=model or os.getenv("QWEN_MODEL", DEFAULT_QWEN_MODEL),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content or ""
