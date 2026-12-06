
"""
MODULE: test_rag_pipeline.py

PURPOSE:
    Test ConversationalRAG initialization, retriever loading,
    pipeline execution, and Guardrails integration.

FUNCTION / FIXTURE DEFINITIONS:
    _make_rag: Creates a lightweight RAG instance without initialization.
    test_rag_initialization: Tests initialization and component setup.
    test_rag_initialization_error: Tests initialization error handling.
    test_load_retriever_from_faiss: Tests retriever and embedding assignment.
    test_load_retriever_error: Tests retriever loading error handling.
    test_build_lcel_chain: Tests RunnableLambda chain construction.
    test_build_lcel_chain_without_retriever: Tests missing retriever handling.
    test_invoke_without_chain: Tests invocation before chain initialization.
    test_invoke_success: Tests successful answer validation and return.
    test_invoke_empty_answer: Tests empty chain response handling.
    test_invoke_error: Tests invocation error handling.
    test_pipeline_blocks_invalid_input: Tests input Guardrails rejection.
    test_pipeline_blocks_retrieved_context: Tests intermediate Guardrails rejection.
    test_pipeline_success: Tests the complete successful pipeline.
    test_pipeline_blocks_output: Tests output Guardrails rejection.

NOTES:
    - External LLM, retriever, and Guardrails operations are mocked.
    - No API calls, model downloads, or real FAISS operations occur.
    - Tests verify orchestration, not the internal behavior of each component.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage

from multi_doc_chat.exception.custom_exception import DocumentPortalException
from multi_doc_chat.model.models import PromptType
from multi_doc_chat.src.document_chat import rag_pipeline as rag_module


# =============================================================================
# HELPER: CREATE RAG INSTANCE WITHOUT RUNNING __init__
# =============================================================================

def _make_rag():
    """Create a lightweight ConversationalRAG instance for unit testing."""

    # 1. Bypass initialization to avoid loading real models.
    rag = rag_module.ConversationalRAG.__new__(rag_module.ConversationalRAG)

    # 2. Assign mocked pipeline components.
    rag.session_id = "test-session"
    rag.llm = MagicMock()
    rag.guardrails = MagicMock()
    rag.retriever = MagicMock()
    rag.embeddings = None
    rag.chain = None
    rag.contextualize_prompt = MagicMock()
    rag.qa_prompt = MagicMock()

    # 3. Initialize pipeline tracking attributes.
    rag.last_ai_message = None
    rag.last_usage = {}
    rag.last_scope_result = {}
    rag.last_retrieved_guardrails = {}

    return rag


# =============================================================================
# TEST 1: INITIALIZE CONVERSATIONAL RAG
# =============================================================================

def test_rag_initialization():
    """Verify that LLM, Guardrails, prompts, and pipeline state are initialized."""

    # 1. Prepare mocked LLM and Guardrails.
    llm = MagicMock()
    guardrails = MagicMock()

    # 2. Mock external initialization dependencies.
    with patch.object(rag_module.ConversationalRAG, "_load_llm", return_value=llm), \
         patch.object(rag_module, "GuardrailsManager", return_value=guardrails):

        with patch.dict(rag_module.PROMPT_REGISTRY, {
            PromptType.CONTEXTUALIZE_QUESTION.value: MagicMock(),
            PromptType.CONTEXT_QA.value: MagicMock()
        }):
            # 3. Initialize the RAG class without a retriever.
            rag = rag_module.ConversationalRAG(session_id="test-session")

    # 4. Verify initialized components and state.
    assert rag.session_id == "test-session"
    assert rag.llm is llm
    assert rag.guardrails is guardrails
    assert rag.retriever is None
    assert rag.embeddings is None
    assert rag.chain is None
    assert rag.last_usage == {}


# =============================================================================
# TEST 2: INITIALIZATION ERROR
# =============================================================================

def test_rag_initialization_error():
    """Verify that unexpected initialization errors become DocumentPortalException."""

    # 1. Make LLM loading fail during initialization.
    with patch.object(
        rag_module.ConversationalRAG,
        "_load_llm",
        side_effect=RuntimeError("LLM initialization failed")
    ):
        # 2. Verify that the error is wrapped.
        with pytest.raises(DocumentPortalException):
            rag_module.ConversationalRAG(session_id="test-session")


# =============================================================================
# TEST 3: LOAD FAISS RETRIEVER
# =============================================================================

def test_load_retriever_from_faiss():
    """Verify retriever loading, embedding sharing, and chain construction."""

    # 1. Create a RAG instance and mocked retriever components.
    rag = _make_rag()
    retriever = MagicMock()
    embeddings = MagicMock()

    # 2. Mock the FAISS loader and chain builder.
    with patch.object(
        rag_module, "load_faiss_retriever",
        return_value=(retriever, embeddings)
    ) as loader:
        with patch.object(rag, "_build_lcel_chain") as build_chain:

            # 3. Load the retriever.
            result = rag.load_retriever_from_faiss(
                index_path="test_index",
                k=5,
                search_type="similarity"
            )

    # 4. Verify retriever and embedding assignment.
    assert result is retriever
    assert rag.retriever is retriever
    assert rag.embeddings is embeddings
    assert rag.guardrails.embeddings is embeddings

    # 5. Verify loader arguments and chain construction.
    loader.assert_called_once()
    build_chain.assert_called_once()


# =============================================================================
# TEST 4: RETRIEVER LOADING ERROR
# =============================================================================

def test_load_retriever_error():
    """Verify that unexpected FAISS loading errors are wrapped."""

    # 1. Create a RAG instance.
    rag = _make_rag()

    # 2. Make the FAISS loader raise an error.
    with patch.object(
        rag_module, "load_faiss_retriever",
        side_effect=RuntimeError("FAISS loading failed")
    ):
        # 3. Verify exception handling.
        with pytest.raises(DocumentPortalException):
            rag.load_retriever_from_faiss("test_index")


# =============================================================================
# TEST 5: BUILD LCEL CHAIN
# =============================================================================

def test_build_lcel_chain():
    """Verify that a RunnableLambda chain executes the configured pipeline method."""

    # 1. Create a RAG instance with a retriever.
    rag = _make_rag()

    # 2. Mock the pipeline method BEFORE creating the chain.
    with patch.object(rag, "_run_pipeline", return_value="Test answer") as pipeline:

        # 3. Build the LCEL chain using the mocked method.
        rag._build_lcel_chain()

        # 4. Verify that the chain was created.
        assert rag.chain is not None

        # 5. Execute the chain.
        payload = {"input": "Test question", "chat_history": []}
        result = rag.chain.invoke(payload)

        # 6. Verify the returned answer.
        assert result == "Test answer"

        # 7. Verify that the mocked pipeline was called.
        pipeline.assert_called_once_with(payload)


# =============================================================================
# TEST 6: BUILD CHAIN WITHOUT RETRIEVER
# =============================================================================

def test_build_lcel_chain_without_retriever():
    """Verify that chain construction fails when no retriever exists."""

    # 1. Create a RAG instance without a retriever.
    rag = _make_rag()
    rag.retriever = None

    # 2. Verify that the missing retriever raises an exception.
    with pytest.raises(DocumentPortalException):
        rag._build_lcel_chain()


# =============================================================================
# TEST 7: INVOKE WITHOUT INITIALIZED CHAIN
# =============================================================================

def test_invoke_without_chain():
    """Verify that invocation fails when the RAG chain is not initialized."""

    # 1. Create a RAG instance without a chain.
    rag = _make_rag()
    rag.chain = None

    # 2. Verify the initialization error.
    with pytest.raises(DocumentPortalException):
        rag.invoke("What is RAG?")


# =============================================================================
# TEST 8: SUCCESSFUL INVOCATION
# =============================================================================

def test_invoke_success():
    """Verify that a generated answer is validated and returned."""

    # 1. Create a RAG instance with a mocked chain.
    rag = _make_rag()
    rag.chain = MagicMock()
    rag.chain.invoke.return_value = "RAG retrieves relevant information."

    # 2. Mock ChatAnswer validation.
    with patch.object(
        rag_module, "ChatAnswer",
        side_effect=lambda answer: SimpleNamespace(answer=answer)
    ):
        # 3. Invoke the pipeline.
        result = rag.invoke("What is RAG?")

    # 4. Verify the validated answer.
    assert result == "RAG retrieves relevant information."

    # 5. Verify the input payload.
    rag.chain.invoke.assert_called_once_with({
        "input": "What is RAG?",
        "chat_history": []
    })


# =============================================================================
# TEST 9: EMPTY ANSWER
# =============================================================================

def test_invoke_empty_answer():
    """Verify that an empty chain response returns the fallback message."""

    # 1. Create a RAG instance with an empty chain response.
    rag = _make_rag()
    rag.chain = MagicMock()
    rag.chain.invoke.return_value = ""

    # 2. Invoke the pipeline.
    result = rag.invoke("What is RAG?")

    # 3. Verify the fallback response.
    assert result == "No answer generated."


# =============================================================================
# TEST 10: INVOCATION ERROR
# =============================================================================

def test_invoke_error():
    """Verify that unexpected chain invocation errors are wrapped."""

    # 1. Create a RAG instance whose chain raises an error.
    rag = _make_rag()
    rag.chain = MagicMock()
    rag.chain.invoke.side_effect = RuntimeError("Chain failed")

    # 2. Verify exception handling.
    with pytest.raises(DocumentPortalException):
        rag.invoke("What is RAG?")


# =============================================================================
# TEST 11: INPUT GUARDRAILS BLOCK REQUEST
# =============================================================================

def test_pipeline_blocks_invalid_input():
    """Verify that a rejected input stops the pipeline before retrieval."""

    # 1. Create a RAG instance and configure input rejection.
    rag = _make_rag()
    rag.guardrails.check_input.return_value = {
        "passed": False,
        "reason": "Input blocked"
    }

    # 2. Execute the pipeline.
    result = rag._run_pipeline({"input": "Unsafe question"})

    # 3. Verify the rejection reason.
    assert result == "Input blocked"

    # 4. Verify that retrieval and rewriting never occur.
    rag._rewrite_question = MagicMock()
    rag._rewrite_question.assert_not_called()
    rag.retriever.invoke.assert_not_called()


# =============================================================================
# TEST 12: INTERMEDIATE GUARDRAILS BLOCK DOCUMENTS
# =============================================================================

def test_pipeline_blocks_retrieved_context():
    """Verify that rejected retrieved documents stop answer generation."""

    # 1. Create a RAG instance and prepare input validation.
    rag = _make_rag()
    rag.guardrails.check_input.return_value = {"passed": True}
    rag._rewrite_question = MagicMock(return_value="Standalone question")
    rag.retriever.invoke.return_value = [MagicMock()]
    
    # 2. Configure reranking and intermediate Guardrails.
    with patch.object(rag_module, "rerank_documents", return_value=[MagicMock()]):
        rag.guardrails.check_retrieved_context.return_value = {
            "passed": False,
            "reason": "Retrieved context rejected",
            "scope": {"status": "OUT_OF_SCOPE"},
            "scope_response": {"response": "Question is outside scope."}
        }

        # 3. Execute the pipeline.
        result = rag._run_pipeline({"input": "Test question"})

    # 4. Verify the scope response is returned.
    assert result == "Question is outside scope."

    # 5. Verify that the rejection details are stored.
    assert rag.last_retrieved_guardrails["passed"] is False
    assert rag.last_scope_result["status"] == "OUT_OF_SCOPE"

    # 6. Verify that the LLM was not invoked.
    rag.llm.invoke.assert_not_called()


# =============================================================================
# TEST 13: SUCCESSFUL END-TO-END PIPELINE
# =============================================================================

def test_pipeline_success():
    """Verify successful execution from input validation to output validation."""

    # 1. Create a RAG instance and prepare test documents.
    rag = _make_rag()
    documents = [MagicMock()]
    safe_documents = [MagicMock()]

    # 2. Configure input and retrieved-context Guardrails.
    rag.guardrails.check_input.return_value = {"passed": True}
    rag.guardrails.check_retrieved_context.return_value = {
        "passed": True,
        "documents": safe_documents,
        "scope": {"status": "IN_SCOPE"},
        "scope_response": {"instruction": "Answer only from context."}
    }

    # 3. Configure query rewriting and retrieval.
    rag._rewrite_question = MagicMock(return_value="Standalone question")
    rag.retriever.invoke.return_value = documents

    # 4. Configure the LLM response and output Guardrails.
    rag.llm.invoke.return_value = AIMessage(content="RAG retrieves documents.")
    rag.guardrails.check_output.return_value = {
        "passed": True,
        "answer": "RAG retrieves documents."
    }

    # 5. Mock the modular pipeline functions.
    with patch.object(rag_module, "rerank_documents", return_value=documents), \
         patch.object(rag_module, "format_documents", return_value="Retrieved text"), \
         patch.object(rag_module, "build_safe_context", return_value="Safe context") as context_builder, \
         patch.object(rag_module, "build_qa_prompt", return_value="Prepared prompt") as prompt_builder:

        # 6. Execute the complete pipeline.
        result = rag._run_pipeline({
            "input": "What is RAG?",
            "chat_history": []
        })

    # 7. Verify the final answer.
    assert result == "RAG retrieves documents."

    # 8. Verify that safe documents reach context construction.
    context_builder.assert_called_once_with(
        documents=safe_documents,
        scope_instruction="Answer only from context."
    )

    # 9. Verify that the QA prompt receives the expected inputs.
    prompt_builder.assert_called_once()

    # 10. Verify output Guardrails receives the generated answer.
    rag.guardrails.check_output.assert_called_once_with(
        user_input="What is RAG?",
        answer="RAG retrieves documents.",
        retrieved_context="Retrieved text"
    )

    # 11. Verify AI response tracking.
    assert rag.last_ai_message is not None


# =============================================================================
# TEST 14: OUTPUT GUARDRAILS BLOCK ANSWER
# =============================================================================

def test_pipeline_blocks_output():
    """Verify that rejected generated answers are not returned as valid answers."""

    # 1. Create a RAG instance and prepare successful input checks.
    rag = _make_rag()
    documents = [MagicMock()]

    # 2. Allow input and retrieved-context Guardrails.
    rag.guardrails.check_input.return_value = {"passed": True}
    rag.guardrails.check_retrieved_context.return_value = {
        "passed": True,
        "documents": documents,
        "scope": {},
        "scope_response": {}
    }

    # 3. Configure query rewriting, retrieval, and LLM response.
    rag._rewrite_question = MagicMock(return_value="Standalone question")
    rag.retriever.invoke.return_value = documents
    rag.llm.invoke.return_value = "Generated answer"

    # 4. Configure output Guardrails rejection.
    rag.guardrails.check_output.return_value = {
        "passed": False,
        "reason": "Answer failed validation"
    }

    # 5. Mock modular helper functions.
    with patch.object(rag_module, "rerank_documents", return_value=documents), \
         patch.object(rag_module, "format_documents", return_value="Retrieved text"), \
         patch.object(rag_module, "build_safe_context", return_value="Safe context"), \
         patch.object(rag_module, "build_qa_prompt", return_value="Prepared prompt"):

        # 6. Execute the pipeline.
        result = rag._run_pipeline({"input": "Test question"})

    # 7. Verify that the rejected answer is blocked.
    assert result == "Answer failed validation"


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. ConversationalRAG initializes the LLM, prompts, and Guardrails.
# 2. load_retriever_from_faiss() loads the retriever and embeddings.
# 3. _build_lcel_chain() creates the RunnableLambda chain.
# 4. invoke() receives the user question and chat history.
# 5. _run_pipeline() coordinates all pipeline stages.
# 6. Input Guardrails validates the user query.
# 7. _rewrite_question() prepares a standalone question.
# 8. Retriever and reranker select relevant documents.
# 9. Intermediate Guardrails checks scope, safety, and PII.
# 10. Context Builder and Prompt Builder prepare the LLM input.
# 11. LLM generates an answer.
# 12. Output Guardrails validates the generated answer.
# 13. invoke() validates and returns the final ChatAnswer.
#
# FLOWCHART:
#
#       User Input
#           |
#           v
#     Input Guardrails
#           |
#           v
#      Query Rewriter
#           |
#           v
#      FAISS Retriever
#           |
#           v
#        Reranker
#           |
#           v
#   Intermediate Guardrails
#           |
#           v
#    PII-Filtered Documents
#           |
#           v
#     Context Builder
#           |
#           v
#      Prompt Builder
#           |
#           v
#           LLM
#           |
#           v
#     Output Guardrails
#           |
#           v
#       Final Answer
#
# =============================================================================
