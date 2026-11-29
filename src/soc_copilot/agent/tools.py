from collections import Counter
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from soc_copilot.models import Chunk, Citation, ToolCall
from soc_copilot.providers.base import Tools
from soc_copilot.retrieval.hybrid import EventFilter
from soc_copilot.retrieval.store import ChromaStore


class StrictArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SearchArgs(StrictArgs):
    filtro: EventFilter = Field(default_factory=EventFilter)
    limit: int = Field(default=5, ge=1, le=10)


class StatsArgs(StrictArgs):
    periodo: EventFilter = Field(default_factory=EventFilter)


class RuleArgs(StrictArgs):
    id: str = Field(min_length=1, max_length=32)


class EvidenceRegistry:
    def __init__(self) -> None:
        self.items: dict[str, Citation] = {}
        self.by_chunk: dict[str, str] = {}

    def add(self, chunk: Chunk) -> Citation:
        if chunk.chunk_id in self.by_chunk:
            return self.items[self.by_chunk[chunk.chunk_id]]
        label = f"S{len(self.items) + 1}"
        citation = Citation(
            id=label,
            chunk_id=chunk.chunk_id,
            event_id=chunk.event_id,
            source=chunk.source,
            record=chunk.record,
            timestamp=chunk.timestamp,
            excerpt=chunk.text,
        )
        self.items[label] = citation
        self.by_chunk[chunk.chunk_id] = label
        return citation


class LocalTools:
    def __init__(self, store: ChromaStore, registry: EvidenceRegistry) -> None:
        self.store, self.registry = store, registry

    @staticmethod
    def schemas() -> Tools:
        definitions: list[tuple[str, str, type[BaseModel]]] = [
            (
                "buscar_alertas",
                "Consulta registros por campos exatos e intervalo UTC inclusivo.",
                SearchArgs,
            ),
            (
                "estatisticas",
                "Conta registros únicos, não chunks, no período UTC informado. Sem período: toda a base.",
                StatsArgs,
            ),
            (
                "explicar_regra_wazuh",
                "Mostra descrições e níveis observados nos logs para uma regra. Não consulta documentação oficial.",
                RuleArgs,
            ),
        ]
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": schema.model_json_schema(),
                },
            }
            for name, description, schema in definitions
        ]

    def events(self, filters: EventFilter) -> list[Chunk]:
        unique: dict[tuple[str, int], Chunk] = {}
        for chunk in sorted(
            self.store.all_chunks(), key=lambda c: (c.source, c.record, c.chunk_index)
        ):
            if filters.matches(chunk):
                unique.setdefault((chunk.source, chunk.record), chunk)
        return sorted(unique.values(), key=lambda c: (c.timestamp, c.source, c.record))

    def evidence(self, chunks: list[Chunk]) -> list[dict[str, Any]]:
        return [self.registry.add(chunk).model_dump() for chunk in chunks]

    def execute(self, call: ToolCall) -> dict[str, Any]:
        try:
            if call.name == "buscar_alertas":
                search = SearchArgs.model_validate(call.arguments)
                events = self.events(search.filtro)
                return {
                    "total": len(events),
                    "returned": min(len(events), search.limit),
                    "evidence": self.evidence(events[: search.limit]),
                }
            if call.name == "estatisticas":
                stats = StatsArgs.model_validate(call.arguments)
                events = self.events(stats.periodo)
                return {
                    "total": len(events),
                    "by_rule": dict(Counter(c.rule_id or "sem_regra" for c in events)),
                    "by_level": dict(Counter(str(c.level) for c in events)),
                    "by_source": dict(Counter(c.source for c in events)),
                    "unknown_timestamp": sum(c.timestamp == "unknown" for c in events),
                    "scope": "Todos os registros únicos que atendem ao filtro; evidências abaixo são amostra.",
                    "filters": stats.periodo.model_dump(exclude_none=True),
                    "sample_evidence": self.evidence(events[:5]),
                }
            if call.name == "explicar_regra_wazuh":
                rule = RuleArgs.model_validate(call.arguments)
                events = self.events(EventFilter(rule_id=rule.id))
                return {
                    "rule_id": rule.id,
                    "observed_events": len(events),
                    "levels": sorted({c.level for c in events}),
                    "notice": "Descrições observadas nos logs; não é a definição oficial da regra.",
                    "evidence": self.evidence(events[:5]),
                }
            return {"error": "unknown_tool"}
        except ValidationError:
            # Não retornar exception completa: pode refletir dados controlados pelo LLM.
            return {"error": "invalid_arguments", "hint": "Use somente campos e tipos do schema."}
