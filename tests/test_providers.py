import json

import httpx
import pytest

from soc_copilot.models import Message
from soc_copilot.providers.base import ProviderError
from soc_copilot.providers.gemini import GeminiProvider
from soc_copilot.providers.local import ExtractiveProvider, OllamaProvider
from soc_copilot.providers.openai import OpenAIProvider, OpenRouterProvider
from soc_copilot.providers.router import FallbackProvider


def provider(cls, handler, name="openai"):
    return cls(
        name=name,
        model="test:free",
        base_url="https://example.invalid/v1",
        api_key="test-key",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_openai_tool_translation():
    def handler(request):
        assert json.loads(request.content)["messages"][0]["content"] == "hi"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "c1",
                                    "function": {
                                        "name": "estatisticas",
                                        "arguments": '{"periodo": {}}',
                                    },
                                }
                            ],
                        }
                    }
                ]
            },
        )

    response = provider(OpenAIProvider, handler).chat([Message(role="user", content="hi")])
    assert response.tool_calls[0].arguments == {"periodo": {}}


@pytest.mark.parametrize("status", [401, 429, 500, 503])
def test_fallback_on_http_errors_no_secret(status):
    primary = provider(
        OpenRouterProvider, lambda _: httpx.Response(status, text="secret-key"), "openrouter"
    )
    result = FallbackProvider([primary, ExtractiveProvider()]).chat(
        [Message(role="user", content="hi")]
    )
    assert result.provider == "extractive"
    assert result.failures == [f"openrouter: http_{status}"]
    assert "secret" not in str(result)


def test_timeout_and_invalid_response():
    def timeout(request):
        raise httpx.ReadTimeout("key must not leak", request=request)

    with pytest.raises(ProviderError, match="timeout"):
        provider(OpenAIProvider, timeout).chat([])
    with pytest.raises(ProviderError, match="invalid_response"):
        provider(OpenAIProvider, lambda _: httpx.Response(200, json={})).chat([])
    p = provider(
        OpenRouterProvider, lambda _: pytest.fail("must not call paid model"), "openrouter"
    )
    p.model = "paid/model"
    with pytest.raises(ProviderError, match="not_marked_free"):
        p.chat([])


def test_gemini_preserves_signature_and_function_result():
    requests = []
    raw = {
        "role": "model",
        "parts": [
            {
                "functionCall": {"id": "c1", "name": "estatisticas", "args": {}},
                "thoughtSignature": "opaque-signature",
            }
        ],
    }

    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"candidates": [{"content": raw, "finishReason": "STOP"}]})

    p = provider(GeminiProvider, handler, "gemini")
    messages = [Message(role="user", content="stats")]
    response = p.chat(messages)
    p.chat(
        [
            *messages,
            response.as_message(),
            Message(role="tool", name="estatisticas", tool_call_id="c1", content='{"total":2}'),
        ]
    )
    assert requests[1]["contents"][1] == raw
    assert requests[1]["contents"][2]["parts"][0]["functionResponse"]["id"] == "c1"


def test_responses_roundtrip_reasoning_and_tool_ids():
    requests = []
    output = [
        {"type": "reasoning", "id": "r1", "encrypted_content": "opaque", "summary": []},
        {
            "type": "function_call",
            "id": "fc1",
            "call_id": "c1",
            "name": "estatisticas",
            "arguments": "{}",
        },
    ]

    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"output": output, "status": "completed"})

    p = provider(OpenAIProvider, handler)
    p.api_mode = "responses"
    result = p.chat([Message(role="user", content="stats")])
    p.chat(
        [
            Message(role="user", content="stats"),
            result.as_message(),
            Message(role="tool", tool_call_id="c1", content='{"total":2}'),
        ]
    )
    assert requests[1]["input"][1:3] == output
    assert requests[1]["input"][3]["call_id"] == "c1"


def test_ollama_tools_and_results():
    requests = []

    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "message": {
                    "content": "",
                    "tool_calls": [
                        {"function": {"name": "estatisticas", "arguments": {"periodo": {}}}}
                    ],
                }
            },
        )

    p = provider(OllamaProvider, handler, "ollama")
    response = p.chat([Message(role="user", content="stats")])
    p.chat(
        [
            Message(role="user", content="stats"),
            response.as_message(),
            Message(
                role="tool", tool_call_id="ollama_0", name="estatisticas", content='{"total":2}'
            ),
        ]
    )
    assert requests[1]["stream"] is False
    assert requests[1]["messages"][1]["tool_calls"][0]["function"]["arguments"] == {"periodo": {}}
    assert requests[1]["messages"][2]["tool_name"] == "estatisticas"


def test_missing_key_and_invalid_tool_json_fall_back():
    p = provider(OpenAIProvider, lambda _: pytest.fail("missing key must not call HTTP"))
    p.api_key = ""
    assert FallbackProvider([p, ExtractiveProvider()]).chat([]).failures == [
        "openai: missing_api_key"
    ]
    p = provider(
        OpenAIProvider,
        lambda _: httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "id": "c1",
                                    "function": {"name": "estatisticas", "arguments": "not JSON"},
                                }
                            ]
                        }
                    }
                ]
            },
        ),
    )
    assert FallbackProvider([p, ExtractiveProvider()]).chat([]).provider == "extractive"


def test_all_providers_fail():
    p = provider(OpenAIProvider, lambda _: httpx.Response(503))
    with pytest.raises(ProviderError, match="http_503"):
        FallbackProvider([p]).chat([])
