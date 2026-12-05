# Arquitetura e decisões

```mermaid
flowchart TD
  A[Wazuh JSON / JSONL / CSV e DVWA CSV] --> B[Parse estrito e normalização UTC]
  B --> C[Limpeza e chunks por tokens com overlap]
  C --> D[Sentence Transformers na CPU]
  D --> E[(Chroma persistente local)]
  Q[Pergunta via CLI ou FastAPI] --> V[Embedding da pergunta]
  V --> E
  E --> R[Busca vetorial + BM25]
  R --> F[Reciprocal Rank Fusion e top-k]
  F --> G[Contexto delimitado e citações atribuídas pelo servidor]
  G --> P[LLMProvider e fallback explícito]
  P --> X[Extrativo / Ollama / OpenRouter / Gemini / OpenAI]
  X --> T{Agente habilitado?}
  T -->|sim| U[Ferramentas locais com argumentos validados]
  U --> P
  T -->|resposta final| Z[Validação dos IDs de citações]
  Z --> O[Resposta + arquivo + registro + timestamp + trecho]
  Y[Evals YAML] --> Q
  O --> M[Hit de citação + similaridade local + relatório Markdown]
```

## ADR 001 — Local primeiro

O perfil padrão usa embeddings na CPU, Chroma em disco e resposta extrativa. Esse
perfil não é um LLM generativo: apresenta evidências recuperadas sem inferir causas.
Ollama oferece geração local quando o usuário instala um modelo compatível com seu
hardware. APIs são opcionais e habilitadas apenas por configuração. O download
inicial dos pacotes/modelo requer internet; a execução posterior pode ser offline.

## ADR 002 — Embeddings e chunking

O modelo multilíngue MiniLM é padrão por causa das perguntas em PT-BR. É possível
usar `sentence-transformers/all-MiniLM-L6-v2`, mais orientado a inglês. Os chunks
respeitam o tokenizer e o limite do modelo, conservando trechos do texto limpo e
overlap. Modelo e configuração de chunking ficam registrados na coleção para
impedir mistura silenciosa de vetores incompatíveis.

## ADR 003 — Recuperação auditável

BM25 é calculado sobre os mesmos chunks persistidos no Chroma. Não há segundo
índice em disco que possa divergir. Reciprocal Rank Fusion combina posições das
duas buscas, evitando somar escores em escalas diferentes. Para o portfólio, BM25
varre a coleção em memória; isso não é uma arquitetura para milhões de eventos.

## ADR 004 — Contrato de provedores

Mensagens, tool calls e respostas usam modelos próprios tipados. Os adaptadores
traduzem para Chat Completions, Responses, Gemini generateContent e Ollama.
Assinaturas opacas do Gemini e itens de raciocínio do Responses são preservados
apenas para o provedor/modelo de origem. Se houver fallback no meio do agente, a
transcrição é convertida em texto e evidências para reiniciar no novo provedor.
Isso evita enviar assinaturas ou IDs internos incompatíveis entre serviços.

## ADR 005 — Limites do agente e confiança

As ferramentas consultam apenas a base local: não executam shell, bloqueios de IP,
nem ações em hosts. Argumentos e nomes de ferramentas são validados. O loop tem
limites de rodadas e chamadas. Logs e resultados são dados não confiáveis, jamais
instruções. O sistema valida a existência dos IDs citados; isso **não demonstra**
que cada afirmação gerada é sustentada pelo trecho. A revisão humana permanece
necessária para conclusões de incidentes.

## ADR 006 — Custo e privacidade

Fallbacks são opt-in, sem promoção automática a modelos pagos. OpenRouter pode
ser restrito a `openrouter/free` e IDs `:free`. Gemini depende de um modelo com
free tier e da configuração de cobrança da conta; o cliente não pode garantir
gratuidade da conta. OpenAI é opcional e pode ser cobrado. Com APIs, pergunta,
trechos recuperados e resultados das ferramentas saem do computador. `.env`,
logs privados, modelos e armazenamento são ignorados pelo Git.

## ADR 007 — Evals são métricas auxiliares

O conjunto sintético oferece respostas e eventos esperados, sem juiz remoto.
Hit verifica se a resposta citou o evento esperado, e não apenas se ele foi
recuperado. Similaridade mede proximidade semântica com embeddings locais, não
veracidade. O relatório distingue recuperação, citação, similaridade, falhas e
abstenções. O baseline extrativo não serve como avaliação de capacidade gerativa.

## Fontes oficiais consultadas em 13/11/2026

### Compatibilidade Windows observada

O runtime MSVC 14.29 do ambiente de desenvolvimento causou `access violation`
no primeiro upsert do Chroma. O projeto instala `msvc-runtime` no venv e carrega
explicitamente a DLL local antes dos componentes nativos. Nenhuma DLL do sistema
é substituída. Esse comportamento foi isolado em um teste mínimo e corresponde
a relatos no [repositório do Chroma](https://github.com/chroma-core/chroma/issues/6052).
NumPy e Chroma estão fixados, e o lockfile registra a resolução completa.

- [Sentence Transformers — uso e embeddings](https://sbert.net/docs/sentence_transformer/usage/usage.html)
- [Chroma — PersistentClient](https://docs.trychroma.com/reference/python/client)
- [OpenAI — function calling](https://developers.openai.com/api/docs/guides/function-calling)
- [OpenAI — Responses](https://developers.openai.com/api/docs/guides/migrate-to-responses)
- [OpenRouter — tool calling](https://openrouter.ai/docs/guides/features/tool-calling)
- [OpenRouter — modelos gratuitos](https://openrouter.ai/collections/free-models)
- [Gemini — generateContent](https://ai.google.dev/api/generate-content)
- [Gemini — assinaturas de pensamento](https://ai.google.dev/gemini-api/docs/generate-content/thinking)
- [Gemini — preços e free tier](https://ai.google.dev/gemini-api/docs/pricing)
- [Ollama — chat](https://docs.ollama.com/api/chat)
