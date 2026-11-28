import logging

from soc_copilot.config import Settings
from soc_copilot.models import LLMResponse, Message
from soc_copilot.providers.base import HTTPProvider, LLMProvider, ProviderError, Tools
from soc_copilot.providers.gemini import GeminiProvider
from soc_copilot.providers.local import ExtractiveProvider, OllamaProvider
from soc_copilot.providers.openai import OpenAIProvider, OpenRouterProvider

logger = logging.getLogger(__name__)


class FallbackProvider(LLMProvider):
    name = "fallback"
    model = "configured-chain"

    def __init__(self, providers: list[LLMProvider]) -> None:
        if not providers:
            raise ValueError("lista de provedores vazia")
        self.providers = providers

    def chat(self, messages: list[Message], tools: Tools | None = None) -> LLMResponse:
        failures: list[str] = []
        for provider in self.providers:
            try:
                response = provider.chat(messages, tools)
                response.failures = failures + response.failures
                return response
            except ProviderError as exc:
                failures.append(str(exc))
                logger.warning("provider_failed provider=%s code=%s", exc.provider, exc.code)
        raise ProviderError(self.name, "; ".join(failures))

    def close(self) -> None:
        for provider in self.providers:
            provider.close()


def build_provider(settings: Settings) -> FallbackProvider:
    providers: list[LLMProvider] = []
    classes: dict[str, type[HTTPProvider]] = {
        "openrouter": OpenRouterProvider,
        "gemini": GeminiProvider,
        "openai": OpenAIProvider,
        "ollama": OllamaProvider,
    }
    for name in settings.provider_order:
        if name == "extractive":
            providers.append(ExtractiveProvider())
            continue
        model = (
            settings.llm_model
            if name == settings.llm_provider and settings.llm_model
            else getattr(settings, f"{name}_model")
        )
        secret = getattr(settings, f"{name}_api_key", None)
        provider = classes[name](
            name=name,
            model=model,
            base_url=getattr(settings, f"{name}_base_url"),
            api_key=secret.get_secret_value() if secret else "",
            timeout=settings.llm_timeout,
            max_tokens=settings.llm_max_output_tokens,
        )
        if isinstance(provider, OpenRouterProvider):
            provider.free_only = settings.openrouter_free_only
        elif isinstance(provider, OpenAIProvider):
            provider.api_mode = settings.openai_api_mode
        providers.append(provider)
    return FallbackProvider(providers)
