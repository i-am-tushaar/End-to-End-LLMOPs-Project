# End-to-End (E2E) Testing

## 1. Purpose

The E2E tests verify that the main application workflow works across the
FastAPI application and its connected components.

Unlike unit tests, which test individual functions, these tests exercise
complete application-level scenarios. They cover document upload,
ingestion, FAISS indexing, chat requests, RAG execution, Guardrails
orchestration, and conversation history.

The tests use the actual application routes and application
orchestration, while replacing external model calls and selected
detector dependencies with controlled test doubles.

## 2. Application Workflow

The application has two main API workflows: document upload and document
chat.

### 2.1 Document Upload and Ingestion

1.  The client sends one or more documents to `POST /upload`.
2.  FastAPI receives the uploaded files.
3.  The ingestion adapter passes the files to the ingestion component.
4.  Documents are loaded and split into chunks.
5.  The embedding model converts chunks into vectors.
6.  The FAISS index manager creates or updates the session's vector
    index.
7.  The application creates session history and returns the session ID.

### 2.2 Chat and RAG Workflow

1.  The client sends a question and session ID to `POST /chat`.
2.  The API validates the session and message.
3.  The application retrieves the conversation history for that session.
4.  The conversational RAG pipeline loads the relevant FAISS retriever.
5.  Input Guardrails validate the user query.
6.  The question may be rewritten using conversation history.
7.  The retriever finds relevant document chunks and the reranker orders
    them.
8.  Intermediate Guardrails inspect retrieved documents and context.
    These checks include document safety, scope, context quality, and
    PII filtering.
9.  The LLM generates an answer using the question and retrieved
    context.
10. Output Guardrails check the generated answer, including support from
    context, toxicity, and output safety.
11. The application updates conversation history and returns the
    response.

## 3. High-Level Workflow Diagram

``` text
                         USER
                           |
             +-------------+-------------+
             |                           |
        POST /upload                 POST /chat
             |                           |
       FastAPI API                  Validate request
             |                           |
      File ingestion                Check session
             |                           |
       Load documents              Conversational RAG
             |                           |
        Text chunking               Input Guardrails
             |                           |
         Embeddings                 Query rewriting
             |                           |
        FAISS index                 FAISS retrieval
             |                           |
       Create session               Reranking
             |                           |
       Return session ID           Intermediate Guardrails
                                         |
                                   LLM generation
                                         |
                                    Output Guardrails
                                         |
                                Update chat history
                                         |
                                  Return response
```

## 4. E2E Test Scenarios

The file `test_complete_application.py` contains five E2E scenarios.

  --------------------------------------------------------------------------
  Test                                   What it verifies
  -------------------------------------- -----------------------------------
  `test_complete_application_workflow`   Uploads a document, verifies the
                                         FAISS index artifacts, sends a chat
                                         question, checks the answer, and
                                         verifies session history.

  `test_invalid_session_chat`            Confirms that a chat request using
                                         a nonexistent session is rejected.

  `test_multiple_document_upload_chat`   Uploads multiple documents in one
                                         request, verifies the saved files
                                         and index artifacts, and checks
                                         that chat works for the session.

  `test_chat_history_followup`           Sends two questions in the same
                                         session and verifies that the
                                         second RAG invocation receives the
                                         previous user and assistant
                                         messages.

  `test_empty_chat_message`              Confirms that a whitespace-only
                                         message is rejected and does not
                                         modify conversation history.
  --------------------------------------------------------------------------

## 5. Test Dependency Strategy

The tests use the actual FastAPI application and application workflow,
but replace selected external or expensive dependencies with controlled
test doubles.

-   **Fake embeddings:** Provide predictable vectors without calling an
    external embedding service.
-   **Fake LLM:** Returns a controlled answer so assertions are
    repeatable.
-   **Fake model loader:** Supplies the shared fake embedding and LLM
    instances.
-   **Mocked Guardrails detectors:** Keep the tests focused on
    application orchestration rather than repeating detector-specific
    unit tests.
-   **Mocked reranker:** Avoids loading or calling an external reranking
    model.
-   **Temporary directories:** Isolate uploaded files and FAISS indexes
    between tests.
-   **FastAPI TestClient:** Sends requests through the application's
    actual API routes.

This approach makes E2E tests repeatable and avoids requiring live
Google or Groq API calls.

**Testing limitation:** These tests verify application integration and
workflow behavior. Because model calls and selected detectors are
controlled or mocked, they do not measure real LLM answer quality, live
provider behavior, or the detection accuracy of each Guardrails
component. Those concerns should be covered by dedicated unit tests,
evaluation tests, and controlled live-system checks.

## 6. Running the Tests

Run commands from the project root directory.

### Compile the E2E test module

``` cmd
python -m py_compile tests/e2e/test_complete_application.py
```

### Run only E2E tests

``` cmd
pytest tests/e2e/test_complete_application.py -v
```

### Run the complete test suite

``` cmd
pytest tests -v
```

## 7. Latest Test Results

The latest full test-suite run reported:

  Result                      Count
  ----------------- ---------------
  Tests collected               699
  Passed                        699
  Failed                          0
  Warnings                       30
  Execution time      25.63 seconds

The E2E module contains five tests, and all five passed in its dedicated
run.

The reported warnings came from LangChain tracing code using Pydantic
methods that are deprecated in Pydantic v2 (`dict()` and `construct()`).
They did not cause test failures. They are dependency warnings, not
evidence of failing application tests.

## 8. E2E Test File Structure

``` text
tests/
└── e2e/
    ├── __init__.py
    ├── README.md
    └── test_complete_application.py
```

-   `test_complete_application.py` contains the executable E2E tests,
    fixture, and test dependency setup.
-   `README.md` documents the application workflow, test scenarios, test
    strategy, and execution commands.

## 9. Scope of E2E Coverage

The current E2E tests cover the main upload and chat workflows through
FastAPI. They also check invalid sessions, empty messages, multiple-file
uploads, and conversation history.

They do not replace: - Unit tests for individual ingestion, retrieval,
RAG, and Guardrails functions. - Evaluation of retrieval relevance,
faithfulness, answer relevancy, correctness, or safety quality. - Live
provider tests for Google Gemini or Groq. - Production observability,
performance, load, or deployment tests.

These are separate testing and operational responsibilities within the
wider LLMOps project.
