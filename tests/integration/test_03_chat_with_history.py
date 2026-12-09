
"""
MODULE: test_chat_history.py

PURPOSE:
    Test whether conversation history is correctly passed
    through the conversational RAG pipeline.

FUNCTION DEFINITIONS:
    test_chat_history_in_rag_pipeline:
        Verifies that chat history reaches query rewriting
        and QA prompt preparation.

SHARED TEST DEPENDENCIES:
    FakeModelLoader: Supplies fake embeddings and LLM.
    FakeLLM: Returns predictable responses.
    FakeGuardrails: Bypasses actual safety checks.

NOTES:
    - Uses real document ingestion and FAISS indexing.
    - Uses the actual ConversationalRAG pipeline.
    - Replaces external models and Guardrails with shared fakes.
    - No paid API calls or external model downloads.
"""

from io import BytesIO

from langchain_core.messages import HumanMessage, AIMessage

import multi_doc_chat.src.document_ingestion.ingestion_orchestrator as ingestion_module
import multi_doc_chat.src.document_chat.step_02_document_retriever as retriever_module
import multi_doc_chat.src.document_chat.rag_pipeline as rag_module

from multi_doc_chat.src.document_ingestion.ingestion_orchestrator import ChatIngestor
from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG

from tests.integration.fakes import FakeModelLoader, FakeLLM, FakeGuardrails


# TEST 1: CONVERSATION HISTORY IN RAG PIPELINE
def test_chat_history_in_rag_pipeline(tmp_path, monkeypatch):
    """Verify chat history reaches query rewriting and prompt preparation."""

    # Step 1: Initialize the shared fake dependencies.
    fake_llm = FakeLLM(responses=[
        "What is Multi-Document RAG?",
        "It helps users retrieve information from documents."
    ])
    fake_loader = FakeModelLoader(llm=fake_llm)

    # Step 2: Replace external model loaders with the shared fake loader.
    monkeypatch.setattr(ingestion_module, "ModelLoader", lambda: fake_loader)
    monkeypatch.setattr(retriever_module, "ModelLoader", lambda: fake_loader)
    monkeypatch.setattr(rag_module, "ModelLoader", lambda: fake_loader)

    # Step 3: Replace actual Guardrails with the shared fake implementation.
    monkeypatch.setattr(rag_module, "GuardrailsManager", FakeGuardrails)

    # Step 4: Replace reranking with identity behavior for this history test.
    monkeypatch.setattr(
        rag_module,
        "rerank_documents",
        lambda query, documents, **kwargs: documents
    )

    # Step 5: Prepare a sample document.
    content = (
        "Multi-Document RAG allows users to upload multiple documents. "
        "It retrieves relevant information from those documents. "
        "The system uses FAISS for vector similarity search."
    )
    uploaded_file = BytesIO(content.encode("utf-8"))
    uploaded_file.name = "chat_history_test.txt"

    # Step 6: Create a real FAISS index through ChatIngestor.
    ingestor = ChatIngestor(
        temp_base=str(tmp_path / "data"),
        faiss_base=str(tmp_path / "faiss_index"),
        use_session_dirs=False
    )
    ingestor.build_retriever(
        uploaded_files=[uploaded_file],
        chunk_size=150,
        chunk_overlap=10,
        k=3,
        search_type="similarity"
    )

    # Step 7: Initialize the conversational RAG pipeline.
    rag = ConversationalRAG(session_id="test_chat_history")
    rag.load_retriever_from_faiss(index_path=str(tmp_path / "faiss_index"))

    # Step 8: Prepare an earlier conversation.
    chat_history = [
        HumanMessage(content="What is this project called?"),
        AIMessage(content="It is called Multi-Document RAG.")
    ]

    # Step 9: Capture the history passed to query rewriting.
    rewrite_history = []
    original_rewrite = rag_module.rewrite_question

    def capture_rewrite_history(*args, **kwargs):
        """Capture chat history before calling the real query rewriter."""
        rewrite_history.append(kwargs.get("chat_history"))
        return original_rewrite(*args, **kwargs)

    monkeypatch.setattr(rag_module, "rewrite_question", capture_rewrite_history)

    # Step 10: Capture the history passed to QA prompt preparation.
    prompt_history = []
    original_prompt_builder = rag_module.build_qa_prompt

    def capture_prompt_history(*args, **kwargs):
        """Capture chat history before calling the real prompt builder."""
        prompt_history.append(kwargs.get("chat_history"))
        return original_prompt_builder(*args, **kwargs)

    monkeypatch.setattr(rag_module, "build_qa_prompt", capture_prompt_history)

    # Step 11: Ask a follow-up question with previous conversation history.
    result = rag.invoke(user_input="What does it help users do?",chat_history=chat_history)


    # Step 12: Verify that history reached both pipeline stages.
    assert rewrite_history
    assert prompt_history
    assert rewrite_history[0] == chat_history
    assert prompt_history[0] == chat_history

    # Step 13: Verify that the pipeline returned an answer.
    assert result
    assert rag.chain is not None


# =============================================================================
# WORKFLOW:
# 1. Initialize shared fake dependencies.
# 2. Replace model loaders and Guardrails.
# 3. Prepare and upload a TXT document.
# 4. Create a real FAISS index.
# 5. Initialize ConversationalRAG.
# 6. Load the FAISS retriever.
# 7. Prepare previous conversation messages.
# 8. Capture history passed to rewrite_question().
# 9. Capture history passed to build_qa_prompt().
# 10. Ask a follow-up question.
# 11. Verify history reaches both stages.
# 12. Verify the RAG pipeline returns a result.
#
# FLOWCHART:
#
#        Previous Chat History
#                 |
#                 v
#          Follow-up Question
#                 |
#                 v
#         ConversationalRAG
#                 |
#                 v
#           Query Rewriter
#                 |
#                 v
#          FAISS Retriever
#                 |
#                 v
#          Context Builder
#                 |
#                 v
#           Prompt Builder
#                 |
#                 v
#             Fake LLM
#                 |
#                 v
#             RAG Result
# =============================================================================
