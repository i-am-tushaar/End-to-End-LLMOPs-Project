# Unit Tests Documentation

## 1. Overview

This directory contains unit tests for the `multi_doc_chat` application.

The purpose of unit testing is to verify that individual modules, functions, and classes work correctly in isolation.

The tests cover the main application components:

1. Document ingestion
2. Document chat and RAG pipeline
3. Guardrails and security checks
4. Configuration and model loading
5. Utility functions
6. Custom exceptions
7. Logging
8. Data models
9. Prompt templates

**Testing framework:** pytest

**Mocking:** `unittest.mock`, `MagicMock`, and pytest `monkeypatch`

**Important:** External services, LLM APIs, and model dependencies are mocked where appropriate. Unit tests should not require actual Groq API calls or unnecessary model downloads.

---

## 2. Unit Test Directory Structure

```text
tests/
└── unit/
    ├── README.md
    ├── document_ingestion/
    │   ├── test_document_chunker.py
    │   ├── test_faiss_index_manager.py
    │   └── test_ingestion_orchestrator.py
    │
    ├── document_chat/
    │   ├── test_query_rewriter.py
    │   ├── test_document_retriever.py
    │   ├── test_document_reranker.py
    │   ├── test_context_builder.py
    │   ├── test_prompt_builder.py
    │   └── test_rag_pipeline.py
    │
    ├── guardrails/
    │   ├── README.md
    │   ├── conftest.py
    │   ├── test_guardrails_manager.py
    │   ├── input/
    │   │   ├── test_input_safety.py
    │   │   ├── test_prompt_injection.py
    │   │   └── test_toxicity.py
    │   ├── intermediate/
    │   │   ├── test_context_validation.py
    │   │   ├── test_document_safety.py
    │   │   ├── test_pii_filtering.py
    │   │   └── test_scope_validation.py
    │   └── output/
    │       ├── test_hallucination_check.py
    │       ├── test_output_safety.py
    │       ├── test_output_toxicity.py
    │       └── test_pii_detection.py
    │
    ├── utils/
    │   ├── test_config_loader.py
    │   ├── test_model_loader.py
    │   ├── test_document_ops.py
    │   └── test_file_io.py
    │
    ├── exception/
    │   └── test_custom_exception.py
    │
    ├── logger/
    │   └── test_custom_logger.py
    │
    ├── model/
    │   └── test_models.py
    │
    └── prompts/
        └── test_prompt_library.py
```

---

## 3. Document Ingestion Tests

**Application source directory:** `multi_doc_chat/src/document_ingestion/`

Document ingestion accepts documents, extracts their content, splits it into chunks, and stores vector representations in FAISS.

### 3.1 `test_document_chunker.py`

**Source module:** `step_01_document_chunker.py`

Tests document chunking.

Coverage:
- Splitting documents into smaller chunks.
- Chunk size configuration.
- Chunk overlap.
- Empty document handling.
- Metadata preservation.
- Invalid input handling.

### 3.2 `test_faiss_index_manager.py`

**Source module:** `step_02_faiss_index_manager.py`

Tests FAISS index creation and management.

Coverage:
- Creating a FAISS index.
- Adding document vectors.
- Saving and loading indexes.
- Checking index existence.
- Handling missing or incomplete indexes.
- Metadata management.
- Duplicate document handling.
- Error handling.

### 3.3 `test_ingestion_orchestrator.py`

**Source module:** `ingestion_orchestrator.py`

Tests orchestration of the ingestion process.

Coverage:
- Coordinating document loading and chunking.
- Creating and managing FAISS indexes.
- Processing multiple documents.
- Handling empty inputs.
- Managing ingestion errors.
- Verifying the ingestion workflow.

---

## 4. Document Chat Tests

**Application source directory:** `multi_doc_chat/src/document_chat/`

Document chat handles user queries, retrieval, reranking, context preparation, prompt creation, and answer generation.

### 4.1 `test_query_rewriter.py`

**Source module:** `step_01_query_rewriter.py`

Tests query rewriting and contextualization.

Coverage:
- Rewriting follow-up questions.
- Using previous chat history.
- Handling standalone questions.
- Empty query handling.
- LLM response handling.
- Error handling.

### 4.2 `test_document_retriever.py`

**Source module:** `step_02_document_retriever.py`

Tests document retrieval from the vector database.

Coverage:
- Retrieving relevant documents.
- Similarity search.
- MMR retrieval.
- Empty retrieval results.
- Invalid queries.
- Retriever initialization and errors.

### 4.3 `test_document_reranker.py`

**Source module:** `step_03_document_reranker.py`

Tests document relevance ranking.

Coverage:
- Reranking retrieved documents.
- Relevance score handling.
- Sorting documents.
- Top-K selection.
- Empty document lists.
- Invalid inputs and errors.

### 4.4 `test_context_builder.py`

**Source module:** `step_04_context_builder.py`

Tests preparation of retrieved documents for the LLM.

Coverage:
- Combining document content.
- Formatting context.
- Handling document metadata.
- Empty context handling.
- Context length and validation.

### 4.5 `test_prompt_builder.py`

**Source module:** `step_05_prompt_builder.py`

Tests prompt construction.

Coverage:
- Building prompts using retrieved context.
- Adding user questions.
- Incorporating chat history.
- Required prompt variables.
- Empty and invalid inputs.

### 4.6 `test_rag_pipeline.py`

**Source module:** `rag_pipeline.py`

Tests the main RAG pipeline and coordination between its components.

Coverage:
- Pipeline initialization.
- Query processing.
- Retrieval and context preparation.
- Answer generation.
- Guardrails integration.
- Handling failures and invalid results.
- Pipeline behavior using mocked dependencies.

---

## 5. Guardrails Tests

**Application source directory:** `multi_doc_chat/guardrails/`

Guardrails protect the RAG application from unsafe user input, malicious retrieved documents, sensitive information exposure, toxic responses, and unsupported answers.

Detailed Guardrails documentation is maintained separately at:

`tests/unit/guardrails/README.md`

### 5.1 Input Guardrails

**Source directory:** `multi_doc_chat/guardrails/input/`

| Test file | Source module | Purpose |
|---|---|---|
| `test_input_safety.py` | `input_safety.py` | Validates user input, empty input, and input length. |
| `test_prompt_injection.py` | `prompt_injection.py` | Tests prompt injection and jailbreak detection. |
| `test_toxicity.py` | `toxicity.py` | Tests detection of toxic or abusive user input. |

### 5.2 Intermediate Guardrails

**Source directory:** `multi_doc_chat/guardrails/intermediate/`

| Test file | Source module | Purpose |
|---|---|---|
| `test_context_validation.py` | `context_validation.py` | Checks whether retrieved context is relevant and sufficient. |
| `test_document_safety.py` | `document_safety.py` | Detects malicious instructions and prompt injection inside retrieved documents. |
| `test_pii_filtering.py` | `pii_filtering.py` | Detects and filters PII from retrieved documents. |
| `test_scope_validation.py` | `scope_validation.py` | Classifies requests as IN_SCOPE, OUT_OF_SCOPE, or MIXED_SCOPE. |

### 5.3 Output Guardrails

**Source directory:** `multi_doc_chat/guardrails/output/`

| Test file | Source module | Purpose |
|---|---|---|
| `test_hallucination_check.py` | `hallucination_check.py` | Checks whether generated answers are supported by retrieved context. |
| `test_output_safety.py` | `output_safety.py` | Detects sensitive extraction requests and redacts PII from answers. |
| `test_output_toxicity.py` | `output_toxicity.py` | Checks generated responses for toxic content. |
| `test_pii_detection.py` | `pii_detection.py` | Tests detection of emails, phone numbers, Aadhaar, PAN, identity numbers, and addresses. |

### 5.4 Guardrails Manager

**Test file:** `test_guardrails_manager.py`

**Source module:** `multi_doc_chat/guardrails/guardrails_manager.py`

Tests the central class responsible for coordinating Guardrails.

Main methods tested:

- `__init__()` : Initializes the manager and stores shared dependencies.
- `check_input()` : Runs input validation and security checks.
- `check_retrieved_context()` : Runs intermediate checks on retrieved documents and context.
- `check_output()` : Runs output validation after answer generation.

**Shared fixtures:** `conftest.py` provides reusable sample queries, documents, mock LLMs, and mock embeddings.

### 5.5 Guardrails Test Results

Latest confirmed result:

| Guardrails category | Passed tests |
|---|---:|
| Input Guardrails | 65 |
| Intermediate Guardrails | 152 |
| Output Guardrails | 232 |
| Guardrails Manager | 26 |
| **Total** | **475** |

**Result: 475 passed, 0 failed, 0 errors.**

---

## 6. Utility Tests

**Application source directory:** `multi_doc_chat/utils/`

These tests verify reusable functions used throughout the application.

### 6.1 `test_config_loader.py`

**Source module:** `config_loader.py`

Tests configuration loading.

Coverage:
- Loading valid YAML configuration.
- Missing configuration files.
- Empty configuration files.
- Invalid YAML syntax.
- Relative file paths.

### 6.2 `test_model_loader.py`

**Source module:** `model_loader.py`

Tests API key management and model initialization.

Coverage:
- Loading API keys from environment variables.
- Handling missing API keys.
- Loading and validating secrets.
- Loading Google embeddings.
- Loading Hugging Face embeddings.
- Loading Google LLM.
- Loading Groq LLM.
- Unsupported providers.
- Missing provider configuration.
- Model initialization errors.

### 6.3 `test_document_ops.py`

**Source module:** `document_ops.py`

Tests document loading and file adaptation.

Coverage:
- Loading PDF documents.
- Loading DOCX documents.
- Loading TXT documents.
- Skipping unsupported file extensions.
- Empty document results.
- Document loading exceptions.
- File adapter behavior.
- File pointer handling.

### 6.4 `test_file_io.py`

**Source module:** `file_io.py`

Tests file reading, filename handling, and uploaded file saving.

Coverage:
- Extracting filenames from uploaded files.
- Reading file bytes.
- Supporting different file-like objects.
- Rejecting unsupported objects.
- Sanitizing filenames.
- Generating unique filenames.
- Saving supported file types.
- Skipping unsupported extensions.
- Creating target directories.
- Handling file reading and saving errors.

---

## 7. Exception Tests

**Application source:** `multi_doc_chat/exception/custom_exception.py`

**Test file:** `test_custom_exception.py`

Tests the application's custom exception handling.

Coverage:
- Storing error messages.
- Capturing file and line information.
- Including traceback information.
- Exception representation.
- Handling missing traceback information.
- Using the current exception context.

---

## 8. Logger Tests

**Application source:** `multi_doc_chat/logger/custom_logger.py`

**Test file:** `test_custom_logger.py`

Tests structured logging functionality.

Coverage:
- Logger initialization.
- Handler configuration.
- Log levels.
- Structured logger creation.
- JSON rendering.
- Timestamp processing.
- Event renaming.
- Logger naming and module information.

---

## 9. Model Tests

**Application source:** `multi_doc_chat/model/models.py`

**Test file:** `test_models.py`

Tests Pydantic models and application data validation.

Coverage:
- `ChatAnswer`
- `UploadResponse`
- `ChatRequest`
- `ChatResponse`
- `PromptType`

Tests include:
- Valid data.
- Required fields.
- Missing fields.
- Invalid data types.
- Empty answers.
- Maximum answer length.
- Enum values and validation.

---

## 10. Prompt Tests

**Application source:** `multi_doc_chat/prompts/prompt_library.py`

**Test file:** `test_prompt_library.py`

Tests prompt templates and the prompt registry.

Coverage:
- Contextualization prompt.
- Context-based question-answering prompt.
- Required template variables.
- Prompt instructions.
- Message placeholders.
- Prompt registry keys.
- Correct prompt references.
- Chat prompt template validation.

---

## 11. Shared Fixtures and Mocking

Pytest fixtures provide reusable test data and dependencies.

Important fixture locations:

- `tests/conftest.py`: Project-wide fixtures, where defined.
- `tests/unit/guardrails/conftest.py`: Shared Guardrails fixtures.

Common testing tools:

| Tool | Purpose |
|---|---|
| `pytest` | Executes tests and manages fixtures. |
| `@pytest.fixture` | Creates reusable test data and dependencies. |
| `MagicMock` | Simulates objects such as LLMs and embeddings. |
| `monkeypatch` | Temporarily replaces functions, attributes, or environment variables. |
| `assert` | Verifies expected behavior. |
| `pytest.raises()` | Checks that expected exceptions are raised. |
| `@pytest.mark.parametrize` | Runs the same test with multiple input values. |

Mocking external dependencies keeps unit tests predictable and avoids unnecessary API calls.

---

## 12. How to Run Unit Tests

Run these commands from the project root directory.

### Run all unit tests

```cmd
python -m pytest tests/unit/ -v
```

### Run document ingestion tests

```cmd
python -m pytest tests/unit/document_ingestion/ -v
```

### Run document chat tests

```cmd
python -m pytest tests/unit/document_chat/ -v
```

### Run Guardrails tests

```cmd
python -m pytest tests/unit/guardrails/ -v
```

### Run utility tests

```cmd
python -m pytest tests/unit/utils/ -v
```

### Run exception tests

```cmd
python -m pytest tests/unit/exception/ -v
```

### Run logger tests

```cmd
python -m pytest tests/unit/logger/ -v
```

### Run model tests

```cmd
python -m pytest tests/unit/model/ -v
```

### Run prompt tests

```cmd
python -m pytest tests/unit/prompts/ -v
```

### Run one test file

```cmd
python -m pytest tests/unit/guardrails/test_guardrails_manager.py -v
```

### Show a short test summary

```cmd
python -m pytest tests/unit/ -q
```

### Run with coverage

If `pytest-cov` is installed:

```cmd
python -m pytest tests/unit/ --cov=multi_doc_chat --cov-report=term-missing
```

---

## 13. Understanding Pytest Results

Example:

```text
============================= test session starts =============================
collected 475 items

tests/unit/guardrails/... PASSED
tests/unit/guardrails/... PASSED

============================= 475 passed =============================
```

Meaning:

- `collected 475 items`: Pytest discovered 475 test cases.
- `PASSED`: The test completed successfully.
- `FAILED`: An assertion or expected behavior did not match.
- `ERROR`: A test could not execute correctly, often due to setup or fixture problems.
- `SKIPPED`: A test was intentionally not executed.

---

## 14. Unit Testing Workflow

The unit testing process follows this sequence:

1. Identify an application module inside `multi_doc_chat/`.
2. Create a corresponding test file under `tests/unit/`.
3. Import the actual application module.
4. Prepare sample inputs and reusable fixtures.
5. Mock external dependencies where necessary.
6. Test normal inputs and expected outputs.
7. Test invalid inputs and error handling.
8. Run the individual test file.
9. Fix test issues and rerun until successful.
10. Run the complete unit-test suite.

### Overall workflow

```text
multi_doc_chat/
       |
       v
 Identify application module
       |
       v
 Create corresponding test file
       |
       v
 Prepare fixtures and test data
       |
       v
 Mock external dependencies
       |
       v
 Execute individual tests
       |
       v
 Verify expected behavior
       |
       v
 Run complete unit test suite
       |
       v
 Review test results
```

---

## 15. Unit Tests vs Integration Tests

| Unit Tests | Integration Tests |
|---|---|
| Test individual modules or functions. | Test multiple connected modules. |
| Usually mock external dependencies. | Verify how components work together. |
| Execute quickly. | May take longer. |
| Focus on isolated behavior. | Focus on component interactions. |

For example:

- A unit test checks whether the document chunker correctly splits a document.
- An integration test checks whether document ingestion successfully connects chunking, embeddings, and FAISS storage.

---

## 16. Important Notes

1. Keep test files organized according to the application source structure.
2. Use descriptive test function names beginning with `test_`.
3. Use fixtures for reusable test data.
4. Mock external APIs and expensive model dependencies when testing isolated behavior.
5. Do not modify application logic only to satisfy an incorrect test expectation.
6. Test both successful and failure scenarios.
7. Update this README whenever test modules or folder structures change.
8. Keep detailed Guardrails-specific documentation in `tests/unit/guardrails/README.md`.

---

## 17. Final Summary

The `tests/unit/` directory provides isolated testing for the major components of the Multi-Document RAG application.

It verifies document ingestion, retrieval, RAG orchestration, Guardrails, configuration, model loading, utilities, exceptions, logging, data models, and prompt templates.

The goal is to catch defects early, verify individual module behavior, and make the application easier to maintain as new features are added.

**Latest confirmed Guardrails result: 475 passed, 0 failed, 0 errors.**
