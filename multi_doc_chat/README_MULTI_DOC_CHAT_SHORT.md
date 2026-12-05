# Multi Document RAG Application (`multi_doc_chat`)

## 1. Overview

`multi_doc_chat` is the application package that runs the core multi document Retrieval Augmented Generation (RAG) workflow. It prepares uploaded documents for search, retrieves the passages that match a question, and generates an answer with a configured chat model. Runtime **Guardrails** check the question, the retrieved content and the final answer.

**Simple flow:**

```text
Documents → chunks → embeddings → FAISS index
Question → input check → rewrite → FAISS search → rerank → document and context checks → prompt → LLM → output check → answer
```

**Main job of the package:** connect configuration, models, prompts, ingestion, retrieval, answer generation, logging, error handling and Guardrails into one application.

## 2. Package Structure

```text
multi_doc_chat/
├── config/
│   └── config.yaml
├── exception/
│   └── custom_exception.py
├── guardrails/
│   ├── input/          input_safety.py, prompt_injection.py, toxicity.py
│   ├── intermediate/   context_validation.py, document_safety.py, pii_filtering.py, scope_validation.py
│   ├── output/         hallucination_check.py, output_safety.py, output_toxicity.py, pii_detection.py
│   └── guardrails_manager.py
├── logger/
├── model/
│   └── models.py
├── prompts/
│   └── prompt_library.py
├── src/
│   ├── data_ingestion.py
│   └── document_chat/
│       ├── rag_pipeline.py
│       ├── step_01_query_rewriter.py
│       ├── step_02_document_retriever.py
│       ├── step_03_document_reranker.py
│       ├── step_04_context_builder.py
│       └── step_05_prompt_builder.py
└── utils/
    ├── config_loader.py
    └── model_loader.py
```

This is a documentation view of the main files. Keep it in sync with your checkout.

| Folder | What it does | Why it is needed |
|---|---|---|
| `config/` | Application and model settings | Keeps settings out of the code |
| `exception/` | Custom exception type | Consistent error reporting |
| `guardrails/` | Checks for input, documents, context and output | Safety and reliability |
| `logger/` | Shared structured logging | Tracing and debugging |
| `model/` | Request, response and data models | Validates data between components |
| `prompts/` | Reusable LLM prompt templates | Keeps prompt text out of pipeline logic |
| `src/` | Ingestion and RAG logic | The main workflow |
| `utils/` | Config and model loading | Avoids repeated setup code |

## 3. Configuration and Utilities

**`config/config.yaml`** holds model providers, model names, parameters and retriever settings, so changing a model should only need a config change.

| Component | Supported providers |
|---|---|
| Embeddings | Hugging Face, Google |
| Chat LLM | Groq, Google Gemini |

Choose providers with `EMBEDDING_PROVIDER` and `LLM_PROVIDER`. If they are not set, defaults come from the config.

**`utils/config_loader.py`** loads the YAML file from an explicit path, the `CONFIG_PATH` environment variable, or the default path.

**`utils/model_loader.py`** centralizes API keys and model loading:

| Class or method | Job |
|---|---|
| `ApiKeyManager.get(key)` | Returns an API key from environment variables (first choice) or the `apikeyliveclass` JSON secret |
| `ModelLoader()` | Reads config and resolves providers |
| `load_embeddings()` | Loads the Hugging Face or Google embedding model |
| `load_llm()` | Loads the Groq or Google Gemini chat model |

Models are cached per `ModelLoader`. Pass already loaded instances around instead of creating new ones.

## 4. Document Ingestion (`src/data_ingestion.py`)

Turns uploaded documents into a searchable FAISS index:

1. Load the documents and extract text.
2. Split the text into chunks, keeping metadata such as source and page.
3. Convert each chunk into a vector with the embedding model.
4. Build and save the FAISS index.

**Why chunks:** a whole document is too broad to retrieve as one piece. Smaller chunks return passages closer to the question.

```text
faiss_index/
└── session_<session-id>/
    ├── index.faiss         the searchable vectors
    ├── index.pkl           the stored documents and index mapping
    └── ingested_meta.json  ingestion metadata
```

## 5. Conversational RAG (`src/document_chat/`)

`rag_pipeline.py` holds the `ConversationalRAG` class, which runs the whole query flow and calls the step modules below. Its main methods are `load_retriever_from_faiss(...)` to load a saved index and `invoke(...)` to answer a question.

| Step | File | Job |
|---|---|---|
| 1 | `step_01_query_rewriter.py` | Turns a follow up like "How does its attention work?" into a standalone question using chat history |
| 2 | `step_02_document_retriever.py` | Loads the FAISS index and returns a retriever (similarity or MMR search). In the tested setup it fetched 20 candidates |
| 3 | `step_03_document_reranker.py` | Re scores the candidates with a CrossEncoder (`BAAI/bge-reranker-base`) and keeps the best 5 |
| 4 | `step_04_context_builder.py` | Formats approved chunks into context and marks it as **untrusted data**. This only formats, and Guardrails do the checking |
| 5 | `step_05_prompt_builder.py` | Combines the QA template, context, question, history and scope instruction into the final prompt |

**Why retrieve then rerank:** FAISS finds candidates fast, and the CrossEncoder judges each question and passage pair more carefully.

**Prompts** live in `prompts/prompt_library.py` and are reached through `PROMPT_REGISTRY` using `PromptType`. The two main ones are `CONTEXTUALIZE_QUESTION` (rewrite follow ups) and `CONTEXT_QA` (answer from the supplied context).

## 6. Guardrails (`guardrails/`)

Checks run at three points. They mix pattern rules, local ML models, embeddings and the configured LLM, and not every module uses every method.

| Stage | Runs | Files and jobs |
|---|---|---|
| **Input** | Before retrieval | `input_safety.py` checks type, empty input and length. `prompt_injection.py` finds injection and jailbreak attempts (rules, optional `protectai/deberta-v3-base-prompt-injection-v2` classifier, optional LLM). `toxicity.py` finds abusive language and abusive content requests |
| **Intermediate** | After retrieval | `document_safety.py` checks documents for injected instructions. `scope_validation.py` classifies the question as `IN_SCOPE`, `OUT_OF_SCOPE` or `MIXED_SCOPE`. `context_validation.py` checks the context is valid, relevant and sufficient. `pii_filtering.py` redacts PII in documents (optional spaCy NER) |
| **Output** | After generation | `hallucination_check.py` compares the answer with the context (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `EVALUATION_ERROR`). `output_toxicity.py` checks the answer for abuse. `output_safety.py` blocks sensitive data extraction requests and redacts PII. `pii_detection.py` finds email, phone, Aadhaar, PAN, identity numbers and labelled addresses |

**Context versus scope:** context validation asks "is the retrieved text useful for this question?" Scope validation asks "does this question belong to the uploaded documents at all?"

**`guardrails_manager.py`** is the single entry point. It should receive already loaded LLM and embedding objects.

| Method | When | Job |
|---|---|---|
| `check_input(user_input)` | Before retrieval | Input safety, prompt security, toxicity |
| `check_retrieved_context(user_query, documents)` | After retrieval | Document safety, scope, context quality, PII filtering |
| `check_output(user_input, answer, retrieved_context)` | After generation | Hallucination support, output toxicity, output safety and PII |

```text
Query → Input checks (fail: reject)
      → Retrieval → Document safety (fail: block unsafe documents)
      → Scope (out of scope: scope response) → Context quality (fail: stop)
      → PII filtering → LLM answer → Output checks (fail: block) → Sanitized answer
```

## 7. Supporting Modules

1. **Logging (`logger/`):** Use `from multi_doc_chat.logger import GLOBAL_LOGGER as log`. It logs provider choices, model loading, retrieval, Guardrails decisions and errors. **Never log API keys, secrets or unnecessary sensitive document content.**
2. **Data models (`model/models.py`):** Pydantic models `ChatAnswer`, `PromptType`, `UploadResponse`, `ChatRequest` and `ChatResponse` keep data predictable at application boundaries.
3. **Errors (`exception/custom_exception.py`):** `DocumentPortalException` adds the source file name and line number to failures, so errors are easy to trace.

## 8. End to End Workflow

**Upload time (ingestion):**

1. Load the document and extract text and metadata.
2. Split it into chunks.
3. Embed the chunks with the model from `ModelLoader.load_embeddings()`.
4. Build the FAISS index and save it with its metadata.

**Question time:**

1. `ConversationalRAG` receives the question and chat history.
2. Input Guardrails validate the question.
3. The query rewriter makes it standalone if needed.
4. FAISS retrieves candidates, and the CrossEncoder keeps the best chunks.
5. Intermediate Guardrails check document safety, scope and context quality.
6. PII filtering redacts sensitive values.
7. The context and prompt builders prepare the prompt.
8. The configured LLM generates the answer.
9. Output Guardrails check support, toxicity and PII.
10. The sanitized answer is returned.

**Possible outcomes:** a grounded answer, a rejected unsafe input, an out of scope response, a stop on failed document or context checks, a blocked unsupported answer, a partially supported answer with a warning, or an answer with PII redacted.

## 9. Environment Variables

| Variable | Purpose |
|---|---|
| `APP_ENV` | Local or production behavior |
| `CONFIG_PATH` | Optional path to the YAML config |
| `EMBEDDING_PROVIDER` | Embedding provider |
| `LLM_PROVIDER` | Chat model provider |
| `GROQ_API_KEY` | Groq credential, when Groq is selected |
| `GOOGLE_API_KEY` | Google credential, when Google is selected |
| `apikeyliveclass` | Optional JSON secret source for `ApiKeyManager` |

```env
APP_ENV=development
EMBEDDING_PROVIDER=huggingface
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
```

Never commit `.env` files, API keys or production secrets.

## 10. Run and Test

Run from the project root with the virtual environment active. These need valid credentials, dependencies and a real FAISS index.

```cmd
python -m compileall multi_doc_chat
python -c "from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG; print('RAG import successful')"
python -c "from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG; rag=ConversationalRAG(session_id='readme-test'); rag.load_retriever_from_faiss(index_path=r'faiss_index\your_session_folder', k=5); print(rag.invoke('Ask a question about your uploaded document.'))"
```

Replace `your_session_folder` with an index folder that exists in your project.

## 11. Models and Resources

| Component | Model | Runs on |
|---|---|---|
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | Local CPU |
| Prompt injection classifier | `protectai/deberta-v3-base-prompt-injection-v2` | Local CPU |
| Reranker | `BAAI/bge-reranker-base` | Local CPU |
| Chat LLM | `openai/gpt-oss-20b` through Groq | Groq API |
| Optional PII NER | spaCy `en_core_web_sm` | Local CPU |

Local models use RAM and CPU, so avoid loading duplicates on a small machine. Groq calls depend on rate limits and availability. If spaCy or its model is missing, PII filtering falls back to regex only.

## 12. Design Decisions

1. Each stage (ingestion, retrieval, reranking, prompts, Guardrails) is its own module.
2. `ModelLoader` manages all provider and model setup in one place.
3. Prompts are stored apart from pipeline code.
4. Retrieve with FAISS, then rerank with a CrossEncoder.
5. Retrieved text is treated as untrusted and checked before it reaches the LLM.
6. Guardrails run at three stages, not only at the end.
7. Pydantic models, structured logs and custom exceptions keep the app predictable and traceable.

## 13. Limitations

1. Guardrails reduce risk but cannot catch every unsafe input, PII value or hallucination.
2. Regex PII detection only finds the configured patterns, and NER needs spaCy and its model installed.
3. LLM based checks (scope, document safety, context, hallucination) can make mistakes and depend on API limits.
4. Retrieval quality depends on text extraction, chunking, embeddings and the question.
5. One successful test run proves only that path. It does not replace systematic evaluation on normal, adversarial and edge case data.

## 14. Glossary

| Term | Meaning |
|---|---|
| RAG | Retrieval Augmented Generation: fetch relevant information, then let an LLM answer with it |
| Chunk | A smaller piece of a document |
| Embedding | A numeric vector that represents text |
| FAISS | A library for fast similarity search over vectors |
| Retriever | Finds relevant chunks for a question |
| Reranker and CrossEncoder | Re order chunks by scoring the question and chunk together |
| MMR | Maximal Marginal Relevance: balances relevance with variety |
| Guardrails | Checks that validate or clean input, retrieved content and output |
| PII | Personally identifiable information, such as email or ID numbers |
| NER | Named Entity Recognition: finds names and places in text |

## 15. Summary

`multi_doc_chat` turns uploaded documents into a searchable knowledge source and answers questions with a guarded RAG workflow. `config/` and `utils/` set up the models, `src/` runs ingestion and the RAG pipeline, `prompts/` supplies the LLM instructions, `guardrails/` checks every stage, and `model/`, `logger/` and `exception/` keep the data, logs and errors consistent.
