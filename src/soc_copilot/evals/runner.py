import hashlib
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field

from soc_copilot.agent.service import Copilot
from soc_copilot.models import Answer, Citation


class EvalCase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    question: str = Field(min_length=1, max_length=4000)
    expected_answer: str = Field(min_length=1)
    expected_sources: list[str] = Field(min_length=1)
    expected_event_ids: list[str] = Field(min_length=1)


def cosine(left: list[float], right: list[float]) -> float:
    norm = math.sqrt(sum(x * x for x in left) * sum(y * y for y in right))
    if not norm:
        return 0.0
    return max(0.0, min(1.0, sum(x * y for x, y in zip(left, right, strict=True)) / norm))


def citation_hit(citations: list[Citation], case: EvalCase) -> bool:
    return any(
        c.source in case.expected_sources and c.event_id in case.expected_event_ids
        for c in citations
    )


def evaluate(
    copilot: Copilot, questions: Path, report: Path, agent: bool = False
) -> dict[str, Any]:
    raw_bytes = questions.read_bytes()
    payload = yaml.safe_load(raw_bytes)
    if not isinstance(payload, dict) or payload.get("version") != 1:
        raise ValueError("YAML deve ter version: 1 e cases")
    cases = [EvalCase.model_validate(case) for case in payload["cases"]]
    if not cases or len({case.id for case in cases}) != len(cases):
        raise ValueError("casos vazios ou IDs repetidos")
    results: list[dict[str, Any]] = []
    answers: list[Answer | None] = []
    for case in cases:
        try:
            answer = copilot.ask(case.question, agent=agent)
            vectors = copilot.embedder.encode([answer.answer, case.expected_answer])
            hit = citation_hit(answer.citations, case)
            similarity = cosine(*vectors)
            results.append(
                {
                    "id": case.id,
                    "citation_hit": int(hit),
                    "retrieval_hit": int(citation_hit(answer.retrieved, case)),
                    "similarity": similarity,
                    "score": 0.5 * int(hit) + 0.5 * similarity,
                    "provider": answer.provider,
                    "model": answer.model,
                    "error": "",
                }
            )
            answers.append(answer)
        except Exception as exc:
            results.append(
                {
                    "id": case.id,
                    "citation_hit": 0,
                    "retrieval_hit": 0,
                    "similarity": 0.0,
                    "score": 0.0,
                    "provider": "error",
                    "model": "",
                    "error": type(exc).__name__,
                }
            )
            answers.append(None)
    summary = {
        metric: sum(row[metric] for row in results) / len(results)
        for metric in ("citation_hit", "retrieval_hit", "similarity", "score")
    }
    summary["errors"] = sum(bool(row["error"]) for row in results)
    summary["cases"] = len(cases)
    lines = [
        "# SOC Copilot — relatório de avaliação",
        "",
        f"Execução UTC: {datetime.now(UTC).isoformat()}",
        f"Dataset SHA-256: `{hashlib.sha256(raw_bytes).hexdigest()}`",
        f"Embedding: `{copilot.embedder.identity}` · top-k: {copilot.settings.top_k} · agente: {agent}",
        f"Chunks indexados: {copilot.store.count()}",
        "",
        "> Relatório calculado por execução real. O modo extractive é um baseline de evidências, não um LLM generativo.",
        "> Similaridade não mede veracidade. Este conjunto sintético é um smoke test, não prova de prontidão para produção.",
        "",
        "| Métrica | Resultado |",
        "|---|---:|",
        f"| Hit de recuperação | {summary['retrieval_hit']:.1%} |",
        f"| Hit de citação na resposta | {summary['citation_hit']:.1%} |",
        f"| Similaridade média | {summary['similarity']:.3f} |",
        f"| Score médio (50% hit + 50% similaridade) | {summary['score']:.3f} |",
        f"| Erros / casos | {summary['errors']} / {len(cases)} |",
        "",
        "| Caso | Recuperação | Citação | Similaridade | Score | Provedor | Erro |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for row in results:
        lines.append(
            f"| {row['id']} | {row['retrieval_hit']} | {row['citation_hit']} | {row['similarity']:.3f} | {row['score']:.3f} | {row['provider']} | {row['error']} |"
        )
    for case, evaluated_answer in zip(cases, answers, strict=True):
        lines.extend(
            [
                "",
                f"## {case.id}",
                "",
                f"Pergunta: {case.question}",
                "",
                f"Esperado: {case.expected_answer}",
                "",
                f"Resposta: {evaluated_answer.answer if evaluated_answer else 'Falha registrada na tabela.'}",
            ]
        )
        if evaluated_answer:
            lines.extend(
                [
                    "",
                    f"Modelo: `{evaluated_answer.provider}/{evaluated_answer.model}`",
                    f"Avisos: {', '.join(evaluated_answer.warnings) or 'nenhum'}",
                ]
            )
            for citation in evaluated_answer.citations:
                lines.append(
                    f"- [{citation.id}] `{citation.source}` · registro {citation.record} · {citation.timestamp} · `{citation.event_id}`"
                )
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"summary": summary, "results": results, "report": str(report)}
