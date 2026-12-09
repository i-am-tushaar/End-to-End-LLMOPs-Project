
"""
===============================================================================
MODULE: tests/e2e/test_complete_application.py

PURPOSE:
    Test the complete Multi-Document RAG application through FastAPI.

FUNCTION / FIXTURE DEFINITIONS:
    1. e2e_client(): Configures the application with fake models and mocks.
    2. test_complete_application_workflow(): Tests upload through final response.
    3. test_invalid_session_chat(): Tests invalid session rejection.
    4. test_multiple_document_upload_chat(): Tests multiple document upload and chat.
    5. test_chat_history_followup(): Tests conversation history across questions.
    6. test_empty_chat_message(): Tests empty message rejection.

WORKFLOW:
    Upload -> Ingestion -> FAISS -> Chat -> Retrieval
    -> Guardrails -> LLM -> Response -> Session History

NOTES:
    - Uses actual FastAPI, ingestion, FAISS, RAG, and Guardrails orchestration.
    - Uses fake embeddings and LLM to avoid external API calls.
    - Mocks individual Guardrails detectors and the reranker.
    - Uses temporary directories to isolate test data.
===============================================================================
"""


# =============================================================================
# 1. IMPORTS
# =============================================================================

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main as main_module

import multi_doc_chat.src.document_ingestion.ingestion_orchestrator as ingestion_module
import multi_doc_chat.src.document_chat.step_02_document_retriever as retriever_module
import multi_doc_chat.src.document_chat.rag_pipeline as rag_module
import multi_doc_chat.guardrails.guardrails_manager as guardrails_module

from tests.integration.fakes import FakeEmbeddings, FakeLLM, FakeModelLoader


# =============================================================================
# 2. FIXTURE: E2E APPLICATION CLIENT
# =============================================================================

@pytest.fixture
def e2e_client(tmp_path, monkeypatch):
    """Configure the actual application with controlled test dependencies."""

    # Step 1: Isolate test files and FAISS indexes.
    monkeypatch.chdir(tmp_path)

    # Step 2: Create shared fake models.
    fake_embeddings = FakeEmbeddings()
    fake_llm = FakeLLM(["FAISS is a library for efficient vector similarity search."])

    # Step 3: Return the same fake models wherever ModelLoader is used.
    def fake_model_loader():
        """Return shared fake embeddings and LLM."""
        return FakeModelLoader(embeddings=fake_embeddings, llm=fake_llm)

    # Step 4: Replace model loading in ingestion, retrieval, and RAG.
    monkeypatch.setattr(ingestion_module, "ModelLoader", fake_model_loader)
    monkeypatch.setattr(retriever_module, "ModelLoader", fake_model_loader)
    monkeypatch.setattr(rag_module, "ModelLoader", fake_model_loader)

    # Step 5: Mock input Guardrails detectors.
    monkeypatch.setattr(guardrails_module, "check_input_safety", lambda text: (True, "Safe"))
    monkeypatch.setattr(guardrails_module, "check_prompt_security", lambda *a, **kw: {"passed": True})
    monkeypatch.setattr(guardrails_module, "is_abusive_content_request", lambda text: False)
    monkeypatch.setattr(guardrails_module, "detect_toxicity", lambda text: (False, "Safe"))

    # Step 6: Mock intermediate Guardrails detectors.
    monkeypatch.setattr(guardrails_module, "check_documents_safety", lambda docs, **kw: {
        "passed": True, "safe_documents": docs,
    })
    monkeypatch.setattr(guardrails_module, "classify_scope", lambda *a, **kw: {"category": "IN_SCOPE"})
    monkeypatch.setattr(guardrails_module, "get_scope_response", lambda result: {"instruction": ""})
    monkeypatch.setattr(guardrails_module, "check_context_quality", lambda *a, **kw: {
        "passed": True, "reason": "Context is relevant.",
    })
    monkeypatch.setattr(guardrails_module, "filter_documents_pii", lambda docs, **kw: {
        "documents": docs, "total_documents": len(docs), "total_pii_detected": 0,
    })

    # Step 7: Mock output Guardrails detectors.
    monkeypatch.setattr(guardrails_module, "check_hallucination", lambda *a, **kw: {
        "status": "SUPPORTED", "reason": "Answer is supported.",
    })
    monkeypatch.setattr(guardrails_module, "check_output_toxicity", lambda answer: (False, "Safe"))
    monkeypatch.setattr(guardrails_module, "apply_output_safety", lambda query, answer: answer)

    # Step 8: Avoid external reranker and question-rewriting models.
    monkeypatch.setattr(rag_module, "rerank_documents", lambda query, docs: docs)
    monkeypatch.setattr(rag_module.ConversationalRAG, "_rewrite_question", lambda self, query, history: query)

    # Step 9: Reset API session storage.
    monkeypatch.setattr(main_module, "SESSIONS", {})

    # Step 10: Return the actual FastAPI test client.
    return TestClient(main_module.app)


# =============================================================================
# 3. TEST: COMPLETE APPLICATION WORKFLOW
# =============================================================================

def test_complete_application_workflow(e2e_client):
    """Test document upload through the final guarded API response."""

    # Step 1: Upload a TXT document through the API.
    upload_response = e2e_client.post("/upload", files=[
        ("files", ("faiss_guide.txt", b"FAISS is a library for efficient vector similarity search.", "text/plain"))
    ])

    # Step 2: Verify successful upload and indexing.
    assert upload_response.status_code == 200
    upload_data = upload_response.json()
    session_id = upload_data["session_id"]

    assert upload_data["indexed"] is True
    assert session_id in main_module.SESSIONS

    # Step 3: Verify FAISS index artifacts.
    index_dir = Path("faiss_index") / session_id
    assert (index_dir / "index.faiss").exists()
    assert (index_dir / "index.pkl").exists()
    assert (index_dir / "ingested_meta.json").exists()

    # Step 4: Submit a question through the chat API.
    chat_response = e2e_client.post("/chat", json={
        "session_id": session_id, "message": "What is FAISS used for?",
    })

    # Step 5: Verify the final API response.
    assert chat_response.status_code == 200
    answer = chat_response.json()["answer"]
    assert "FAISS" in answer
    assert "similarity search" in answer

    # Step 6: Verify conversation history.
    assert len(main_module.SESSIONS[session_id]) == 2


# =============================================================================
# 4. TEST: INVALID SESSION CHAT
# =============================================================================

def test_invalid_session_chat(e2e_client):
    """Verify that chat requests with invalid sessions are rejected."""

    # Step 1: Submit a chat request using a nonexistent session.
    response = e2e_client.post("/chat", json={
        "session_id": "invalid_session", "message": "What is FAISS?",
    })

    # Step 2: Verify that the API rejects the request.
    assert response.status_code == 400

    # Step 3: Verify that an error message is returned.
    assert "detail" in response.json()


# =============================================================================
# 5. TEST: MULTIPLE DOCUMENT UPLOAD AND CHAT
# =============================================================================

def test_multiple_document_upload_chat(e2e_client):
    """Verify that multiple documents can be uploaded, indexed, and queried."""

    # Step 1: Prepare two documents.
    files = [
        ("files", ("faiss_guide.txt", b"FAISS is a library for efficient vector similarity search.", "text/plain")),
        ("files", ("embedding_guide.txt", b"Embeddings convert text into numerical vectors for semantic search.", "text/plain")),
    ]

    # Step 2: Upload both documents in one request.
    upload_response = e2e_client.post("/upload", files=files)

    # Step 3: Verify successful upload and session creation.
    assert upload_response.status_code == 200
    upload_data = upload_response.json()
    session_id = upload_data["session_id"]

    assert upload_data["indexed"] is True
    assert session_id in main_module.SESSIONS

    # Step 4: Verify both uploaded files were saved.
    session_dir = Path("data") / session_id
    assert len(list(session_dir.glob("*.txt"))) == 2

    # Step 5: Verify FAISS index artifacts.
    index_dir = Path("faiss_index") / session_id
    assert (index_dir / "index.faiss").exists()
    assert (index_dir / "index.pkl").exists()
    assert (index_dir / "ingested_meta.json").exists()

    # Step 6: Ask a question using the created session.
    chat_response = e2e_client.post("/chat", json={
        "session_id": session_id, "message": "What is FAISS?",
    })

    # Step 7: Verify successful RAG response.
    assert chat_response.status_code == 200
    assert "FAISS" in chat_response.json()["answer"]


# =============================================================================
# 6. TEST: CHAT HISTORY AND FOLLOW-UP QUESTION
# =============================================================================

def test_chat_history_followup(e2e_client, monkeypatch):
    """Verify that previous conversation history reaches the RAG pipeline."""

    # Step 1: Capture history passed to ConversationalRAG.invoke().
    captured_histories = []
    original_invoke = rag_module.ConversationalRAG.invoke

    def track_invoke(self, user_input, chat_history=None):
        """Capture history while preserving actual RAG execution."""
        captured_histories.append(chat_history)
        return original_invoke(self, user_input, chat_history)

    monkeypatch.setattr(rag_module.ConversationalRAG, "invoke", track_invoke)

    # Step 2: Upload a document and create a session.
    upload_response = e2e_client.post("/upload", files=[
        ("files", ("faiss_guide.txt", b"FAISS is a library for efficient vector similarity search.", "text/plain"))
    ])

    assert upload_response.status_code == 200
    session_id = upload_response.json()["session_id"]

    # Step 3: Ask the first question.
    first_response = e2e_client.post("/chat", json={
        "session_id": session_id, "message": "What is FAISS?",
    })
    assert first_response.status_code == 200

    # Step 4: Ask a follow-up question in the same session.
    second_response = e2e_client.post("/chat", json={
        "session_id": session_id, "message": "How does it work?",
    })
    assert second_response.status_code == 200

    # Step 5: Verify history passed to both RAG invocations.
    assert len(captured_histories) == 2
    assert len(captured_histories[0]) == 0
    assert len(captured_histories[1]) == 2

    # Step 6: Verify the previous user and assistant messages.
    assert captured_histories[1][0].content == "What is FAISS?"
    assert captured_histories[1][1].content == first_response.json()["answer"]

    # Step 7: Verify both conversation turns are stored.
    assert len(main_module.SESSIONS[session_id]) == 4


# =============================================================================
# 7. TEST: EMPTY CHAT MESSAGE VALIDATION
# =============================================================================

def test_empty_chat_message(e2e_client):
    """Verify empty chat messages are rejected without changing history."""

    # Step 1: Upload a document and create a valid session.
    upload_response = e2e_client.post("/upload", files=[
        ("files", ("faiss_guide.txt", b"FAISS is a library for efficient vector similarity search.", "text/plain"))
    ])

    assert upload_response.status_code == 200
    session_id = upload_response.json()["session_id"]

    # Step 2: Capture the initial conversation history.
    initial_history = main_module.SESSIONS[session_id].copy()

    # Step 3: Send a chat request containing only whitespace.
    response = e2e_client.post("/chat", json={
        "session_id": session_id, "message": "   ",
    })

    # Step 4: Verify that the API rejects the empty message.
    assert response.status_code == 400
    assert response.json()["detail"] == "Message cannot be empty"

    # Step 5: Verify that conversation history remains unchanged.
    assert main_module.SESSIONS[session_id] == initial_history


# =============================================================================
# 8. APPLICATION WORKFLOW
# =============================================================================

# Upload:
# User -> POST /upload -> FastAPIFileAdapter -> ChatIngestor
#       -> Load Documents -> Chunk -> Embeddings -> FAISS
#       -> Initialize Session -> Return Session ID

# Chat:
# User -> POST /chat -> Validate Session and Message
#       -> ConversationalRAG -> Load FAISS Retriever
#       -> Input Guardrails -> Query Rewriting
#       -> Retrieval -> Intermediate Guardrails
#       -> LLM -> Output Guardrails -> Update History
#       -> Return ChatResponse


# =============================================================================
# 9. FLOWCHART
# =============================================================================

# User
#   |
#   v
# FastAPI Application
#   |
#   +----> POST /upload
#   |         |
#   |         v
#   |     ChatIngestor
#   |         |
#   |         v
#   |     Chunking and Embeddings
#   |         |
#   |         v
#   |     FAISS Index
#   |         |
#   |         v
#   |     Session Created
#   |
#   +----> POST /chat
#             |
#             v
#       Validate Session and Message
#             |
#             v
#       ConversationalRAG
#             |
#             v
#       Input Guardrails
#             |
#             v
#       Retrieval and Reranking
#             |
#             v
#       Intermediate Guardrails
#             |
#             v
#       LLM Answer Generation
#             |
#             v
#       Output Guardrails
#             |
#             v
#       Update Conversation History
#             |
#             v
#       Return Response

# =============================================================================
