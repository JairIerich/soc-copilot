from collections import defaultdict
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from soc_copilot.config import Settings
from soc_copilot.embeddings.local import Embedder
from soc_copilot.ingest.parser import utc_timestamp
from soc_copilot.models import Chunk, SearchHit
from soc_copilot.retrieval.bm25 import bm25
from soc_copilot.retrieval.store import ChromaStore


class EventFilter(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    rule_id: str | None = None
    src_ip: str | None = None
    agent: str | None = None
    source: str | None = None
    event_id: str | None = None
    min_level: int = Field(default=0, ge=0, le=16)
    start: str | None = None
    end: str | None = None

    @model_validator(mode="after")
    def dates(self) -> "EventFilter":
        if self.start is not None:
            self.start = utc_timestamp(self.start)
            if self.start == "unknown":
                raise ValueError("start vazio")
        if self.end is not None:
            self.end = utc_timestamp(self.end)
            if self.end == "unknown":
                raise ValueError("end vazio")
        if (
            self.start
            and self.end
            and datetime.fromisoformat(self.start) > datetime.fromisoformat(self.end)
        ):
            raise ValueError("start deve anteceder end")
        return self

    def matches(self, chunk: Chunk) -> bool:
        for name in ("rule_id", "src_ip", "agent", "source", "event_id"):
            value = getattr(self, name)
            if value is not None and getattr(chunk, name) != value:
                return False
        if chunk.level < self.min_level:
            return False
        if (self.start or self.end) and chunk.timestamp == "unknown":
            return False
        if not self.start and not self.end:
            return True
        stamp = datetime.fromisoformat(chunk.timestamp)
        return not (
            (self.start and stamp < datetime.fromisoformat(self.start))
            or (self.end and stamp > datetime.fromisoformat(self.end))
        )


class HybridRetriever:
    def __init__(self, store: ChromaStore, embedder: Embedder, settings: Settings) -> None:
        self.store, self.embedder, self.settings = store, embedder, settings

    def search(
        self, query: str, top_k: int | None = None, filters: EventFilter | None = None
    ) -> list[SearchHit]:
        limit = self.settings.top_k if top_k is None else top_k
        if not 1 <= limit <= 20:
            raise ValueError("top_k deve estar entre 1 e 20")
        chunks = [
            chunk for chunk in self.store.all_chunks() if filters is None or filters.matches(chunk)
        ]
        if not chunks or not query.strip():
            return []
        lookup = {chunk.chunk_id: chunk for chunk in chunks}
        keyword = dict(zip(lookup, bm25(query, [c.text for c in chunks]), strict=True))
        keyword_rank = sorted(
            (cid for cid, score in keyword.items() if score > 0),
            key=lambda cid: (-keyword[cid], cid),
        )
        vector = dict(
            self.store.vector_search(self.embedder.encode([query])[0], self.store.count())
        )
        vector_rank = sorted(
            (cid for cid in lookup if vector.get(cid, -1) >= 0.35),
            key=lambda cid: (-vector[cid], cid),
        )
        scores: dict[str, float] = defaultdict(float)
        weight = self.settings.vector_weight
        for ranking, contribution in ((vector_rank, weight), (keyword_rank, 1 - weight)):
            if contribution:
                for rank, cid in enumerate(ranking, 1):
                    scores[cid] += contribution / (60 + rank)
        # Uma evidência por registro; chunks adicionais não ocupam todo o top-k.
        hits = []
        seen: set[tuple[str, int]] = set()
        for cid in sorted(scores, key=lambda key: (-scores[key], key)):
            chunk = lookup[cid]
            identity = (chunk.source, chunk.record)
            if identity in seen:
                continue
            seen.add(identity)
            hits.append(
                SearchHit(
                    chunk=chunk,
                    score=scores[cid],
                    vector_score=vector.get(cid, 0),
                    keyword_score=keyword[cid],
                )
            )
            if len(hits) == limit:
                break
        return hits
