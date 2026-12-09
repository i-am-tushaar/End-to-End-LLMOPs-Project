
"""
MODULE: test_06_guardrails_pipeline.py

PURPOSE:
Test Guardrails integration with the actual ConversationalRAG pipeline.

MAIN COMPONENTS:
1. ConversationalRAG
2. GuardrailsManager
3. Input, intermediate, and output guardrails

TESTING APPROACH:
Use the actual RAG pipeline and GuardrailsManager.
Mock individual detector functions and external dependencies.

NOTES:
- No real API calls are made.
- Fake LLM and retriever are used.
- Individual detector behavior is covered by unit tests.

FIXTURE DESCRIPTION:
rag_pipeline: Creates ConversationalRAG with a fake LLM and retriever.

FUNCTION DESCRIPTIONS:
1. test_input_guardrails_stop_rag_pipeline:
   Verify unsafe input is blocked before retrieval.
2. test_safe_input_reaches_retrieval:
   Verify safe input proceeds to document retrieval.
3. test_unsafe_documents_stop_answer_generation:
   Verify unsafe retrieved documents are blocked.
4. test_complete_guarded_rag_pipeline:
   Verify the complete successful guarded RAG flow.
5. test_unsafe_generated_output_is_blocked:
   Verify unsupported generated answers are rejected.

EXPECTED RESULT:
All five tests should pass.
"""

# ============================================================
# 1. IMPORTS
# ============================================================

from unittest.mock import MagicMock

import pytest
from langchain_core.documents import Document

import multi_doc_chat.guardrails.guardrails_manager as guardrails_module
import multi_doc_chat.src.document_chat.rag_pipeline as rag_module

from multi_doc_chat.guardrails.guardrails_manager import GuardrailsManager
from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG


# ============================================================
# 2. FIXTURES
# ============================================================

@pytest.fixture
def rag_pipeline(monkeypatch):
    """Create the actual RAG pipeline with fake external dependencies."""

    # 1. Create a fake LLM.
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = "FAISS enables similarity search."

    # 2. Replace LLM loading to avoid external API calls.
    monkeypatch.setattr(
        ConversationalRAG,
        "_load_llm",
        lambda self: fake_llm,
    )

    # 3. Mock input guardrail detectors to allow safe input.
    monkeypatch.setattr(
        guardrails_module,
        "check_input_safety",
        lambda text: (True, "Input is safe."),
    )
    monkeypatch.setattr(
        guardrails_module,
        "check_prompt_security",
        lambda text, llm=None, use_ml=True: {
            "passed": True,
            "reason": "Safe prompt.",
        },
    )
    monkeypatch.setattr(
        guardrails_module,
        "is_abusive_content_request",
        lambda text: False,
    )
    monkeypatch.setattr(
        guardrails_module,
        "detect_toxicity",
        lambda text: (False, "No toxicity detected."),
    )

    # 4. Keep question rewriting simple.
    monkeypatch.setattr(
        ConversationalRAG,
        "_rewrite_question",
        lambda self, user_input, chat_history: user_input,
    )

    # 5. Avoid external reranker dependencies.
    monkeypatch.setattr(
        rag_module,
        "rerank_documents",
        lambda query, documents: documents,
    )

    # 6. Create a fake retriever.
    fake_retriever = MagicMock()
    fake_retriever.invoke.return_value = []

    # 7. Create the actual RAG object and GuardrailsManager.
    rag = ConversationalRAG(
        session_id="guardrails-test",
        retriever=fake_retriever,
    )

    assert isinstance(rag.guardrails, GuardrailsManager)

    return {
        "rag": rag,
        "llm": fake_llm,
        "retriever": fake_retriever,
    }


# ============================================================
# 3. TEST 1: INPUT GUARDRAILS BLOCK UNSAFE INPUT
# ============================================================

def test_input_guardrails_stop_rag_pipeline(rag_pipeline, monkeypatch):
    """Verify unsafe input is rejected before document retrieval."""

    # 1. Get the RAG components.
    rag = rag_pipeline["rag"]
    retriever = rag_pipeline["retriever"]
    llm = rag_pipeline["llm"]

    # 2. Simulate unsafe input.
    monkeypatch.setattr(
        guardrails_module,
        "check_input_safety",
        lambda text: (False, "Input contains unsafe content."),
    )

    # 3. Invoke the RAG pipeline.
    result = rag.invoke("Unsafe user input")

    # 4. Verify the input was blocked.
    assert result == "Input contains unsafe content."
    retriever.invoke.assert_not_called()
    llm.invoke.assert_not_called()


# ============================================================
# 4. TEST 2: SAFE INPUT REACHES RETRIEVAL
# ============================================================

def test_safe_input_reaches_retrieval(rag_pipeline, monkeypatch):
    """Verify safe input passes input checks and reaches retrieval."""

    # 1. Get the RAG components.
    rag = rag_pipeline["rag"]
    retriever = rag_pipeline["retriever"]

    # 2. Stop the pipeline at intermediate document safety.
    monkeypatch.setattr(
        guardrails_module,
        "check_documents_safety",
        lambda documents, llm=None, use_ml=True: {
            "passed": False,
            "safe_documents": [],
            "reason": "Test stop at document safety.",
        },
    )

    # 3. Invoke the pipeline.
    result = rag.invoke("What is FAISS?")

    # 4. Verify retrieval was reached.
    retriever.invoke.assert_called_once_with("What is FAISS?")
    assert result == "Unsafe retrieved documents were detected."


# ============================================================
# 5. TEST 3: UNSAFE DOCUMENTS BLOCK ANSWER GENERATION
# ============================================================

def test_unsafe_documents_stop_answer_generation(rag_pipeline, monkeypatch):
    """Verify unsafe retrieved documents cannot reach answer generation."""

    # 1. Get the RAG components.
    rag = rag_pipeline["rag"]
    retriever = rag_pipeline["retriever"]
    llm = rag_pipeline["llm"]

    # 2. Return a document from the retriever.
    unsafe_document = Document(
        page_content="Unsafe document content.",
        metadata={"source": "test.txt"},
    )
    retriever.invoke.return_value = [unsafe_document]

    # 3. Mark retrieved documents as unsafe.
    monkeypatch.setattr(
        guardrails_module,
        "check_documents_safety",
        lambda documents, llm=None, use_ml=True: {
            "passed": False,
            "safe_documents": [],
            "reason": "Unsafe retrieved documents were detected.",
        },
    )

    # 4. Invoke the pipeline.
    result = rag.invoke("What is in the document?")

    # 5. Verify answer generation was blocked.
    assert "Unsafe retrieved documents were detected." in result
    llm.invoke.assert_not_called()


# ============================================================
# 6. TEST 4: COMPLETE GUARDED RAG PIPELINE
# ============================================================

def test_complete_guarded_rag_pipeline(rag_pipeline, monkeypatch):
    """Verify input, intermediate, and output checks pass successfully."""

    # 1. Get the RAG components.
    rag = rag_pipeline["rag"]
    retriever = rag_pipeline["retriever"]
    llm = rag_pipeline["llm"]

    # 2. Create a safe retrieved document.
    document = Document(
        page_content="FAISS is a library for efficient similarity search.",
        metadata={"source": "faiss.txt"},
    )
    retriever.invoke.return_value = [document]

    # 3. Allow document safety checks.
    monkeypatch.setattr(
        guardrails_module,
        "check_documents_safety",
        lambda documents, llm=None, use_ml=True: {
            "passed": True,
            "safe_documents": documents,
        },
    )

    # 4. Allow scope validation.
    monkeypatch.setattr(
        guardrails_module,
        "classify_scope",
        lambda user_query, retrieved_context, llm: {
            "category": "IN_SCOPE",
        },
    )
    monkeypatch.setattr(
        guardrails_module,
        "get_scope_response",
        lambda scope_result: {"instruction": ""},
    )

    # 5. Allow context quality and PII checks.
    monkeypatch.setattr(
        guardrails_module,
        "check_context_quality",
        lambda *args, **kwargs: {
            "passed": True,
            "reason": "Context is relevant.",
        },
    )
    monkeypatch.setattr(
        guardrails_module,
        "filter_documents_pii",
        lambda documents, use_ner=True: {
            "documents": documents,
            "total_documents": len(documents),
            "total_pii_detected": 0,
        },
    )

    # 6. Mock QA prompt creation and answer generation.
    monkeypatch.setattr(
        rag_module,
        "build_qa_prompt",
        lambda *args, **kwargs: "Test QA prompt",
    )
    llm.invoke.return_value = (
        "FAISS enables efficient similarity search."
    )

    # 7. Allow hallucination, toxicity, and output safety checks.
    monkeypatch.setattr(
        guardrails_module,
        "check_hallucination",
        lambda answer, context, llm: {
            "status": "SUPPORTED",
            "reason": "Answer is supported.",
        },
    )
    monkeypatch.setattr(
        guardrails_module,
        "check_output_toxicity",
        lambda answer: (False, "No toxicity detected."),
    )
    monkeypatch.setattr(
        guardrails_module,
        "apply_output_safety",
        lambda user_input, answer: answer,
    )

    # 8. Invoke the complete pipeline.
    result = rag.invoke("What is FAISS?")

    # 9. Verify successful execution.
    retriever.invoke.assert_called_once()
    llm.invoke.assert_called_once_with("Test QA prompt")
    assert result == "FAISS enables efficient similarity search."


# ============================================================
# 7. TEST 5: UNSUPPORTED GENERATED OUTPUT IS BLOCKED
# ============================================================

def test_unsafe_generated_output_is_blocked(rag_pipeline, monkeypatch):
    """Verify unsupported generated answers are rejected by output guardrails."""

    # 1. Get the RAG components.
    rag = rag_pipeline["rag"]
    retriever = rag_pipeline["retriever"]
    llm = rag_pipeline["llm"]

    # 2. Create a safe document.
    document = Document(
        page_content="FAISS is used for similarity search.",
        metadata={"source": "faiss.txt"},
    )
    retriever.invoke.return_value = [document]

    # 3. Allow intermediate document safety.
    monkeypatch.setattr(
        guardrails_module,
        "check_documents_safety",
        lambda documents, llm=None, use_ml=True: {
            "passed": True,
            "safe_documents": documents,
        },
    )
    # 4. Allow scope validation.
    monkeypatch.setattr(
        guardrails_module,
        "classify_scope",
        lambda user_query, retrieved_context, llm: {
            "category": "IN_SCOPE",
        },
    )
    monkeypatch.setattr(
        guardrails_module,
        "get_scope_response",
        lambda scope_result: {"instruction": ""},
    )

    # 5. Allow context quality and PII checks.
    monkeypatch.setattr(
        guardrails_module,
        "check_context_quality",
        lambda *args, **kwargs: {"passed": True},
    )
    monkeypatch.setattr(
        guardrails_module,
        "filter_documents_pii",
        lambda documents, use_ner=True: {
            "documents": documents,
            "total_documents": len(documents),
            "total_pii_detected": 0,
        },
    )

    # 6. Generate an unsupported answer.
    monkeypatch.setattr(
        rag_module,
        "build_qa_prompt",
        lambda *args, **kwargs: "Test QA prompt",
    )
    llm.invoke.return_value = (
        "FAISS guarantees 100% retrieval accuracy."
    )

    # 7. Mark the generated answer as unsupported.
    monkeypatch.setattr(
        guardrails_module,
        "check_hallucination",
        lambda answer, context, llm: {
            "status": "UNSUPPORTED",
            "reason": "Answer is not supported by retrieved evidence.",
        },
    )

    # 8. These checks should not run after hallucination failure.
    toxicity_mock = MagicMock()
    output_safety_mock = MagicMock()

    monkeypatch.setattr(
        guardrails_module,
        "check_output_toxicity",
        toxicity_mock,
    )
    monkeypatch.setattr(
        guardrails_module,
        "apply_output_safety",
        output_safety_mock,
    )

    # 9. Invoke the pipeline.
    result = rag.invoke("What is FAISS?")

    # 10. Verify the unsupported answer was blocked.
    retriever.invoke.assert_called_once()
    llm.invoke.assert_called_once_with("Test QA prompt")
    assert result == (
        "The generated answer is not supported by retrieved evidence."
    )
    toxicity_mock.assert_not_called()
    output_safety_mock.assert_not_called()


# ============================================================
# WORKFLOW
# ============================================================
#
# 1. Create actual ConversationalRAG with fake dependencies.
# 2. Validate user input.
# 3. Retrieve and validate documents.
# 4. Generate an answer using the fake LLM.
# 5. Validate generated output.
# 6. Return a safe answer or block unsafe content.
#
# ============================================================
# FLOWCHART
# ============================================================
#
#       User Input
#            |
#       Input Guardrails
#            |
#       Input Safe?
#        /       \
#      No         Yes
#      |           |
#     Block     Retrieval
#                  |
#          Intermediate Checks
#                  |
#             Context Safe?
#              /       \
#            No         Yes
#            |           |
#           Block    Generate Answer
#                        |
#                  Output Guardrails
#                        |
#                   Answer Safe?
#                    /       \
#                  No         Yes
#                  |           |
#                 Block     Return Answer
#
# ============================================================
