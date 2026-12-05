# Registro de validação

Validação executada em 13/11/2026, em Windows x64 com Python 3.12.16.
As fases foram implementadas e verificadas na ordem solicitada.

| Fase | Evidência de validação |
|---|---|
| Estrutura | Defaults locais, configuração inválida e ordem de fallback |
| Ingestão e embeddings | JSON, JSONL, CSV, `_source`, UTC, limpeza, rejeição de caminhos externos, reingestão idempotente, remoção de chunks obsoletos e persistência real |
| Recuperação | BM25 com IP/ID, fusão vetorial, filtros, base vazia e limite temporal com frações de segundo |
| Provedores | Contratos OpenAI Chat Completions/Responses, Gemini e Ollama; fallback OpenRouter; HTTP 401/429/500/503, timeout, chave ausente e JSON de tool call inválido |
| Agente | Validação estrita, ferramenta desconhecida, contagem por registro, período, loop completo, limite de rodadas e rejeição de citações inexistentes |
| Evals | Pontuação por arquivo + evento citado, similaridade local e geração de relatório Markdown |
| API e CLI | Ingestão, busca, chat, estatísticas e validação de requisições; CLI reabriu a base de outra execução e retornou o evento correto |

## Resultado consolidado

- **30 testes passaram**, incluindo o teste de integração com modelo real em cache.
- **Ruff:** todos os checks passaram.
- **Mypy strict:** sem erros nos **29 módulos** em `src/`.
- **Instalação limpa:** `uv sync --locked --python 3.12 --extra dev`, em outro venv,
  instalou 114 pacotes; `uv pip check` confirmou compatibilidade.
- **Execução real:** 120 eventos Wazuh + 80 DVWA; 444 chunks no Chroma persistente.
- **CLI:** processo novo abriu o banco e citou `LAB-SQLI-001` em `samples/dvwa_alerts.csv`.
- **FastAPI com modelo real:** `/health`, `/stats` e `/chat` validados; total de
  registros = 200, sem contar chunks como eventos.
- **HTTP em socket real:** Uvicorn iniciado em loopback; `GET /health` e
  `POST /chat` retornaram HTTP 200 e a citação esperada. O processo de teste foi encerrado.
- **Reprodução no venv limpo:** ingestão e as 20 evals repetidas com os mesmos
  444 chunks e métricas, usando o modelo em cache e o lock entregue.
- **Empacotamento:** wheel Python construída com sucesso; ZIP validado quanto à
  integridade. O ZIP não inclui `.env`, cache de modelos, banco, venv ou credenciais.

O [relatório de eval](relatorio-exemplo.md) contém as perguntas, respostas,
fontes, modelo, hash do dataset e resultados efetivamente medidos. O baseline
atingiu 100% de hit de recuperação, 95% de hit de citação e 0,761 de similaridade
média. O erro q04 foi preservado; não foi substituído por um resultado idealizado.

## Modelo e dependências

Embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, CPU,
384 dimensões. Os pesos foram baixados e a validação posterior usou
`local_files_only=True`. O teste verificou identidade de embeddings, normalização,
trechos extraídos do texto original e respeito ao limite de tokens.

Versões principais: Chroma 1.5.9, NumPy 2.2.6, Sentence Transformers 5.7.0,
FastAPI 0.162.6, runtime MSVC 14.51.36231. A lista completa está no `uv.lock`.

## Problemas encontrados e resolvidos

1. O Python 3.11 da Microsoft Store listado na máquina não pôde ser executado no
   ambiente. A validação usou Python 3.12 instalado separadamente no diretório de trabalho.
2. Caminhos longos no cache Hugging Face impediram copiar arquivos. Foi utilizado
   um caminho curto de cache; o README orienta extração em pasta curta.
3. O runtime C++ 14.29 carregado do Windows causou falha nativa no primeiro upsert
   do Chroma. Carregar explicitamente a DLL instalada no venv corrigiu o teste
   mínimo, os testes de persistência e a ingestão completa. O código não altera
   DLLs do Windows.

## Limites da evidência

- OpenRouter, Gemini, OpenAI e Ollama foram testados com transporte HTTP simulado.
  Nenhuma chave foi fornecida e nenhum serviço de LLM remoto foi cobrado ou chamado.
- O modo padrão é extrativo. O resultado das evals não mede qualidade de um LLM
  generativo ou capacidade de raciocínio sobre incidentes.
- Os dados são sintéticos, e as 20 perguntas usam identificadores e IPs explícitos.
  O conjunto não substitui testes com exportações reais do usuário ou uma avaliação
  independente de fidelidade, segurança e generalização.
- Python 3.11 e 3.13 têm dependências resolvidas no lock, mas a execução foi feita
  em 3.12. Windows ARM e Python 3.14 não foram validados.
- Chroma é usado em modo de desenvolvimento local e um único processo. Interrupções
  entre lotes podem exigir reingestão; não há transação por arquivo entre todos os lotes.
