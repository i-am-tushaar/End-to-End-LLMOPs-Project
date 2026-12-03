"""
MODULE: test_main.py

PURPOSE:
Tests the application API endpoints and their expected request/response behaviour.

FUNCTION / FIXTURE DEFINITIONS:
- test_health_returns_success(): Verify that the health-check endpoint returns a successful response.
- test_homepage_returns_html(): Verify that the homepage route returns HTML successfully.
- test_swagger_docs_are_available(): Verify that FastAPI's Swagger UI is accessible.
- test_openapi_schema_contains_api_routes(): Verify that the OpenAPI specification is generated correctly.
- test_upload_successfully_creates_session(): Verify that uploading a document creates a chat session.
- test_upload_without_files_returns_validation_error(): Verify that the upload endpoint rejects a request
- test_upload_ingestion_failure_returns_server_error(): Verify that an unexpected error during document ingestion
- test_chat_with_invalid_session_returns_bad_request(): Verify that chat requests using an unknown session ID are rejected.
- test_chat_with_empty_message_returns_bad_request(): Verify that whitespace-only messages are rejected.
- test_chat_missing_required_fields_returns_validation_error(): Verify that FastAPI rejects a chat request without required fields.
- test_chat_success_saves_answer_and_history(): Verify that a valid chat request:
- test_chat_rag_failure_returns_server_error(): Verify that an unexpected RAG error is handled by the API.

NOTES:
- This documentation describes the existing tests; it does not change their assertions or expected behaviour.
- Fixtures, mocks and parametrized cases are described by their names and implementation below.
"""
from fastapi.testclient import TestClient
import main


# Create a test client to send requests to the FastAPI application.
# No separate Uvicorn server needs to be started.
client = TestClient(main.app)


# ============================================================
# TEST 1: HEALTH-CHECK API
# ============================================================

def test_health_returns_success():
    """
    Verify that the health-check endpoint returns a successful response.

    Expected:
        Status code: 200
        Response body: {"status": "ok"}
    """

    # Send a GET request to the health-check endpoint.
    response = client.get("/health")

    # Check that the API request succeeded.
    assert response.status_code == 200

    # Check that the response contains the expected JSON data.
    assert response.json() == {"status": "ok"}


# ============================================================
# TEST 2: HOMEPAGE API
# ============================================================

def test_homepage_returns_html():
    """
    Verify that the homepage route returns HTML successfully.

    Expected:
        Status code: 200
        Content type: HTML
    """

    # Send a GET request to the homepage.
    response = client.get("/")

    # Check that the homepage loaded successfully.
    assert response.status_code == 200

    # Check that the response contains HTML content.
    assert "text/html" in response.headers["content-type"]



# ============================================================
# TEST 3: SWAGGER UI DOCUMENTATION
# ============================================================

def test_swagger_docs_are_available():
    """
    Verify that FastAPI's Swagger UI is accessible.

    Expected:
        Status code: 200
        Content type: HTML
    """

    # Request the Swagger UI page.
    response = client.get("/docs")

    # Verify that the documentation page loads successfully.
    assert response.status_code == 200

    # Swagger UI is an HTML page.
    assert "text/html" in response.headers["content-type"]



# ============================================================
# TEST 4: OPENAPI SCHEMA
# ============================================================

def test_openapi_schema_contains_api_routes():
    """
    Verify that the OpenAPI specification is generated correctly.

    The schema describes available API routes and their methods.
    """

    # Request the automatically generated OpenAPI specification.
    response = client.get("/openapi.json")

    # Confirm that the schema request succeeds.
    assert response.status_code == 200

    # Convert the JSON response into a Python dictionary.
    schema = response.json()

    # Confirm that the schema contains the routes we expect.
    assert "/health" in schema["paths"]
    assert "/upload" in schema["paths"]
    assert "/chat" in schema["paths"]



# ============================================================
# TEST 5: SUCCESSFUL DOCUMENT UPLOAD
# ============================================================

def test_upload_successfully_creates_session(monkeypatch):
    """
    Verify that uploading a document creates a chat session.

    We mock ChatIngestor to avoid running the real ingestion pipeline.
    """

    # Create a fake ingestion class for this test.
    class FakeChatIngestor:
        def __init__(self, use_session_dirs):
            # Simulate the session ID normally generated by ingestion.
            self.session_id = "test-session-123"

            # Verify that session-specific directories are enabled.
            assert use_session_dirs is True

        def built_retriver(
            self,
            uploaded_files,
            search_type,
            fetch_k,
            lambda_mult,
        ):
            # Verify that the API passes the expected retrieval settings.
            assert len(uploaded_files) == 1
            assert search_type == "mmr"
            assert fetch_k == 20
            assert lambda_mult == 0.5

            # Verify that the uploaded file can be read.
            assert uploaded_files[0].name == "notes.txt"
            assert uploaded_files[0].getbuffer() == b"Sample document"

    # Replace the real class with our fake class during this test.
    monkeypatch.setattr(
        main,
        "ChatIngestor",
        FakeChatIngestor,
    )

    # Send a file to the upload endpoint.
    response = client.post(
        "/upload",
        files=[
            (
                "files",
                ("notes.txt", b"Sample document", "text/plain"),
            )
        ],
    )

    # Verify the API response.
    assert response.status_code == 200

    data = response.json()

    assert data["session_id"] == "test-session-123"
    assert data["indexed"] is True
    assert data["message"] == "Indexing complete with MMR"

    # Verify that the API initialized an empty chat history.
    assert main.SESSIONS["test-session-123"] == []



# ============================================================
# TEST 6: UPLOAD WITHOUT FILES
# ============================================================

def test_upload_without_files_returns_validation_error():
    """
    Verify that the upload endpoint rejects a request
    when the required 'files' field is missing.

    Expected:
        HTTP 422 — Unprocessable Entity
    """

    # Send an upload request without attaching any files.
    response = client.post("/upload")

    # FastAPI should reject the request during input validation.
    assert response.status_code == 422

    # Verify that the validation response contains error details.
    assert "detail" in response.json()



# ============================================================
# TEST 7: UPLOAD INGESTION FAILURE
# ============================================================

def test_upload_ingestion_failure_returns_server_error(monkeypatch):
    """
    Verify that an unexpected error during document ingestion
    is converted into an HTTP 500 response.

    We simulate the failure instead of breaking the real pipeline.
    """

    # Create a fake ingestion class that deliberately fails.
    class FailingChatIngestor:
        def __init__(self, use_session_dirs):
            self.session_id = "failed-session"

        def built_retriver(self, **kwargs):
            # Simulate an unexpected document-processing error.
            raise RuntimeError("Simulated ingestion failure")

    # Temporarily replace the real ingestion class.
    monkeypatch.setattr(
        main,
        "ChatIngestor",
        FailingChatIngestor,
    )

    # Upload a sample file to trigger the simulated failure.
    response = client.post(
        "/upload",
        files=[
            (
                "files",
                ("notes.txt", b"Sample document", "text/plain"),
            )
        ],
    )

    # The API should return HTTP 500 for the unexpected error.
    assert response.status_code == 500

    # Confirm that the response explains which operation failed.
    assert "Upload failed" in response.json()["detail"]



# ============================================================
# TEST 8: CHAT WITH AN INVALID SESSION ID
# ============================================================

def test_chat_with_invalid_session_returns_bad_request():
    """
    Verify that chat requests using an unknown session ID are rejected.

    Expected:
        HTTP 400 — Bad Request
        Error message indicates that the session is invalid or expired.
    """

    # Use a session ID that has not been created.
    response = client.post(
        "/chat",
        json={
            "session_id": "unknown-session",
            "message": "Summarize my document",
        },
    )

    # The API should reject requests for nonexistent sessions.
    assert response.status_code == 400

    # Verify that the error message explains the problem.
    assert "Invalid or expired session_id" in response.json()["detail"]



# ============================================================
# TEST 9: CHAT WITH AN EMPTY MESSAGE
# ============================================================

def test_chat_with_empty_message_returns_bad_request():
    """
    Verify that whitespace-only messages are rejected.

    A valid session is required to reach the message validation check.
    Expected:
        HTTP 400 — Bad Request
    """

    # Create a valid session so the request reaches message validation.
    main.SESSIONS["test-session-123"] = []

    # Send a message containing only spaces.
    response = client.post(
        "/chat",
        json={
            "session_id": "test-session-123",
            "message": "   ",
        },
    )

    # Confirm that the API rejects the empty message.
    assert response.status_code == 400

    # Confirm the returned error message.
    assert response.json()["detail"] == "Message cannot be empty"



# ============================================================
# TEST 10: CHAT REQUEST WITH MISSING REQUIRED FIELDS
# ============================================================

def test_chat_missing_required_fields_returns_validation_error():
    """
    Verify that FastAPI rejects a chat request without required fields.

    ChatRequest requires:
        1. session_id
        2. message

    Expected:
        HTTP 422 — Unprocessable Entity
    """

    # Send an empty JSON object instead of the required fields.
    response = client.post("/chat", json={})

    # FastAPI should reject the request during request validation.
    assert response.status_code == 422

    # Confirm that the response contains validation error details.
    assert "detail" in response.json()



# ============================================================
# TEST 11: SUCCESSFUL CHAT AND CONVERSATION HISTORY
# ============================================================

def test_chat_success_saves_answer_and_history(monkeypatch):
    """
    Verify that a valid chat request:
        1. Loads the retriever.
        2. Sends the question and previous history to RAG.
        3. Returns the generated answer.
        4. Saves the new question and answer in session history.
    """

    session_id = "test-session-123"

    # Prepare an existing conversation for this session.
    main.SESSIONS[session_id] = [
        {"role": "user", "content": "What is this document about?"},
        {"role": "assistant", "content": "It is about software testing."},
    ]

    # Fake RAG class: simulates retrieval and answer generation.
    class FakeConversationalRAG:
        def __init__(self, session_id):
            assert session_id == "test-session-123"

        def load_retriever_from_faiss(
            self,
            index_path,
            search_type,
            fetch_k,
            lambda_mult,
        ):
            # Verify that the API uses the expected retrieval settings.
            assert index_path == f"faiss_index/{session_id}"
            assert search_type == "mmr"
            assert fetch_k == 20
            assert lambda_mult == 0.5

        def invoke(self, message, chat_history):
            # Confirm that the user's current question reaches RAG.
            assert message == "Summarize the document"

            # Confirm that the earlier conversation was passed to RAG.
            assert len(chat_history) == 2
            assert chat_history[0].content == "What is this document about?"
            assert chat_history[1].content == "It is about software testing."

            # Return a simulated answer instead of calling a real LLM.
            return "The document explains software testing."

    # Replace the real RAG class with our fake class for this test.
    monkeypatch.setattr(
        main,
        "ConversationalRAG",
        FakeConversationalRAG,
    )

    # Send a valid chat request.
    response = client.post(
        "/chat",
        json={
            "session_id": session_id,
            "message": "Summarize the document",
        },
    )

    # Verify the successful HTTP response and answer.
    assert response.status_code == 200
    assert response.json() == {
        "answer": "The document explains software testing."
    }

    # Verify that the new user message was saved.
    history = main.SESSIONS[session_id]
    assert history[-2] == {
        "role": "user",
        "content": "Summarize the document",
    }

    # Verify that the generated answer was saved.
    assert history[-1] == {
        "role": "assistant",
        "content": "The document explains software testing.",
    }



# ============================================================
# TEST 12: CHAT RAG FAILURE HANDLING
# ============================================================

def test_chat_rag_failure_returns_server_error(monkeypatch):
    """
    Verify that an unexpected RAG error is handled by the API.

    Expected:
        HTTP 500 — Internal Server Error
        A safe, generic error message without internal exception details.
    """

    # Create a valid session so the request reaches the RAG pipeline.
    session_id = "test-session-123"
    main.SESSIONS[session_id] = []

    # Create a fake RAG class that simulates a failure.
    class FailingConversationalRAG:
        def __init__(self, session_id):
            pass

        def load_retriever_from_faiss(self, **kwargs):
            # Simulate successful retriever loading.
            pass

        def invoke(self, message, chat_history):
            # Simulate an unexpected error during answer generation.
            raise RuntimeError("Simulated RAG failure")

    # Replace the real RAG class with the failing test version.
    monkeypatch.setattr(
        main,
        "ConversationalRAG",
        FailingConversationalRAG,
    )

    # Send a valid request that triggers the simulated RAG failure.
    response = client.post(
        "/chat",
        json={
            "session_id": session_id,
            "message": "Explain the document",
        },
    )

    # Verify that the API returns an internal server error.
    assert response.status_code == 500

    # Verify that the error response identifies the failed operation.
    assert response.json()["detail"] == (
    "Something went wrong while processing your question. Please try again.")


#==============================================================================
# WORKFLOW
# HTTP request/test client -> API endpoint -> application logic -> response/status -> assertions.
#
# FLOWCHART (Mermaid)
# ```mermaid
# flowchart TD
#     A[Arrange inputs and dependencies] --> B[Execute code under test]
#     B --> C[Capture result or side effect]
#     C --> D{Expected behaviour?}
#     D -->|Yes| E[ test passes ]
#     D -->|No| F[ test fails with assertion ]
# ```
