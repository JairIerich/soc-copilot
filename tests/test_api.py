from fastapi.testclient import TestClient

from soc_copilot.agent.service import Copilot
from soc_copilot.api.app import create_app
from soc_copilot.providers.local import ExtractiveProvider


def test_api_ingest_search_chat_stats_and_validation(settings, embedder):
    copilot = Copilot(settings, embedder, ExtractiveProvider())
    (settings.data_dir / "a.json").write_text('[{"id":"A","message":"SSH authentication failed"}]')
    with TestClient(create_app(settings, copilot)) as client:
        assert client.get("/health").json()["chunks"] == 0
        assert client.post("/ingest", json={"path": "a.json"}).json()["events"] == 1
        assert (
            client.post("/search", json={"question": "SSH"}).json()[0]["chunk"]["event_id"] == "A"
        )
        answer = client.post("/chat", json={"question": "SSH"}).json()
        assert answer["citations"][0]["source"] == "a.json"
        assert client.post("/stats", json={}).json()["total"] == 1
        assert client.post("/ingest", json={"path": "../outside.json"}).status_code == 400
        assert client.post("/chat", json={"question": ""}).status_code == 422
        assert client.post("/chat", json={"question": "SSH", "top_k": 999}).status_code == 422
        assert client.post("/chat", json={"question": "   "}).status_code == 400
