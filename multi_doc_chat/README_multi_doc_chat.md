# Multi-Document RAG Application (`multi_doc_chat`)

## 1. Overview

`multi_doc_chat` is the application package responsible for the core multi-document Retrieval-Augmented Generation (RAG) workflow.

It prepares uploaded documents for search, retrieves relevant passages for a user's question, and generates an answer using a configured chat model. Runtime Guardrails validate the question, inspect retrieved documents and context, and check the generated answer before it is returned.

At a high level:

1. Documents are loaded and split into smaller chunks.
2. An embedding model converts each chunk into a vector.
3. FAISS indexes the vectors for retrieval.
4. A user submits a question.
5. Input Guardrails validate the question.
6. The question is rewritten when conversation history is needed.
7. FAISS retrieves candidate chunks and a CrossEncoder reranks them.
8. Intermediate Guardrails inspect the documents and context.
9. Approved context is added to a prompt.
10. The configured LLM generates an answer.
11. Output Guardrails check and sanitize the answer.

**Main responsibility:** connect configuration, models, prompts, document processing, retrieval, answer generation, logging, exception handling, and Guardrails into one application package.

---

## 2. Package structure

The following tree shows the logical structure and the main modules discussed and integrated in this package.

```text
multi_doc_chat/
│
├── config/
│   └── config.yaml
│
├── exception/
│   └── custom_exception.py
│
├── guardrails/
│   ├── input/
│   │   ├── input_safety.py
│   │   ├── prompt_injection.py
│   │   └── toxicity.py
│   │
│   ├── intermediate/
│   │   ├── context_validation.py
│   │   ├── document_safety.py
│   │   ├── pii_filtering.py
│   │   └── scope_validation.py
│   │
│   ├── output/
│   │   ├── hallucination_check.py
│   │   ├── output_safety.py
│   │   ├── output_toxicity.py
│   │   └── pii_detection.py
│   │
│   └── guardrails_manager.py
│
├── logger/
│   ├── __init__.py
│   └── [logger implementation module]
│
├── model/
│   ├── __init__.py
│   └── models.py
│
├── prompts/
│   └── prompt_library.py
│
├── src/
│   ├── data_ingestion.py
│   └── document_chat/
│       ├── rag_pipeline.py
│       ├── step_01_query_rewriter.py
│       ├── step_02_document_retriever.py
│       ├── step_03_document_reranker.py
│       ├── step_04_context_builder.py
│       └── step_05_prompt_builder.py
│
└── utils/
    ├── config_loader.py
    └── model_loader.py
```

> This is a documentation view of the core files discussed in this project. Keep it synchronized with your local checkout if additional helper files or different filenames exist. The logger implementation filename is left as a placeholder because its exact filename is not established in the available source material.

---

## 3. Folder responsibilities

| Folder | Responsibility | Why it is needed |
|---|---|---|
| `config/` | Stores application and model configuration | Keeps settings outside Python code |
| `exception/` | Defines application-specific exceptions | Provides consistent error reporting |
| `guardrails/` | Validates input, documents, context, and output | Adds safety and reliability checks |
| `logger/` | Configures structured application logging | Helps trace execution and debug failures |
| `model/` | Defines request, response, and application data models | Validates data passed between components |
| `prompts/` | Stores reusable LLM prompt templates | Separates prompt instructions from pipeline logic |
| `src/` | Contains document ingestion and RAG application logic | Holds the main application workflow |
| `utils/` | Provides shared configuration and model-loading utilities | Avoids duplicating common initialization logic |

---

## 4. Configuration: `config/`

### `config/config.yaml`

Stores settings used by the application, including configured embedding and chat-model providers, model names, model parameters, and retriever settings where configured.

Supported integrations in `ModelLoader`:

| Component | Supported providers |
|---|---|
| Embeddings | Hugging Face, Google |
| Chat LLM | Groq, Google Gemini |

Provider selection can be controlled with `EMBEDDING_PROVIDER` and `LLM_PROVIDER`. If these variables are not set, provider defaults are resolved from the configuration.

**Why it matters:** changing a supported model or provider should generally require a configuration change rather than edits across the RAG code.

---

## 5. Shared utilities: `utils/`

### `utils/config_loader.py`

**Purpose:** loads the YAML configuration used by the application.

It provides a central configuration-loading function so other modules do not need to implement their own YAML-reading logic. The loader supports an explicit path, the `CONFIG_PATH` environment variable, and the package's default configuration path.

**Used by:** `ModelLoader` and other components that need application settings.

### `utils/model_loader.py`

**Purpose:** centralizes API-key management and initialization of embedding and chat models.

It contains two main classes:

- `ApiKeyManager`: obtains supported API keys from direct environment variables or the `apikeyliveclass` JSON secret. Direct environment variables take precedence.
- `ModelLoader`: reads configuration, resolves providers, and loads the selected embedding and chat models.

Main methods:

| Method | Responsibility |
|---|---|
| `ModelLoader()` | Loads environment/configuration and resolves providers |
| `load_embeddings()` | Loads the configured Hugging Face or Google embedding model |
| `load_llm()` | Loads the configured Groq or Google Gemini chat model |
| `ApiKeyManager.get(key)` | Returns the requested API key |

**Where it is used:**

- Document ingestion uses embeddings to convert document chunks into vectors.
- The RAG pipeline uses the chat LLM for query rewriting and answer generation.
- Guardrails reuse supplied model instances where required.

The loader caches model instances within a `ModelLoader` instance. Components should pass and reuse already-loaded instances where possible instead of creating unnecessary model objects.

---

## 6. Document ingestion: `src/data_ingestion.py`

**Purpose:** prepares uploaded documents for retrieval.

The ingestion stage turns source documents into searchable chunks and stores their vector representations in a FAISS index.

Conceptual workflow:

1. Receive uploaded documents or document paths.
2. Load documents and extract their text.
3. Split long text into smaller chunks.
4. Preserve useful metadata such as source and page information.
5. Load the configured embedding model through `ModelLoader`.
6. Convert each chunk into an embedding vector.
7. Build and persist the FAISS index and its associated document data.

**Why chunking is used:** an entire document may be too large or broad to retrieve as one unit. Smaller chunks help retrieval return passages more closely related to a question.

**Output:** a persisted FAISS index that the document retriever can load later.

A typical index directory in this project contains:

```text
faiss_index/
└── session_<session-id>/
    ├── index.faiss
    ├── index.pkl
    └── ingested_meta.json
```

- `index.faiss` contains the searchable vector index.
- `index.pkl` contains the associated document-store and index-mapping data used by the LangChain FAISS integration.
- `ingested_meta.json` stores ingestion metadata produced by the application.

The exact metadata fields depend on the ingestion implementation.

---

## 7. Conversational RAG: `src/document_chat/`

This folder contains the query-time RAG workflow. Each step has a separate module so that the pipeline is easier to understand, test, and maintain.

### `rag_pipeline.py`

**Purpose:** main orchestrator for the conversational RAG application.

It contains the `ConversationalRAG` class, which coordinates LLM initialization, prompt loading, Guardrails initialization, FAISS retriever loading, query rewriting, retrieval, reranking, context validation and preparation, prompt construction, answer generation, and output validation.

Important operations:

- `load_retriever_from_faiss(...)`: loads a saved FAISS index and prepares the retriever.
- `invoke(...)`: runs the query through the RAG pipeline and returns the validated answer.

The pipeline delegates individual responsibilities to the step modules below instead of implementing every operation in one large function.

### `step_01_query_rewriter.py`

**Purpose:** converts a follow-up question into a standalone question using conversation history.

Example:

```text
Previous conversation:
User: What is a Transformer?
Assistant: A Transformer is a neural network architecture...

Follow-up:
User: How does its attention work?

Rewritten question:
How does attention work in the Transformer architecture?
```

**Why it is used:** follow-up questions may contain references such as "it", "they", or "that method". Rewriting makes the question clearer for retrieval.

Main function: `rewrite_question(...)`, which uses the configured LLM and contextualization prompt.

### `step_02_document_retriever.py`

**Purpose:** loads a saved FAISS index and creates a document retriever.

Main function: `load_faiss_retriever(...)`, which loads configured embeddings, opens the FAISS index, and returns a retriever together with the embedding instance.

The implementation supports similarity search and MMR (Maximal Marginal Relevance).

**Why it is used:** it finds candidate document chunks whose vector representations are relevant to the user's question.

In the tested pipeline configuration, retrieval produced 20 candidates for the reranker even though the final requested result count was 5. This provides a larger candidate pool for reranking.

### `step_03_document_reranker.py`

**Purpose:** reorders retrieved documents using a CrossEncoder model.

The current implementation uses `BAAI/bge-reranker-base`. It evaluates query-document pairs, assigns relevance scores, and returns the highest-ranked documents.

**Why it is used:** vector retrieval efficiently finds candidates, while a CrossEncoder performs a more detailed query-document relevance comparison.

Tested behavior:

```text
FAISS candidates:       20
Reranked documents:      5
```

The model runs locally on CPU in the tested setup.

### `step_04_context_builder.py`

**Purpose:** converts approved document chunks into context for the LLM prompt.

Main functions:

- `format_documents(documents)`: combines document content into a readable context string.
- `build_safe_context(documents, scope_instruction="")`: prepares context with instructions that identify retrieved document content as untrusted data.

**Why it is used:** the LLM needs relevant evidence in a clear format. The safe-context step also helps prevent instructions embedded in retrieved documents from being treated as system instructions.

This module formats context. The actual safety checks are performed by Guardrails.

### `step_05_prompt_builder.py`

**Purpose:** builds the final question-answering prompt.

Main function: `build_qa_prompt(...)`, which combines the QA prompt template, approved context, user question, conversation history, and scope instruction.

**Why it is used:** it keeps prompt construction separate from retrieval and answer generation. The resulting prompt is passed to the configured chat LLM by `rag_pipeline.py`.

---

## 8. Prompt templates: `prompts/`

### `prompts/prompt_library.py`

**Purpose:** defines reusable prompt templates and exposes them through `PROMPT_REGISTRY`.

The RAG pipeline uses prompt types such as:

- `CONTEXTUALIZE_QUESTION`: rewrites follow-up questions into standalone questions.
- `CONTEXT_QA`: guides the LLM to answer using the supplied document context.

The registry is accessed using values defined in `PromptType`.

**Why it is used:** prompts can be updated and reviewed without mixing prompt text into retrieval, Guardrails, or pipeline orchestration code.

---

## 9. Guardrails: `guardrails/`

Guardrails are runtime checks applied at three points:

1. Before retrieval: validate user input.
2. After retrieval: inspect retrieved documents and context.
3. After generation: check and sanitize the answer.

The modules combine rule/pattern checks, local ML models, embeddings, and the configured LLM. Not every module uses every technique.

### 9.1 Input Guardrails: `guardrails/input/`

These checks run before document retrieval.

| File | Responsibility |
|---|---|
| `input_safety.py` | Validates input type, empty input, input length, and delegates prompt-injection checks |
| `prompt_injection.py` | Detects configured prompt-injection and jailbreak patterns; optionally uses a Hugging Face classifier and the supplied LLM |
| `toxicity.py` | Detects configured abusive or threatening language and abusive-content generation requests |

The prompt-injection ML classifier uses `protectai/deberta-v3-base-prompt-injection-v2`. It runs locally when enabled. LLM-based checks reuse the LLM supplied by the RAG pipeline.

### 9.2 Intermediate Guardrails: `guardrails/intermediate/`

These checks run after retrieval and before context reaches the answer-generation prompt.

| File | Responsibility |
|---|---|
| `document_safety.py` | Inspects retrieved document content for prompt injection and unsafe instructions using configured rule, ML, and LLM checks |
| `scope_validation.py` | Classifies a query as `IN_SCOPE`, `OUT_OF_SCOPE`, or `MIXED_SCOPE` and provides the corresponding response instruction |
| `context_validation.py` | Checks basic context validity, semantic relevance using embeddings, and context relevance/sufficiency using the supplied LLM |
| `pii_filtering.py` | Detects and redacts configured PII in retrieved documents before context construction; supports optional spaCy NER |

**Important distinction:** context validation evaluates whether retrieved context is useful for the question. Scope validation evaluates whether the question belongs to the subject of the uploaded documents. They solve different problems.

### 9.3 Output Guardrails: `guardrails/output/`

These checks run after the LLM generates an answer.

| File | Responsibility |
|---|---|
| `hallucination_check.py` | Compares answer claims with retrieved context using the supplied LLM and returns a structured support status |
| `output_toxicity.py` | Detects configured abusive or threatening language in the generated answer |
| `output_safety.py` | Blocks configured sensitive-data extraction requests and applies common PII redaction to answers |
| `pii_detection.py` | Detects configured email, phone, Aadhaar, PAN, identity-number, and labelled-address patterns |

The hallucination check can return statuses such as `SUPPORTED`, `UNSUPPORTED`, `PARTIALLY_SUPPORTED`, and `EVALUATION_ERROR`. This is an LLM-based evidence assessment, not a guarantee that an answer contains no hallucinations.

### 9.4 `guardrails_manager.py`

**Purpose:** provides one central interface for the Guardrails modules.

| Method | When it runs | Responsibility |
|---|---|---|
| `check_input(user_input)` | Before retrieval | Validates input safety, prompt security, and configured toxicity checks |
| `check_retrieved_context(user_query, documents)` | After retrieval | Checks document safety, scope, context quality, and filters document PII |
| `check_output(user_input, answer, retrieved_context)` | After generation | Checks hallucination support, output toxicity, and output safety/PII |

The manager coordinates individual modules. It should receive already-loaded LLM and embedding instances rather than creating duplicate model instances.

### Guardrails decision flow

```text
User Query
    |
    v
Input Guardrails
    |
    +---- Failed ----> Reject query
    |
    v
Document Retrieval
    |
    v
Document Safety
    |
    +---- Failed ----> Block unsafe documents
    |
    v
Scope Validation
    |
    +---- OUT_OF_SCOPE ----> Return scope response
    |
    v
Context Quality Check
    |
    +---- Failed ----> Stop or return configured failure
    |
    v
PII Filtering
    |
    v
Approved Context
    |
    v
LLM Answer Generation
    |
    v
Output Guardrails
    |
    +---- Failed ----> Block answer
    |
    v
Sanitized Final Answer
```

---

## 10. Logging: `logger/`

The logger package exposes a shared logger through:

```python
from multi_doc_chat.logger import GLOBAL_LOGGER as log
```

The logging implementation provides structured application logs and is used by shared utilities, ingestion, Guardrails, and the RAG pipeline.

Typical events include model/provider selection, model initialization, FAISS loading, retrieval and reranking completion, Guardrails decisions, prompt preparation, pipeline completion, and errors.

**Security note:** API keys, secrets, and unnecessary sensitive document content must not be written to logs.

---

## 11. Application models: `model/`

### `model/models.py`

Defines Pydantic models and enums used to validate application data.

| Model / Enum | Purpose |
|---|---|
| `ChatAnswer` | Validates final answer content and configured length constraints |
| `PromptType` | Defines prompt identifiers used by the prompt registry |
| `UploadResponse` | Structures document-upload responses |
| `ChatRequest` | Structures incoming chat requests |
| `ChatResponse` | Structures outgoing chat responses |

**Why it is used:** structured models make inputs and outputs more predictable and help catch invalid data at application boundaries.

---

## 12. Exception handling: `exception/`

### `exception/custom_exception.py`

Defines `DocumentPortalException`, the application's custom exception type. It adds traceback context, such as the source filename and line number, to help diagnose failures.

It is used by modules such as model loading and RAG orchestration to report application-level errors consistently.

---

## 13. How the folders are connected

```text
                         multi_doc_chat
                               |
          +--------------------+--------------------+
          |                    |                    |
          v                    v                    v
       config/              utils/              logger/
          |                    |                    |
          |              config_loader             |
          |              model_loader               |
          |                    |                    |
          +--------------------+--------------------+
                               |
              +----------------+----------------+
              |                |                |
              v                v                v
         src/ ingestion    prompts/          model/
              |                |                |
              v                |                |
        Embeddings + FAISS     |                |
              |                |                |
              +----------------+----------------+
                               |
                               v
                      document_chat/
                       rag_pipeline.py
                               |
             +-----------------+-----------------+
             |                 |                 |
             v                 v                 v
       Query Rewriter      Retriever          Guardrails
                               |                 |
                               v                 |
                           Reranker              |
                               |                 |
                               v                 |
                         Context Builder <-------+
                               |
                               v
                          Prompt Builder
                               |
                               v
                         Configured LLM
                               |
                               v
                        Output Guardrails
                               |
                               v
                         Final Response
```

### Main dependency relationships

- `config_loader.py` reads `config.yaml`.
- `model_loader.py` uses configuration and credentials to load embeddings and the chat LLM.
- `data_ingestion.py` uses embeddings to create a FAISS index from document chunks.
- `step_02_document_retriever.py` loads the FAISS index using configured embeddings.
- `rag_pipeline.py` coordinates the query-time workflow.
- The query rewriter and prompt builder use templates from `prompt_library.py`.
- `rag_pipeline.py` calls `GuardrailsManager` before retrieval, after retrieval, and after generation.
- `GuardrailsManager` delegates checks to input, intermediate, and output modules.
- Shared logging and exception handling are used across the package.
- Pydantic models validate application request/response data and final answers.

---

## 14. Complete end-to-end workflow

### A. Document ingestion (upload-time stage)

1. A document is provided to the ingestion component.
2. The document loader extracts text and metadata.
3. The text splitter divides content into chunks.
4. `ModelLoader.load_embeddings()` provides the configured embedding model.
5. The embedding model converts chunks into vectors.
6. FAISS builds an index from the vectors and associates them with document data.
7. The index and ingestion metadata are persisted.

**Output:** a saved FAISS index directory.

### B. User question and answer generation (query-time stage)

1. `ConversationalRAG` receives a user query and conversation history.
2. Input Guardrails validate the query.
3. The query rewriter creates a standalone question when needed.
4. FAISS retrieves candidate document chunks.
5. The CrossEncoder reranker sorts candidates by relevance and selects the best chunks.
6. Intermediate Guardrails inspect document safety, query scope, and context quality.
7. PII filtering redacts configured sensitive values from approved document content.
8. The context builder prepares safe context.
9. The prompt builder combines context, question, chat history, and scope instructions.
10. The configured LLM generates an answer.
11. Output Guardrails assess answer support, toxicity, and sensitive-data exposure.
12. The validated/sanitized answer is returned to the caller.

### C. Expected output

When checks pass, the application returns a text answer grounded in approved retrieved context.

Depending on Guardrails results, the application may instead reject unsafe input, return an out-of-scope response, stop when document/context validation fails, block an unsupported answer, return a partially supported answer with a warning, or return a sanitized answer after PII redaction.

---

## 15. Configuration and environment variables

The exact required variables depend on the selected providers and deployment environment.

| Variable | Purpose |
|---|---|
| `APP_ENV` | Selects local/development or production behavior |
| `CONFIG_PATH` | Optional path to the YAML configuration |
| `EMBEDDING_PROVIDER` | Selects the embedding provider |
| `LLM_PROVIDER` | Selects the chat model provider |
| `GROQ_API_KEY` | Credential for Groq when Groq is selected |
| `GOOGLE_API_KEY` | Credential for Google services when selected |
| `apikeyliveclass` | Optional JSON secret source supported by `ApiKeyManager` |

Example local `.env` values:

```env
APP_ENV=development
EMBEDDING_PROVIDER=huggingface
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
```

Do not commit `.env` files, API keys, or production secrets to source control.

---

## 16. Running and testing the package

Run commands from the project root with the project's virtual environment activated.

### Compile the package

```cmd
python -m compileall multi_doc_chat
```

### Import the main RAG class

```cmd
python -c "from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG; print('RAG import successful')"
```

### Initialize the RAG pipeline

```cmd
python -c "from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG; rag=ConversationalRAG(session_id='readme-test'); print('LLM loaded:', rag.llm is not None); print('Guardrails initialized:', rag.guardrails is not None)"
```

### Load an existing FAISS index

Replace the example path with an index directory that exists in your project.

```cmd
python -c "from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG; rag=ConversationalRAG(session_id='readme-test'); retriever=rag.load_retriever_from_faiss(index_path=r'faiss_index\your_session_folder', k=5); print('Retriever loaded:', retriever is not None)"
```

### Ask a question

```cmd
python -c "from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG; rag=ConversationalRAG(session_id='readme-test'); rag.load_retriever_from_faiss(index_path=r'faiss_index\your_session_folder', k=5); print(rag.invoke('Ask a question about your uploaded document.'))"
```

These commands assume configured provider credentials, dependencies, and a valid FAISS index are available.

---

## 17. Models and compute considerations

The current tested setup uses:

| Component | Model / implementation | Execution |
|---|---|---|
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | Local CPU |
| Prompt-injection classifier | `protectai/deberta-v3-base-prompt-injection-v2` | Local CPU |
| Document reranker | `BAAI/bge-reranker-base` | Local CPU |
| Chat LLM | `openai/gpt-oss-20b` through Groq | Groq API |
| Optional PII NER | spaCy `en_core_web_sm` | Local CPU |

Provider and model choices can be changed through configuration and environment variables where supported.

**Resource note:** local embedding, classification, reranking, and NER models consume RAM and CPU. On a machine with limited memory, avoid loading duplicate model instances. Groq requests also depend on API rate limits and service availability.

**Optional NER note:** if spaCy or its language model is unavailable, the current PII filtering implementation can fall back to regex-based detection. In that case, named-entity detection is not active.

---

## 18. Important design decisions

1. **Separation of responsibilities:** ingestion, retrieval, reranking, prompt construction, and Guardrails are separate modules.
2. **Centralized model loading:** `ModelLoader` manages provider selection and model initialization.
3. **Reusable prompts:** prompt templates are stored in `prompt_library.py`.
4. **Retrieve then rerank:** FAISS finds candidates efficiently; the CrossEncoder refines their order.
5. **Untrusted retrieved content:** retrieved documents are checked and wrapped as untrusted context before answer generation.
6. **Guardrails at multiple stages:** input, retrieved context, and generated output are checked separately.
7. **Structured data:** Pydantic models validate important application objects.
8. **Traceable execution:** structured logs and custom exceptions help diagnose issues.
9. **Optional local checks:** ML classification and NER can be enabled or disabled through the relevant Guardrails configuration.

---

## 19. Limitations and interpretation

- Guardrails reduce risk; they do not guarantee that every unsafe input, PII value, or hallucination will be detected.
- Regex-based PII detection only recognizes configured patterns and formats.
- NER-based PII detection depends on spaCy and its model being installed and available.
- LLM-based scope, document-safety, context, and hallucination checks can make mistakes and are subject to API availability and rate limits.
- Retrieval quality depends on document extraction, chunking, embeddings, index quality, and the query.
- A successful end-to-end test proves that the tested path executed. It does not replace systematic evaluation across normal, adversarial, and edge-case datasets.

---

## 20. Quick glossary

| Term | Meaning |
|---|---|
| RAG | Retrieval-Augmented Generation: retrieve relevant information and provide it to an LLM before generating an answer |
| Chunk | A smaller piece of a document |
| Embedding | A numerical vector representation of text |
| FAISS | A library for efficient similarity search over vectors |
| Retriever | A component that finds relevant document chunks for a query |
| Reranker | A component that reorders retrieved chunks using a more detailed relevance score |
| CrossEncoder | A model that scores a query and document together |
| LLM | Large Language Model used to interpret prompts and generate responses |
| Prompt template | Reusable instructions and input structure sent to an LLM |
| Guardrails | Checks that validate or sanitize inputs, retrieved content, and generated outputs |
| PII | Personally Identifiable Information, such as email addresses or identity numbers |
| NER | Named Entity Recognition, a technique for identifying entities such as people and locations |
| MMR | Maximal Marginal Relevance, a retrieval strategy that balances relevance and diversity |

---

## 21. Summary

`multi_doc_chat` is the core application package that turns uploaded documents into a searchable knowledge source and answers user questions using a guarded RAG workflow.

- `config/` defines settings.
- `utils/` loads configuration and models.
- `src/` handles ingestion and RAG execution.
- `prompts/` provides reusable LLM prompts.
- `guardrails/` checks user input, retrieved content, and generated answers.
- `model/` defines structured application data.
- `logger/` records execution events.
- `exception/` provides consistent application error handling.

Together, these modules provide a modular, testable, and extensible foundation for a multi-document conversational RAG application.
