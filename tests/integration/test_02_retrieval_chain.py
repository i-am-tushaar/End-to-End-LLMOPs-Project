
"""
MODULE: test_rag_retrieval_pipeline.py

PURPOSE:
    Test query rewriting, FAISS retrieval, document reranking,
    safe context building, and QA prompt preparation.

FUNCTION DEFINITIONS:
    test_rag_retrieval_pipeline:
        Tests the connected RAG retrieval workflow.

SHARED TEST DEPENDENCIES:
    FakeModelLoader: Supplies deterministic embeddings and a fake LLM.
    FakeLLM: Simulates the query-rewriting LLM.
    FakeReranker: Simulates Cross-Encoder relevance scoring.

NOTES:
    - Document ingestion and FAISS indexing/retrieval are real.
    - External embedding, LLM, and Cross-Encoder models are replaced.
    - Shared fakes are imported from integration/fakes.py.
    - No paid API or external model download is required.
"""

from io import BytesIO

from langchain_core.prompts import ChatPromptTemplate

import multi_doc_chat.src.document_ingestion.ingestion_orchestrator as ingestion_module
import multi_doc_chat.src.document_chat.step_02_document_retriever as retriever_module
import multi_doc_chat.src.document_chat.step_03_document_reranker as reranker_module

from multi_doc_chat.src.document_ingestion.ingestion_orchestrator import ChatIngestor
from multi_doc_chat.src.document_chat.step_01_query_rewriter import rewrite_question
from multi_doc_chat.src.document_chat.step_02_document_retriever import load_faiss_retriever
from multi_doc_chat.src.document_chat.step_03_document_reranker import rerank_documents
from multi_doc_chat.src.document_chat.step_04_context_builder import build_safe_context
from multi_doc_chat.src.document_chat.step_05_prompt_builder import build_qa_prompt

from tests.integration.fakes import FakeModelLoader, FakeLLM, FakeReranker


# TEST 1: COMPLETE RETRIEVAL AND CONTEXT PREPARATION WORKFLOW
def test_rag_retrieval_pipeline(tmp_path, monkeypatch):
    """Test query rewriting through final QA prompt preparation."""

    # Step 1: Initialize shared fakes with test-specific responses.
    fake_llm = FakeLLM(responses=["What is FAISS and how is it used?"])
    fake_loader = FakeModelLoader(llm=fake_llm)
    fake_reranker = FakeReranker()

    # Step 2: Replace model loaders in ingestion and retrieval modules.
    monkeypatch.setattr(ingestion_module, "ModelLoader", lambda: fake_loader)
    monkeypatch.setattr(retriever_module, "ModelLoader", lambda: fake_loader)

    # Step 3: Replace the external Cross-Encoder with the shared fake.
    monkeypatch.setattr(reranker_module, "get_reranker", lambda: fake_reranker)

    # Step 4: Prepare a sample TXT document in memory.
    content = (
        "FAISS is a library for efficient similarity search. "
        "FAISS stores vectors in an index for fast retrieval. "
        "Vector search helps find relevant document information."
    )
    uploaded_file = BytesIO(content.encode("utf-8"))
    uploaded_file.name = "retrieval_test.txt"

    # Step 5: Initialize ChatIngestor with temporary directories.
    ingestor = ChatIngestor(
        temp_base=str(tmp_path / "data"),
        faiss_base=str(tmp_path / "faiss_index"),
        use_session_dirs=False
    )

    # Step 6: Run the actual document ingestion and FAISS indexing workflow.
    ingestor.build_retriever(
        uploaded_files=[uploaded_file],
        chunk_size=100,
        chunk_overlap=10,
        k=3,
        search_type="similarity"
    )

    # Step 7: Prepare the query rewriting prompt.
    contextualize_prompt = ChatPromptTemplate.from_messages([
        ("human", "{input}")
    ])

    # Step 8: Rewrite the user's question using the shared fake LLM.
    standalone_question = rewrite_question(
        llm=fake_llm,
        contextualize_prompt=contextualize_prompt,
        user_input="How does it work?",
        chat_history=[]
    )

    assert standalone_question == "What is FAISS and how is it used?"

    # Step 9: Load the saved FAISS index using the actual retriever module.
    retriever, embeddings = load_faiss_retriever(
        index_path=str(tmp_path / "faiss_index"),
        k=3,
        search_type="similarity"
    )

    assert retriever is not None
    assert embeddings is not None

    # Step 10: Retrieve candidate documents from the real FAISS index.
    candidate_documents = retriever.invoke(standalone_question)

    assert candidate_documents

    # Step 11: Rerank the retrieved documents using the fake Cross-Encoder.
    ranked_documents = rerank_documents(
        standalone_question, candidate_documents, top_n=2
    )

    assert ranked_documents
    assert len(ranked_documents) <= 2
    assert "FAISS" in ranked_documents[0].page_content

    # Step 12: Build security-protected context from ranked documents.
    safe_context = build_safe_context(
        documents=ranked_documents,
        scope_instruction="Answer using the supplied documents."
    )

    assert "SECURITY INSTRUCTIONS:" in safe_context
    assert "BEGIN UNTRUSTED RETRIEVED DOCUMENTS:" in safe_context
    assert "FAISS" in safe_context

    # Step 13: Prepare the QA prompt using the actual prompt builder.
    qa_prompt = ChatPromptTemplate.from_messages([
        ("system", "{context}\n{scope_instruction}"),
        ("human", "{input}")
    ])

    prepared_prompt = build_qa_prompt(
        qa_prompt=qa_prompt,
        safe_context=safe_context,
        user_input="How does FAISS work?",
        chat_history=[],
        scope_instruction="Answer using the supplied documents."
    )

    # Step 14: Verify that the final prompt contains the expected content.
    prompt_text = prepared_prompt.to_string()

    assert "FAISS" in prompt_text
    assert "SECURITY INSTRUCTIONS:" in prompt_text


# =============================================================================
# WORKFLOW:
# 1. Initialize shared fake dependencies.
# 2. Replace external model loaders and Cross-Encoder.
# 3. Upload a TXT document through ChatIngestor.
# 4. Create a real FAISS index.
# 5. Rewrite the user's question using FakeLLM.
# 6. Load the saved index through load_faiss_retriever().
# 7. Retrieve candidate documents from FAISS.
# 8. Rerank documents using FakeReranker.
# 9. Build security-protected context.
# 10. Prepare the QA prompt.
# 11. Verify the final prepared prompt.
#
# FLOWCHART:
#
#       Shared Fake Dependencies
#                 |
#                 v
#          Uploaded TXT
#                 |
#                 v
#           ChatIngestor
#                 |
#                 v
#            FAISS Index
#                 |
#                 v
#           Query Rewriter
#                 |
#                 v
#          FAISS Retriever
#                 |
#                 v
#             Reranker
#                 |
#                 v
#           Safe Context
#                 |
#                 v
#           Prompt Builder
#                 |
#                 v
#         Prepared QA Prompt
# =============================================================================
