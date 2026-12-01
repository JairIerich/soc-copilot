from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from soc_copilot.agent.service import Copilot
from soc_copilot.agent.tools import EvidenceRegistry, LocalTools
from soc_copilot.config import Settings
from soc_copilot.logging_config import configure_logging
from soc_copilot.models import Answer, SearchHit, ToolCall
from soc_copilot.providers.base import ProviderError
from soc_copilot.retrieval.hybrid import EventFilter


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=4000)
    top_k: int | None = Field(default=None, ge=1, le=20)
    filters: EventFilter | None = None
    agent: bool | None = None


class IngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=500)


def create_app(settings: Settings | None = None, copilot: Copilot | None = None) -> FastAPI:
    config = settings or Settings()
    service = copilot

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        nonlocal service
        configure_logging(config.log_level)
        service = service or Copilot(config)
        app.state.copilot = service
        try:
            yield
        finally:
            service.close()

    app = FastAPI(
        title="SOC Copilot",
        version="0.1.0",
        lifespan=lifespan,
        description="RAG local para triagem de logs sintéticos e exportados.",
    )

    def ready() -> Copilot:
        if service is None:
            raise HTTPException(503, "Serviço ainda não inicializado")
        return service

    @app.get("/health")
    def health() -> dict[str, Any]:
        client = ready()
        with client.lock:
            return {
                "status": "ok",
                "chunks": client.store.count(),
                "provider": config.llm_provider,
                "embedding_model": client.embedder.identity,
            }

    @app.post("/chat", response_model=Answer)
    def chat(query: Query) -> Answer:
        try:
            return ready().ask(query.question, query.top_k, query.filters, query.agent)
        except ProviderError as exc:
            raise HTTPException(503, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/search", response_model=list[SearchHit])
    def search(query: Query) -> list[SearchHit]:
        client = ready()
        with client.lock:
            return client.retriever.search(query.question, query.top_k, query.filters)

    @app.post("/ingest")
    def ingest(request: IngestRequest) -> dict[str, int | str]:
        try:
            return ready().ingest(config.data_dir / request.path)
        except (ValueError, OSError) as exc:
            raise HTTPException(400, "Arquivo inválido, ilegível ou fora de DATA_DIR") from exc

    @app.post("/stats")
    def stats(filters: EventFilter) -> dict[str, Any]:
        client = ready()
        with client.lock:
            return LocalTools(client.store, EvidenceRegistry()).execute(
                ToolCall(
                    id="api-stats", name="estatisticas", arguments={"periodo": filters.model_dump()}
                )
            )

    return app


app = create_app()
