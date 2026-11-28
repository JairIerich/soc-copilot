import json
from typing import Any

from soc_copilot.models import LLMResponse, Message, ToolCall
from soc_copilot.providers.base import (
    HTTPProvider,
    LLMProvider,
    ProviderError,
    Tools,
    portable_history,
)
from soc_copilot.providers.openai import chat_messages


class ExtractiveProvider(LLMProvider):
    """Baseline offline: extrai o melhor trecho; não simula geração ou tool calling."""

    name = "extractive"
    model = "evidence-baseline-v1"

    def chat(self, messages: list[Message], tools: Tools | None = None) -> LLMResponse:
        evidence: list[dict[str, Any]] = []
        for message in messages:
            if message.role != "user":
                continue
            try:
                payload = json.loads(message.content)
                if isinstance(payload, dict):
                    evidence = payload.get("evidence", evidence)
            except ValueError:
                continue
        content = "Não há evidência suficiente na base local para responder."
        if evidence:
            best = evidence[0]
            excerpt = best["excerpt"].split(" | ")[0]
            content = f"Evidência mais próxima encontrada: {excerpt} [{best['id']}]"
        return LLMResponse(content=content, provider=self.name, model=self.model)


class OllamaProvider(HTTPProvider):
    def chat(self, messages: list[Message], tools: Tools | None = None) -> LLMResponse:
        messages = portable_history(messages, self.origin)
        wire = chat_messages(messages)
        for item, message in zip(wire, messages, strict=True):
            for call in item.get("tool_calls", []):
                call["function"]["arguments"] = json.loads(call["function"]["arguments"])
            if message.role == "tool":
                item["tool_name"] = message.name
                item.pop("tool_call_id", None)
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": wire,
            "stream": False,
            "options": {"temperature": 0, "num_predict": self.max_tokens},
        }
        if tools:
            payload["tools"] = tools
        data = self.post("/api/chat", payload)
        try:
            raw = data["message"]
            calls = [
                ToolCall(
                    id=call.get("id", f"ollama_{i}"),
                    name=call["function"]["name"],
                    arguments=call["function"]["arguments"],
                )
                for i, call in enumerate(raw.get("tool_calls") or [])
            ]
            content = raw.get("content") or ""
            if not content and not calls:
                raise ProviderError(self.name, "empty_response")
            return LLMResponse(
                content=content,
                tool_calls=calls,
                provider=self.name,
                model=self.model,
                native={"origin": self.origin},
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderError(self.name, "invalid_response") from exc
