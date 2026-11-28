import json
from typing import Any
from urllib.parse import urlparse

from soc_copilot.models import LLMResponse, Message, ToolCall
from soc_copilot.providers.base import HTTPProvider, ProviderError, Tools, portable_history


def chat_messages(messages: list[Message]) -> list[dict[str, Any]]:
    result = []
    for message in messages:
        item: dict[str, Any] = {"role": message.role, "content": message.content}
        if message.tool_calls:
            item["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                }
                for call in message.tool_calls
            ]
        if message.role == "tool":
            item["tool_call_id"] = message.tool_call_id
        result.append(item)
    return result


class OpenAIProvider(HTTPProvider):
    api_mode: str = "chat_completions"

    def chat(self, messages: list[Message], tools: Tools | None = None) -> LLMResponse:
        if urlparse(self.base_url).hostname not in {"localhost", "127.0.0.1", "::1"}:
            self.require_key()
        messages = portable_history(messages, self.origin)
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            if self.api_mode == "responses":
                return self.responses(messages, tools, headers)
            payload: dict[str, Any] = {"model": self.model, "messages": chat_messages(messages)}
            # OpenRouter aceita max_tokens; modelos OpenAI recentes usam max_completion_tokens.
            payload["max_tokens" if self.name == "openrouter" else "max_completion_tokens"] = (
                self.max_tokens
            )
            if tools:
                payload.update(tools=tools, tool_choice="auto")
            data = self.post("/chat/completions", payload, headers)
            message = data["choices"][0]["message"]
            calls = [
                ToolCall(
                    id=call["id"],
                    name=call["function"]["name"],
                    arguments=json.loads(call["function"]["arguments"]),
                )
                for call in message.get("tool_calls") or []
            ]
            content = message.get("content") or ""
            if not content and not calls:
                raise ProviderError(self.name, "empty_response")
            return LLMResponse(
                content=content,
                tool_calls=calls,
                provider=self.name,
                model=self.model,
                native={"origin": self.origin},
            )
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(self.name, "invalid_response") from exc

    def responses(
        self, messages: list[Message], tools: Tools | None, headers: dict[str, str]
    ) -> LLMResponse:
        items: list[dict[str, Any]] = []
        for message in messages:
            if message.native.get("response_items"):
                items.extend(message.native["response_items"])
            elif message.role == "tool":
                items.append(
                    {
                        "type": "function_call_output",
                        "call_id": message.tool_call_id,
                        "output": message.content,
                    }
                )
            else:
                items.append({"role": message.role, "content": message.content})
                for call in message.tool_calls:
                    items.append(
                        {
                            "type": "function_call",
                            "call_id": call.id,
                            "name": call.name,
                            "arguments": json.dumps(call.arguments),
                        }
                    )
        payload: dict[str, Any] = {
            "model": self.model,
            "input": items,
            "store": False,
            "include": ["reasoning.encrypted_content"],
            "max_output_tokens": self.max_tokens,
        }
        if tools:
            payload["tools"] = [
                {"type": "function", **tool["function"], "strict": False} for tool in tools
            ]
        data = self.post("/responses", payload, headers)
        if data.get("status") in {"failed", "incomplete"}:
            raise ProviderError(self.name, "incomplete_response")
        output = data["output"]
        calls = [
            ToolCall(id=item["call_id"], name=item["name"], arguments=json.loads(item["arguments"]))
            for item in output
            if item["type"] == "function_call"
        ]
        content = "\n".join(
            part["text"]
            for item in output
            if item["type"] == "message"
            for part in item.get("content", [])
            if part["type"] == "output_text"
        )
        if not content and not calls:
            raise ProviderError(self.name, "empty_response")
        return LLMResponse(
            content=content,
            tool_calls=calls,
            provider=self.name,
            model=self.model,
            native={"origin": self.origin, "response_items": output},
        )


class OpenRouterProvider(OpenAIProvider):
    free_only: bool = True

    def chat(self, messages: list[Message], tools: Tools | None = None) -> LLMResponse:
        if self.free_only and self.model != "openrouter/free" and not self.model.endswith(":free"):
            raise ProviderError(self.name, "model_not_marked_free")
        return super().chat(messages, tools)
