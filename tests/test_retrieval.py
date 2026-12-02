import json

from soc_copilot.ingest.pipeline import ingest_file
from soc_copilot.models import Chunk
from soc_copilot.retrieval.bm25 import bm25, tokenize
from soc_copilot.retrieval.hybrid import EventFilter, HybridRetriever
from soc_copilot.retrieval.store import ChromaStore


def test_bm25_identifiers_and_accents():
    assert tokenize("autenticação 192.0.2.1 LAB-SSH-001") == [
        "autenticacao",
        "192.0.2.1",
        "lab-ssh-001",
    ]
    scores = bm25("192.0.2.1 SSH", ["SSH 192.0.2.1", "SQL 192.0.2.2"])
    assert scores[0] > scores[1] == 0


def test_hybrid_exact_keyword_filter_and_empty(settings, embedder):
    store = ChromaStore(settings, embedder.identity)
    retriever = HybridRetriever(store, embedder, settings)
    assert not retriever.search("SSH")
    path = settings.data_dir / "test.json"
    path.write_text(
        json.dumps(
            [
                {"id": "A", "message": "SSH failed 192.0.2.1", "src_ip": "192.0.2.1", "level": 5},
                {
                    "id": "B",
                    "message": "SQL injection 192.0.2.2",
                    "src_ip": "192.0.2.2",
                    "level": 10,
                },
            ]
        )
    )
    ingest_file(path, settings, embedder, store)
    assert retriever.search("SQL injection 192.0.2.2", 1)[0].chunk.event_id == "B"
    assert retriever.search("SSH", filters=EventFilter(src_ip="192.0.2.1"))[0].chunk.event_id == "A"
    assert not retriever.search("SQL", filters=EventFilter(min_level=15))


def test_fractional_timestamps_and_timezone_boundaries():
    chunk = Chunk(
        event_id="A",
        source="a.json",
        record=1,
        timestamp="2026-11-01T00:00:00.500000Z",
        kind="wazuh",
        text="test",
        chunk_id="x",
        chunk_index=0,
    )
    assert EventFilter(start="2026-10-31T21:00:00-03:00").matches(chunk)
    assert not EventFilter(end="2026-11-01T00:00:00Z").matches(chunk)
