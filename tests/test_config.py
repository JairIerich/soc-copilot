import pytest
from pydantic import ValidationError

from soc_copilot.config import Settings


def test_local_default_and_fallback_order():
    settings = Settings(_env_file=None, llm_fallbacks="gemini,extractive,gemini")
    assert settings.provider_order == ["extractive", "gemini"]
    assert not settings.openai_api_key.get_secret_value()


def test_invalid_chunk_and_provider():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, chunk_tokens=32, chunk_overlap=32)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_fallbacks="unknown")
