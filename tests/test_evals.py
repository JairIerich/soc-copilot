import json

import yaml

from soc_copilot.agent.service import Copilot
from soc_copilot.evals.runner import EvalCase, citation_hit, cosine, evaluate
from soc_copilot.models import Citation
from soc_copilot.providers.local import ExtractiveProvider


def test_citation_is_scored_on_event_and_file():
    case = EvalCase(
        id="q1",
        question="SSH?",
        expected_answer="Falha",
        expected_sources=["a.json"],
        expected_event_ids=["A"],
    )
    wrong = Citation(
        id="S1",
        chunk_id="1",
        event_id="B",
        source="a.json",
        record=1,
        timestamp="unknown",
        excerpt="SSH",
    )
    assert not citation_hit([wrong], case)
    assert cosine([1, 0], [0, 1]) == 0


def test_eval_generates_report_with_real_pipeline(settings, embedder, tmp_path):
    copilot = Copilot(settings, embedder, ExtractiveProvider())
    path = settings.data_dir / "a.json"
    path.write_text(json.dumps([{"id": "A", "message": "SSH authentication failed"}]))
    copilot.ingest(path)
    cases = tmp_path / "cases.yaml"
    cases.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "cases": [
                    {
                        "id": "q1",
                        "question": "SSH authentication",
                        "expected_answer": "SSH authentication failed",
                        "expected_sources": ["a.json"],
                        "expected_event_ids": ["A"],
                    }
                ],
            }
        )
    )
    report = tmp_path / "report.md"
    result = evaluate(copilot, cases, report)
    assert result["summary"]["citation_hit"] == 1
    assert result["summary"]["errors"] == 0
    assert "Dataset SHA-256" in report.read_text(encoding="utf-8")
