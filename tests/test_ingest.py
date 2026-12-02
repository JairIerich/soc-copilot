import json

import pytest

from soc_copilot.ingest.parser import clean, parse_file
from soc_copilot.ingest.pipeline import ingest_file
from soc_copilot.retrieval.store import ChromaStore


def test_json_csv_jsonl_and_timestamp(settings):
    raw = {
        "timestamp": "2026-11-01T10:00:00-03:00",
        "rule": {"id": "5710", "level": 5, "description": "Falha SSH"},
        "agent": {"name": "linux"},
    }
    path = settings.data_dir / "wazuh.json"
    path.write_text(json.dumps({"hits": {"hits": [{"_source": raw}]}}))
    event = parse_file(path, settings.data_dir)[0]
    assert event.timestamp == "2026-11-01T13:00:00Z"
    assert event.rule_id == "5710" and event.source == "wazuh.json"
    path = settings.data_dir / "logs.jsonl"
    path.write_text(json.dumps(raw) + "\n" + json.dumps(raw))
    assert len(parse_file(path, settings.data_dir)) == 2
    path = settings.data_dir / "dvwa.csv"
    path.write_text(
        'timestamp;message;src_ip\n2026-11-01T10:00:00Z;"SQL injection; suspeita";192.0.2.1\n',
        encoding="utf-8-sig",
    )
    assert parse_file(path, settings.data_dir)[0].src_ip == "192.0.2.1"
    assert clean("a\x1b[31m  b\x00\n c") == "a b c"


def test_malformed_and_path_escape(settings):
    path = settings.data_dir / "bad.json"
    path.write_text('[{"message": "ok"}, {"message":"bad", "timestamp":"2026-01-01"}]')
    with pytest.raises(ValueError, match="registro 2"):
        parse_file(path, settings.data_dir)
    with pytest.raises(ValueError, match="fora"):
        parse_file(settings.data_dir.parent / "outside.json", settings.data_dir)


def test_persistence_idempotency_replacement_and_model_guard(settings, embedder):
    path = settings.data_dir / "alerts.json"
    path.write_text(
        json.dumps(
            [{"message": "ssh failed login", "id": "a"}, {"message": "sql injection", "id": "b"}]
        )
    )
    store = ChromaStore(settings, embedder.identity)
    ingest_file(path, settings, embedder, store)
    ingest_file(path, settings, embedder, store)
    reopened = ChromaStore(settings, embedder.identity)
    assert reopened.count() == 2
    path.write_text('[{"message": "updated ssh login", "id": "a"}]')
    ingest_file(path, settings, embedder, reopened)
    assert reopened.count() == 1
    assert "updated" in reopened.all_chunks()[0].text
    with pytest.raises(ValueError, match="outro modelo"):
        ChromaStore(settings, "different-model")


def test_invalid_reingestion_keeps_previous_source(settings, embedder):
    path = settings.data_dir / "a.json"
    path.write_text('[{"id":"A","message":"SSH failed"}]')
    store = ChromaStore(settings, embedder.identity)
    ingest_file(path, settings, embedder, store)
    path.write_text('[{"id":"A","message":"changed"}, {"invalid":true}]')
    with pytest.raises(ValueError):
        ingest_file(path, settings, embedder, store)
    assert store.count() == 1
    assert "SSH failed" in store.all_chunks()[0].text
