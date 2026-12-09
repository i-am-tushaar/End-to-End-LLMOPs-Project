# Integration Tests

## 1. Overview

The `integration` folder contains tests that verify whether different components of the Multi-Document RAG application work correctly together.

Unlike unit tests, which test individual functions or classes independently, integration tests validate interactions between components such as:

- Document ingestion and FAISS indexing.
- Retrieval and query rewriting.
- Conversational RAG and chat history.
- FastAPI endpoints and backend components.
- Configuration and model loading.
- Guardrails and the RAG pipeline.

The main objective is to identify problems in communication, data flow, component coordination, and execution across the application.

## 2. Integration Testing vs Unit Testing

| Unit Testing | Integration Testing |
|---|---|
| Tests individual functions or classes. | Tests interactions between components. |
| Usually isolates dependencies. | Uses multiple real components together. |
| Focuses on individual behavior. | Focuses on component communication. |
| Example: Test a document chunking function. | Example: Test document ingestion, chunking and FAISS indexing together. |

**Example:** A unit test may verify that a document is split into chunks correctly. An integration test verifies that an uploaded document is saved, loaded, split into chunks, indexed in FAISS, and made available for retrieval.

## 3. Folder Structure

```text
tests/
└── integration/
    ├── fakes.py
    ├── test_01_document_ingestion.py
    ├── test_02_retrieval_chain.py
    ├── test_03_chat_with_history.py
    ├── test_04_api_upload_chat.py
    ├── test_05_config_model.py
    ├── test_06_guardrails_pipeline.py
    └── README.md
```

Each test module focuses on a specific integration workflow.

## 4. Shared Test Dependencies: `fakes.py`

The `fakes.py` file contains reusable fake implementations of external or expensive dependencies. These avoid repeatedly creating test doubles in different test files.

### 4.1 `FakeEmbeddings`

**Purpose:** Provides deterministic embeddings without loading a real embedding model.

**Why:** Transformer embedding models can consume RAM and increase test time. Deterministic fake vectors allow FAISS operations to be tested without downloading a model.

**Example:**
```python
embeddings = FakeEmbeddings()
vector = embeddings.embed_query("What is FAISS?")
```

### 4.2 `FakeLLM`

**Purpose:** Simulates an LLM response without calling an external provider.

**Why:** Avoids API calls, costs, rate limits and unpredictable model responses.

**Example:**
```python
llm = FakeLLM()
response = llm.invoke("Explain FAISS")
```

### 4.3 `FakeModelLoader`

**Purpose:** Simulates the project's `ModelLoader`.

**Why:** Allows tests to obtain fake LLM and embedding objects without initializing external models.

**Example:**
```python
loader = FakeModelLoader()
```

### 4.4 `FakeReranker`

**Purpose:** Simulates document reranking.

**Why:** Avoids loading a real Cross-Encoder model while testing retrieval workflow coordination.

### 4.5 `FakeGuardrails`

**Purpose:** Simulates Guardrails decisions.

**Why:** Lets tests control whether input, retrieved context and generated output pass or fail validation.

### 4.6 `FakeChatIngestor`

**Purpose:** Simulates document ingestion.

**Why:** Lets API tests validate upload and session behavior without repeatedly running the complete ingestion process.

### 4.7 `FakeConversationalRAG`

**Purpose:** Simulates the ConversationalRAG component.

**Why:** Lets API tests verify chat and session behavior without loading the real LLM and RAG pipeline.

---

## 5. Integration Test Modules

### Test 01: Document Ingestion

**File:** `test_01_document_ingestion.py`

**Purpose:** Verifies that document ingestion components work together.

**Components involved:**
- `ChatIngestor`
- Document loading and chunking
- FAISS index manager
- Embeddings
- Retriever

**Workflow:**
1. Prepare an uploaded TXT document.
2. Initialize `ChatIngestor`.
3. Save and load the uploaded document.
4. Split it into chunks.
5. Generate embeddings.
6. Create and save the FAISS index.
7. Retrieve relevant document chunks.

**Example input:**
```text
FAISS is a vector similarity search library.
It helps retrieve relevant document chunks.
```

**Example query:**
```text
What is FAISS used for?
```

**Why important:** Verifies that ingestion, chunking, embeddings, indexing and retrieval work together.

### Test 02: Retrieval Chain

**File:** `test_02_retrieval_chain.py`

**Purpose:** Verifies the retrieval workflow and its interaction with query rewriting, document retrieval and reranking.

**Components involved:**
- Document ingestion
- FAISS retriever
- Query rewriter
- LLM
- Cross-Encoder reranker
- Retrieval utilities

**Workflow:**
1. Prepare and ingest a sample document.
2. Create a FAISS index.
3. Prepare a user question and chat history.
4. Rewrite the question into a standalone query.
5. Retrieve candidate documents.
6. Rerank the retrieved documents.
7. Verify the retrieval workflow.

**Example:**
```text
Previous question: What is FAISS?
Follow-up question: How does it work?
Rewritten question: What is FAISS and how does it work?
```

**Why important:** Verifies that query rewriting and retrieval work together to improve the relevance of retrieved documents.

### Test 03: Chat with History

**File:** `test_03_chat_with_history.py`

**Purpose:** Verifies that `ConversationalRAG` can use previous conversation messages when answering follow-up questions.

**Components involved:**
- `ChatIngestor`
- FAISS
- `ConversationalRAG`
- Chat history
- LCEL chain
- LLM

**Workflow:**
1. Ingest a sample document.
2. Create a FAISS index.
3. Initialize `ConversationalRAG`.
4. Load the FAISS retriever.
5. Provide previous conversation messages.
6. Ask a follow-up question.
7. Verify that an answer is returned.

**Example:**
```text
User: What is the project called?
Assistant: The project is called Lakshya AI.
User: What does it help students do?
```

The application should use conversation history to understand what "it" refers to.

**Why important:** Verifies contextual conversation handling rather than treating every question as independent.

### Test 04: API Upload and Chat

**File:** `test_04_api_upload_chat.py`

**Purpose:** Verifies that FastAPI communicates correctly with document ingestion and `ConversationalRAG`.

**Components involved:**
- FastAPI and `TestClient`
- Upload and chat endpoints
- `ChatIngestor`
- `ConversationalRAG`
- Session management

**Workflow:**
1. Initialize the FastAPI test client.
2. Upload a document through the API.
3. Verify the upload response.
4. Create or retrieve the chat session.
5. Submit a question through the chat endpoint.
6. Submit a follow-up question.
7. Verify chat response and session behavior.
8. Verify invalid session handling.

**Example:**
```text
POST /upload
POST /chat
```

Example chat payload:
```json
{
    "session_id": "test_session",
    "message": "What is FAISS?"
}
```

**Why important:** Verifies that the API layer correctly communicates with backend application components.

### Test 05: Configuration and Model Loading

**File:** `test_05_config_model.py`

**Purpose:** Verifies configuration management, API key handling, provider selection and model initialization.

**Components involved:**
- `ApiKeyManager`
- `ConfigLoader`
- `ModelLoader`
- Environment variables
- Google and Groq providers
- Hugging Face embeddings

**Main responsibilities:**

**`ApiKeyManager`**
- Reads API keys from configured sources.
- Handles environment-based keys.
- Checks missing API keys.

**`ConfigLoader`**
- Loads application configuration.
- Provides configuration values to other components.

**`ModelLoader`**
- Selects the configured LLM provider.
- Selects the configured embedding provider.
- Initializes the requested model.
- Handles invalid provider configurations.
- Supports model reuse or caching where configured.

**Example configuration:**
```yaml
llm:
  provider: groq
  model_name: openai/gpt-oss-20b

embedding_model:
  provider: huggingface
  model_name: BAAI/bge-base-en-v1.5
```

**Why important:** Ensures configuration and model initialization work together without requiring real external model calls during tests.

### Test 06: Guardrails Pipeline

**File:** `test_06_guardrails_pipeline.py`

**Purpose:** Verifies that Guardrails are correctly integrated into the actual `ConversationalRAG` pipeline.

**Components involved:**
- `ConversationalRAG`
- `GuardrailsManager`
- Input safety and prompt injection detection
- Retrieved document safety
- Scope validation
- PII filtering
- Output safety
- Hallucination evaluation
- Toxicity checks

**Testing approach:** The actual RAG pipeline orchestration is exercised. Individual Guardrails detector functions are mocked where appropriate. Unit tests already cover individual detectors; this integration test focuses on how checks are coordinated in the RAG workflow.

**Main scenarios:**
1. Unsafe input is blocked before retrieval.
2. Safe input proceeds to retrieval.
3. Unsafe retrieved documents are blocked before answer generation.
4. The complete guarded RAG pipeline generates and validates an answer.
5. Unsafe generated output is blocked before reaching the user.

**Workflow:**
```text
User Question
     |
     v
Input Guardrails
     |
     v
Query Rewriting
     |
     v
Document Retrieval
     |
     v
Context Guardrails
     |
     v
LLM Answer Generation
     |
     v
Output Guardrails
     |
     v
Final Answer
```

**Why important:** Verifies that unsafe input, retrieved content and generated answers are handled at the correct stages of the RAG pipeline.

---

## 6. Important Pytest Concepts

### 6.1 Fixtures

A fixture prepares reusable test dependencies.

```python
@pytest.fixture
def sample_data():
    return "FAISS is a vector search library."

def test_document(sample_data):
    assert "FAISS" in sample_data
```

Pytest automatically provides the fixture value to the test.

### 6.2 `tmp_path`

`tmp_path` provides a temporary directory for a test.

```python
def test_index_creation(tmp_path):
    index_dir = tmp_path / "faiss_index"
    index_dir.mkdir()
    assert index_dir.exists()
```

**Why:** Keeps test files separate from actual project data and helps isolate tests.

### 6.3 `monkeypatch`

`monkeypatch` temporarily replaces dependencies, functions or environment variables.

```python
monkeypatch.setattr(module, "ModelLoader", FakeModelLoader)
```

**Why:** Replaces the real ModelLoader during a test. Pytest restores the original behavior afterward.

### 6.4 Mocking

Mocking replaces a dependency with a controlled test object.

```python
from unittest.mock import MagicMock

retriever = MagicMock()
retriever.invoke.return_value = []
documents = retriever.invoke("What is FAISS?")
```

**Why:**
- Avoids external API calls.
- Controls test scenarios.
- Verifies whether a function was called.
- Tests error conditions.
- Reduces execution time.

### 6.5 `TestClient`

FastAPI's `TestClient` tests API endpoints without manually starting the application server.

```python
from fastapi.testclient import TestClient

client = TestClient(app)
response = client.get("/health")

assert response.status_code == 200
```

---

## 7. How to Run Integration Tests

Run all integration tests:

```bash
pytest tests/integration/ -v
```

Run a specific test module:

```bash
pytest tests/integration/test_01_document_ingestion.py -v
```

Run a particular test function:

```bash
pytest tests/integration/test_06_guardrails_pipeline.py::test_complete_guarded_rag_pipeline -v
```

Run tests with coverage:

```bash
pytest tests/integration/ --cov=multi_doc_chat --cov-report=term-missing
```

Run tests with concise output:

```bash
pytest tests/integration/ -q
```

---

## 8. Testing Best Practices

1. Keep integration tests independent of real external API calls wherever possible.
2. Use temporary directories for test files and FAISS indexes.
3. Reuse shared fake classes instead of duplicating test dependencies.
4. Test actual component interactions rather than repeating unit tests.
5. Keep test data predictable and controlled.
6. Verify both successful and failure scenarios.
7. Avoid changing production code simply to make a test pass.
8. Run the complete test suite before merging changes.
9. Keep integration tests suitable for automated CI/CD execution.

## 9. Current Integration Test Coverage

| Module | Main workflow |
|---|---|
| Test 01 | Document ingestion and FAISS indexing |
| Test 02 | Query rewriting, retrieval and reranking |
| Test 03 | Conversational RAG with chat history |
| Test 04 | FastAPI upload and chat |
| Test 05 | Configuration and model initialization |
| Test 06 | Guardrails and RAG pipeline orchestration |

The six integration test modules have passed their individual validation runs.

A separate end-to-end test can be maintained under `tests/e2e/` to validate the complete application workflow through the API.

## 10. Final Testing Architecture

```text
                 TESTING
                    |
          +---------+---------+
          |         |         |
          v         v         v
        UNIT   INTEGRATION   E2E
          |         |         |
          v         v         v
      Individual  Component  Complete
      functions   interaction application
      and classes  workflows  workflow
          |         |         |
          +---------+---------+
                    |
                    v
              CI/CD Pipeline
                    |
                    v
             Automated Testing
```

**Final objective:** Maintain reliable, repeatable tests that verify individual components, their interactions, and the complete application workflow.

## 11. In Short

- **Unit tests** check individual functions and classes independently.
- **Integration tests** check whether important project components work correctly together.
- The six integration test modules cover document ingestion, retrieval, chat history, API upload/chat, configuration and model loading, and the Guardrails-enabled RAG pipeline.
- Shared fakes and mocks keep tests predictable and avoid unnecessary external API calls.
- Run all integration tests from the project root with:

  ```bash
  pytest tests/integration/ -v
  ```

- A passing test suite gives confidence that these integrated workflows behave as expected. It does not, by itself, prove that every production scenario is covered.
