import json

from soc_copilot.agent.service import Copilot
from soc_copilot.agent.tools import EvidenceRegistry, LocalTools
from soc_copilot.models import LLMResponse, ToolCall
from soc_copilot.providers.base import LLMProvider, portable_history
from soc_copilot.providers.local import ExtractiveProvider


def populated(settings, embedder, provider=None):
    copilot = Copilot(settings, embedder, provider or ExtractiveProvider())
    path = settings.data_dir / "logs.json"
    path.write_text(
        json.dumps(
            [
                {
                    "id": "A",
                    "message": "SSH failed login " * 100,
                    "timestamp": "2026-11-01T00:00:00Z",
                },
                {"id": "B", "message": "SQL injection", "timestamp": "2026-11-02T00:00:00Z"},
            ]
        )
    )
    copilot.ingest(path)
    return copilot


def test_stats_count_events_not_chunks_and_strict_args(settings, embedder):
    copilot = populated(settings, embedder)
    tools = LocalTools(copilot.store, EvidenceRegistry())
    assert copilot.store.count() > 2
    result = tools.execute(ToolCall(id="1", name="estatisticas", arguments={"periodo": {}}))
    assert result["total"] == 2
    assert (
        tools.execute(ToolCall(id="2", name="buscar_alertas", arguments={"limit": 100}))["error"]
        == "invalid_arguments"
    )
    assert (
        tools.execute(ToolCall(id="3", name="shell", arguments={"cmd": "whoami"}))["error"]
        == "unknown_tool"
    )
    result = tools.execute(
        ToolCall(
            id="4",
            name="estatisticas",
            arguments={"periodo": {"start": "2026-11-01T00:00:00Z", "end": "2026-11-01T23:59:59Z"}},
        )
    )
    assert result["total"] == 1


class ScriptedProvider(LLMProvider):
    name, model = "test", "test"

    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def chat(self, messages, tools=None):
        self.calls.append((list(messages), tools))
        return next(self.responses)


def test_tool_loop_and_citations(settings, embedder):
    p = ScriptedProvider(
        [
            LLMResponse(
                provider="test",
                model="test",
                tool_calls=[ToolCall(id="1", name="estatisticas", arguments={})],
            ),
            LLMResponse(
                provider="test", model="test", content="Há 2 registros na base. Exemplo: [S1]"
            ),
        ]
    )
    copilot = populated(settings, embedder, p)
    answer = copilot.ask("SSH", agent=True)
    assert answer.citations and answer.tool_trace == ["estatisticas: ok"]
    assert p.calls[1][0][-1].role == "tool"
    assert json.loads(p.calls[1][0][-1].content)["total"] == 2


def test_fabricated_citation_rejected_and_empty_base(settings, embedder):
    p = ScriptedProvider(
        [LLMResponse(provider="test", model="test", content="Ataque confirmado [S999]")]
    )
    copilot = populated(settings, embedder, p)
    answer = copilot.ask("SSH")
    assert not answer.citations and "invalid_citations" in answer.warnings
    assert "Ataque confirmado" not in answer.answer


def test_cross_provider_history_does_not_send_signatures():
    response = LLMResponse(
        provider="gemini",
        model="x",
        tool_calls=[ToolCall(id="1", name="estatisticas", arguments={})],
        native={"origin": "gemini:x", "gemini_content": {"signature": "secret"}},
    )
    converted = portable_history([response.as_message()], "openai:y")
    assert not converted[0].native and not converted[0].tool_calls
    assert "secret" not in converted[0].content


def test_empty_base_does_not_call_provider(settings, embedder):
    p = ScriptedProvider([])
    answer = Copilot(settings, embedder, p).ask("SSH")
    assert not p.calls and not answer.citations
    assert answer.provider == "none"


def test_agent_stops_at_round_limit(settings, embedder):
    settings.agent_max_rounds = 1
    tool_response = LLMResponse(
        provider="test",
        model="test",
        tool_calls=[ToolCall(id="1", name="estatisticas", arguments={})],
    )
    p = ScriptedProvider([tool_response, tool_response.model_copy(deep=True)])
    answer = populated(settings, embedder, p).ask("SSH", agent=True)
    assert len(p.calls) == 2
    assert p.calls[-1][1] is None
    assert "tool_limit" in answer.warnings
