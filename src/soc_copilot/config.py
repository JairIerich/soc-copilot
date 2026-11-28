"""Configuração explícita; segredos nunca entram no repr ou nos logs."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ProviderName = Literal["extractive", "openrouter", "gemini", "openai", "ollama"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: ProviderName = "extractive"
    llm_model: str = ""
    llm_fallbacks: str = ""
    llm_timeout: float = Field(default=45, gt=0, le=300)
    llm_max_output_tokens: int = Field(default=2048, ge=128, le=32768)
    openrouter_api_key: SecretStr = SecretStr("")
    openrouter_model: str = "openrouter/free"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_free_only: bool = True
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_mode: Literal["chat_completions", "responses"] = "chat_completions"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = ""
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_device: str = "cpu"
    embedding_cache_dir: Path = Path("models")
    embedding_offline: bool = False
    chroma_dir: Path = Path("storage/chroma")
    chroma_collection: str = "soc_logs"
    data_dir: Path = Path("data")
    chunk_tokens: int = Field(default=96, ge=24, le=2048)
    chunk_overlap: int = Field(default=16, ge=0)
    top_k: int = Field(default=5, ge=1, le=20)
    vector_weight: float = Field(default=0.5, ge=0, le=1)
    agent_enabled: bool = False
    agent_max_rounds: int = Field(default=3, ge=1, le=8)
    log_level: str = "INFO"

    @model_validator(mode="after")
    def valid_options(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_tokens:
            raise ValueError("CHUNK_OVERLAP deve ser menor que CHUNK_TOKENS")
        allowed = {"extractive", "openrouter", "gemini", "openai", "ollama"}
        if any(name not in allowed for name in self.provider_order):
            raise ValueError("LLM_FALLBACKS contém provedor desconhecido")
        return self

    @property
    def provider_order(self) -> list[str]:
        names = [self.llm_provider, *self.llm_fallbacks.split(",")]
        return list(dict.fromkeys(name.strip() for name in names if name.strip()))
