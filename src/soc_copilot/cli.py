import argparse
import json
import sys
from importlib.metadata import version
from pathlib import Path

from soc_copilot.agent.service import Copilot
from soc_copilot.config import Settings
from soc_copilot.evals.runner import evaluate
from soc_copilot.logging_config import configure_logging
from soc_copilot.models import Answer
from soc_copilot.providers.base import ProviderError


def print_answer(answer: Answer, as_json: bool = False) -> None:
    if as_json:
        print(answer.model_dump_json(indent=2))
        return
    print(f"\n{answer.answer}\n")
    print(f"Provedor: {answer.provider} | Modelo: {answer.model}")
    for citation in answer.citations:
        print(
            f"[{citation.id}] {citation.source} | registro {citation.record} | {citation.timestamp}"
        )
        print(f"  {citation.excerpt}")
    if answer.warnings:
        print("Avisos: " + "; ".join(answer.warnings))
    if not answer.citations and answer.retrieved:
        print("Trechos recuperados para revisão:")
        for item in answer.retrieved:
            print(f"  [{item.id}] {item.source} | {item.timestamp} | {item.excerpt}")


def main() -> None:
    # UTF-8 evita erro ao imprimir PT-BR em consoles redirecionados do Windows.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        prog="soc-copilot", description="RAG local para logs de segurança"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("ingest", help="Indexa arquivos ou diretórios dentro de DATA_DIR")
    ingest.add_argument("paths", nargs="+", type=Path)
    ask = commands.add_parser("ask", help="Faz uma pergunta")
    ask.add_argument("question")
    ask.add_argument("--agent", action="store_true", default=None)
    ask.add_argument("--json", action="store_true")
    ask.add_argument("--top-k", type=int, default=None)
    chat = commands.add_parser("chat", help="Chat no terminal; cada pergunta é independente")
    chat.add_argument("--agent", action="store_true", default=None)
    evaluation = commands.add_parser("eval", help="Executa o YAML e exporta Markdown")
    evaluation.add_argument("--questions", type=Path, default=Path("evals/questions.yaml"))
    evaluation.add_argument("--report", type=Path, default=Path("reports/latest.md"))
    evaluation.add_argument("--agent", action="store_true")
    serve = commands.add_parser("serve", help="API em 127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    commands.add_parser("doctor", help="Mostra configuração e versões, sem segredos")
    args = parser.parse_args()
    try:
        settings = Settings()
        configure_logging(settings.log_level)
        if args.command == "doctor":
            print(
                json.dumps(
                    {
                        "python": sys.version.split()[0],
                        "versions": {
                            name: version(name)
                            for name in ("chromadb", "numpy", "sentence-transformers", "fastapi")
                        },
                        "providers": settings.provider_order,
                        "embedding": settings.embedding_model,
                        "cache": str(settings.embedding_cache_dir.resolve()),
                        "chroma": str(settings.chroma_dir.resolve()),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        if args.command == "serve":
            import uvicorn

            uvicorn.run("soc_copilot.api.app:app", host="127.0.0.1", port=args.port, workers=1)
            return
        copilot = Copilot(settings)
        try:
            if args.command == "ingest":
                files: list[Path] = []
                for path in args.paths:
                    if path.is_dir():
                        files.extend(
                            p
                            for p in sorted(path.rglob("*"))
                            if p.suffix.lower() in {".json", ".jsonl", ".ndjson", ".csv"}
                        )
                    else:
                        files.append(path)
                if not files:
                    raise ValueError("nenhum arquivo de log encontrado")
                for path in dict.fromkeys(files):
                    print(json.dumps(copilot.ingest(path), ensure_ascii=False))
            elif args.command == "ask":
                print_answer(
                    copilot.ask(args.question, top_k=args.top_k, agent=args.agent), args.json
                )
            elif args.command == "eval":
                result = evaluate(copilot, args.questions, args.report, args.agent)
                print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
                print(f"Relatório: {args.report.resolve()}")
                if result["summary"]["errors"]:
                    raise SystemExit(1)
            elif args.command == "chat":
                print("SOC Copilot — perguntas independentes. Digite /sair para encerrar.")
                while True:
                    question = input("\nVocê> ").strip()
                    if question.lower() in {"/sair", "exit", "quit"}:
                        break
                    if question:
                        try:
                            print_answer(copilot.ask(question, agent=args.agent))
                        except (ValueError, ProviderError) as exc:
                            print(f"Erro: {exc}")
        finally:
            copilot.close()
    except (ValueError, OSError, ProviderError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    except (KeyboardInterrupt, EOFError):
        print("\nEncerrado.")


if __name__ == "__main__":
    main()
