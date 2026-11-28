import json
from typing import Any
from urllib.parse import quote

from soc_copilot.models import LLMResponse, Message, ToolCall
from soc_copilot.providers.base import HTTPProvider, ProviderError, Tools, portable_history


class GeminiProvider(HTTPProvider):
    def chat(self, messages: list[Message], tools: Tools | None = None) -> LLMResponse:
        self.require_key()
        messages = portable_history(messages, self.origin)
        system = "\n".join(m.content for m in messages if m.role == "system")
        contents: list[dict[str, Any]] = []
        for message in messages:
            if message.role == "system":
                continue
            if message.native.get("gemini_content"):
                contents.append(message.native["gemini_content"])
                continue
            parts: list[dict[str, Any]] = []
            if message.role == "tool":
                parts.append(
                    {
                        "functionResponse": {
                            "name": message.name,
                            "id": message.tool_call_id,
                            "response": json.loads(message.content),
                        }
                    }
                )
            else:
                if message.content:
                    parts.append({"text": message.content})
                for call in message.tool_calls:
                    parts.append(
                        {"functionCall": {"name": call.name, "args": call.arguments, "id": call.id}}
                    )
            role = "model" if message.role == "assistant" else "user"
            if contents and contents[-1]["role"] == role:
                # Acrescenta partes sem concatenar ou modificar partes assinadas.
                contents[-1] = {"role": role, "parts": [*contents[-1]["parts"], *parts]}
            else:
                contents.append({"role": role, "parts": parts})
        payload: dict[str, Any] = {
            "contents": contents,
            "systemInstruction": {"parts": [{"text": system}]},
            "generationConfig": {"maxOutputTokens": self.max_tokens},
        }
        if tools:
            payload["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": tool["function"]["name"],
                            "description": tool["function"]["description"],
                            "parametersJsonSchema": tool["function"]["parameters"],
                        }
                        for tool in tools
                    ]
                }
            ]
        data = self.post(
            f"/models/{quote(self.model, safe='')}:generateContent",
            payload,
            {"x-goog-api-key": self.api_key},
        )
        try:
            candidate = data["candidates"][0]
            if candidate.get("finishReason", "STOP") not in {"STOP"}:
                raise ProviderError(self.name, "blocked_or_incomplete")
            raw = candidate["content"]
            calls, texts = [], []
            for index, part in enumerate(raw["parts"]):
                if "functionCall" in part:
                    call = part["functionCall"]
                    calls.append(
                        ToolCall(
                            id=call.get("id", f"gemini_{index}"),
                            name=call["name"],
                            arguments=call.get("args", {}),
                        )
                    )
                if "text" in part and not part.get("thought"):
                    texts.append(part["text"])
            if not texts and not calls:
                raise ProviderError(self.name, "empty_response")
            return LLMResponse(
                content="\n".join(texts),
                tool_calls=calls,
                provider=self.name,
                model=self.model,
                native={"origin": self.origin, "gemini_content": raw},
            )
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(self.name, "invalid_response") from exc
