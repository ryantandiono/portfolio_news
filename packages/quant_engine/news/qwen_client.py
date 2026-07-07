"""OpenAI-compatible client for Alibaba DashScope Qwen models."""

from __future__ import annotations

import logging
import os

from openai import APIStatusError, OpenAI

DEFAULT_QWEN_BASE_URL = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
DEFAULT_QWEN_MODEL = "qwen3.6-flash"
DASHSCOPE_CN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

logger = logging.getLogger(__name__)


def _resolve_api_key(api_key: str | None = None) -> str | None:
    return api_key or os.getenv("QWEN_API_KEY") or os.getenv("DASHSCOPE_API_KEY")


def resolve_qwen_base_url(base_url: str | None = None) -> str:
    """Return a DashScope-compatible base URL for Qwen chat completions."""
    url = (base_url or os.getenv("QWEN_BASE_URL") or DEFAULT_QWEN_BASE_URL).strip().rstrip("/")
    lower = url.lower()

    if "api.openai.com" in lower:
        logger.warning(
            "QWEN_BASE_URL points to OpenAI (%s). Qwen models must use DashScope: %s",
            url,
            DEFAULT_QWEN_BASE_URL,
        )
        return DEFAULT_QWEN_BASE_URL

    if lower.endswith("/chat/completions"):
        url = url[: -len("/chat/completions")].rstrip("/")

    if "dashscope" in lower or lower.endswith("/v1"):
        return url

    logger.warning(
        "Unrecognized QWEN_BASE_URL (%s). Falling back to DashScope: %s",
        url,
        DEFAULT_QWEN_BASE_URL,
    )
    return DEFAULT_QWEN_BASE_URL


def get_qwen_client(
    api_key: str | None = None,
    base_url: str | None = None,
) -> OpenAI | None:
    key = _resolve_api_key(api_key)
    if not key:
        return None
    return OpenAI(
        api_key=key,
        base_url=resolve_qwen_base_url(base_url),
    )


def _format_qwen_api_error(exc: Exception, base_url: str) -> str:
    message = str(exc)
    if "api.openai.com" in base_url.lower() or "unsupported_country_region_territory" in message:
        return (
            "Qwen API is misconfigured. Use a DashScope API key in QWEN_API_KEY and set "
            f"QWEN_BASE_URL to {DEFAULT_QWEN_BASE_URL} (not api.openai.com)."
        )
    if isinstance(exc, APIStatusError) and exc.status_code == 401:
        return (
            "Qwen API key rejected. QWEN_API_KEY must be a DashScope key from Alibaba Cloud "
            "Model Studio, not an OpenAI key."
        )
    return f"Qwen API request failed: {message}"


def qwen_chat(
    system: str,
    user: str,
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
) -> str:
    resolved_base_url = resolve_qwen_base_url(base_url)
    client = get_qwen_client(api_key=api_key, base_url=resolved_base_url)
    if client is None:
        return ""

    try:
        response = client.chat.completions.create(
            model=model or os.getenv("QWEN_MODEL", DEFAULT_QWEN_MODEL),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
        )
    except Exception as exc:
        raise RuntimeError(_format_qwen_api_error(exc, resolved_base_url)) from exc

    return response.choices[0].message.content or ""
