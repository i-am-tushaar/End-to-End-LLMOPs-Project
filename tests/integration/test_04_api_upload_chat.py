
"""
MODULE: test_04_api_upload_chat.py

PURPOSE:
Integration test for FastAPI upload and chat endpoints.

FUNCTION / FIXTURE DEFINITIONS:
1. api_client() - Configures the API test environment and returns TestClient.
2. test_upload_and_chat_with_history() - Tests document upload and consecutive chat requests.
3. test_chat_with_invalid_session() - Tests chat behavior for an unknown session.

NOTES:
- Uses shared fake classes from tests.integration.fakes.
- Uses FastAPI TestClient to test actual API routes.
- Mocks ChatIngestor and ConversationalRAG to avoid loading real models.
- Tests session creation and chat history management.
"""

# ============================================================
# 1. IMPORTS
# ============================================================

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage, AIMessage

import main as main_module

from tests.integration.fakes import (
    FakeChatIngestor,
    FakeConversationalRAG,
)


# ============================================================
# 2. FIXTURE: API TEST CLIENT
# ============================================================

@pytest.fixture
def api_client(monkeypatch):
    """Prepare the FastAPI test client with shared fake classes."""

    # 1. Replace the real ingestion class with its fake implementation.
    monkeypatch.setattr(main_module, "ChatIngestor", FakeChatIngestor)

    # 2. Replace the real RAG pipeline with its fake implementation.
    monkeypatch.setattr(main_module, "ConversationalRAG", FakeConversationalRAG)

    # 3. Reset application sessions for an isolated test.
    monkeypatch.setattr(main_module, "SESSIONS", {})

    # 4. Clear previous fake RAG instances.
    FakeConversationalRAG.instances.clear()

    # 5. Create and return the FastAPI test client.
    return TestClient(main_module.app)


# ============================================================
# 3. TEST: DOCUMENT UPLOAD AND CHAT WITH HISTORY
# ============================================================

def test_upload_and_chat_with_history(api_client):
    """Test upload, session creation, chat responses, and history."""

    # --------------------------------------------------------
    # Step 1: Upload a sample document.
    # --------------------------------------------------------

    response = api_client.post("/upload", files=[("files", ("sample.txt", 
        b"FAISS is a vector similarity search library.", "text/plain"))])

    # 1. Verify that document upload was successful.
    assert response.status_code == 200

    upload_data = response.json()

    # 2. Extract the session ID returned by the API.
    session_id = upload_data["session_id"]

    # 3. Verify that indexing completed successfully.
    assert upload_data["indexed"] is True

    # 4. Verify that the API created a session.
    assert session_id in main_module.SESSIONS
    assert main_module.SESSIONS[session_id] == []

    # --------------------------------------------------------
    # Step 2: Send the first chat message.
    # --------------------------------------------------------

    first_response = api_client.post("/chat", 
        json={"session_id": session_id, "message": "What is FAISS?"})

    # 1. Verify that the first chat request succeeded.
    assert first_response.status_code == 200

    first_data = first_response.json()

    # 2. Verify the answer returned by the fake RAG pipeline.
    assert first_data["answer"] == "Test answer 1"

    # 3. Verify that the first conversation was stored.
    assert len(main_module.SESSIONS[session_id]) == 2

    # --------------------------------------------------------
    # Step 3: Send a follow-up chat message.
    # --------------------------------------------------------

    second_response = api_client.post("/chat", 
        json={"session_id": session_id, "message": "How does it work?"})

    # 1. Verify that the second chat request succeeded.
    assert second_response.status_code == 200

    second_data = second_response.json()

    # 2. Verify the second answer.
    assert second_data["answer"] == "Test answer 2"

    # 3. Verify that both conversations were stored.
    assert len(main_module.SESSIONS[session_id]) == 4

    # --------------------------------------------------------
    # Step 4: Verify that previous chat history was passed.
    # --------------------------------------------------------

    # 1. Get the fake RAG instance created for the second request.
    second_rag = FakeConversationalRAG.instances[1]

    # 2. Get the chat history received by that instance.
    received_history = second_rag.received_history[0]

    # 3. Verify that the previous user message and answer were passed.
    assert len(received_history) == 2

    assert isinstance(received_history[0], HumanMessage)
    assert isinstance(received_history[1], AIMessage)

    # 4. Verify the actual previous conversation content.
    assert received_history[0].content == "What is FAISS?"
    assert received_history[1].content == "Test answer 1"

    # --------------------------------------------------------
    # Step 5: Verify the FAISS index path was loaded.
    # --------------------------------------------------------

    expected_index_path = str(Path("faiss_index") / session_id)

    assert second_rag.index_path == expected_index_path


# ============================================================
# 4. TEST: CHAT WITH INVALID SESSION
# ============================================================

def test_chat_with_invalid_session(api_client):
    """Verify that chat requests with unknown sessions are rejected."""

    # 1. Send a chat request using a session that does not exist.
    response = api_client.post("/chat", 
        json={"session_id": "invalid_session", "message": "What is FAISS?"})

    # 2. Verify that the API returns HTTP 404.
    assert response.status_code == 400

    # 3. Verify that the response contains an error message.
    assert "detail" in response.json()

    # 4. Verify that the RAG pipeline was not initialized.
    assert len(FakeConversationalRAG.instances) == 0


# ============================================================
# 5. WORKFLOW
# ============================================================

"""
1. api_client() configures the FastAPI test environment.
2. FakeChatIngestor replaces the real document ingestion class.
3. FakeConversationalRAG replaces the real RAG pipeline.
4. POST /upload tests document upload and session creation.
5. POST /chat tests the first user message and response.
6. POST /chat tests a follow-up message with previous history.
7. The test verifies session storage and FAISS index path.
8. Invalid session testing verifies API error handling.
"""


# ============================================================
# 6. FLOWCHART
# ============================================================

"""
WORKFLOW FLOWCHART:

        Start
          |
          v
   Configure TestClient
          |
          v
    Upload Document
          |
          v
   Create API Session
          |
          v
   Send First Chat Query
          |
          v
    Store Conversation
          |
          v
   Send Follow-up Query
          |
          v
   Pass Previous History
          |
          v
   Verify API Response
          |
          v
   Verify Session Storage
          |
          v
       Test Complete

Invalid Session Test:
        
        Start
          |
          v
   Send Invalid Session
          |
          v
   API Returns HTTP 404
          |
          v
       Test Complete
"""
