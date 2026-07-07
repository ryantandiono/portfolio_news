from unittest.mock import MagicMock, patch

import pytest

from quant_engine.news.qwen_client import (
    DEFAULT_QWEN_BASE_URL,
    _format_qwen_api_error,
    qwen_chat,
    resolve_qwen_base_url,
)


def test_resolve_qwen_base_url_rejects_openai_endpoint():
    assert (
        resolve_qwen_base_url("https://api.openai.com/v1")
        == DEFAULT_QWEN_BASE_URL
    )


def test_resolve_qwen_base_url_keeps_dashscope_endpoint():
    dashscope = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    assert resolve_qwen_base_url(dashscope) == dashscope


def test_resolve_qwen_base_url_strips_chat_completions_suffix():
    dashscope = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    assert (
        resolve_qwen_base_url(f"{dashscope}/chat/completions")
        == dashscope
    )


def test_format_qwen_api_error_explains_openai_misconfiguration():
    message = _format_qwen_api_error(
        Exception(
            "Error code: 403 - {'error': {'code': 'unsupported_country_region_territory'}}"
        ),
        "https://api.openai.com/v1",
    )
    assert "DashScope" in message
    assert "api.openai.com" in message


@patch("quant_engine.news.qwen_client.get_qwen_client")
def test_qwen_chat_wraps_provider_errors(mock_get_client):
    client = MagicMock()
    client.chat.completions.create.side_effect = Exception(
        "Error code: 403 - {'error': {'code': 'unsupported_country_region_territory'}}"
    )
    mock_get_client.return_value = client

    with pytest.raises(RuntimeError, match="DashScope"):
        qwen_chat("system", "user", base_url="https://api.openai.com/v1", api_key="test-key")
