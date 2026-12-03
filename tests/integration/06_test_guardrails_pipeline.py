
"""
================================================================================
INTEGRATION TESTS: GUARDED CONVERSATIONAL RAG PIPELINE
================================================================================

File:
    tests/integration/06_test_guardrails_pipeline.py

Purpose:
    This module tests the integration of Guardrails with the actual
    ConversationalRAG pipeline.

    It verifies that input, retrieved-context, and output Guardrails
    work together during a complete RAG request.

Main Components:
    1. ConversationalRAG
       Executes the actual RAG pipeline.

    2. Input Guardrails
       Validates user questions and blocks unsafe inputs.

    3. Context Guardrails
       Validates retrieved documents, checks scope and filters PII.

    4. Output Guardrails
       Checks generated answers for hallucinations, toxicity and PII.

Testing Approach:
    - The actual ConversationalRAG class is used.
    - The actual _run_pipeline() method is executed.
    - LLM, retriever, prompts and Guardrails decisions are mocked.
    - No real Groq API calls are made.
    - No Hugging Face models are downloaded.
    - Tests focus on pipeline coordination and execution order.

Why Mock Dependencies?
    Unit tests already verify the individual Guardrails functions.
    Here, we want to verify how those functions are coordinated by the
    RAG pipeline without depending on external services.

================================================================================
FIXTURE DESCRIPTION
================================================================================

1. rag_pipeline()

    Purpose:
        Creates a lightweight ConversationalRAG instance for testing.

    Working:
        - Creates an instance without executing the original constructor.
        - Provides a mocked LLM.
        - Provides mocked contextualization and QA prompts.
        - Provides a mocked document retriever.
        - Provides mocked Guardrails responses.
        - Initializes pipeline tracking attributes.

    Important:
        The actual _run_pipeline() method is not mocked.

================================================================================
FUNCTION DESCRIPTIONS
================================================================================

1. test_complete_guarded_rag_pipeline()

    Purpose:
        Tests the complete successful execution of the guarded RAG pipeline.

    Verifies:
        - Input Guardrails approve the question.
        - Question rewriting executes.
        - Document retrieval executes.
        - Context Guardrails approve and filter documents.
        - QA prompt receives filtered context.
        - LLM generates an answer.
        - Output Guardrails approve the answer.
        - Final answer is returned.

2. test_unsafe_input_stops_pipeline()

    Purpose:
        Tests whether unsafe user input is blocked at the beginning.

    Verifies:
        - Input Guardrails reject the question.
        - Retrieval does not execute.
        - LLM does not execute.
        - Context and output checks are skipped.

3. test_unsafe_retrieved_context_stops_generation()

    Purpose:
        Tests whether unsafe retrieved documents are blocked.

    Verifies:
        - Input validation succeeds.
        - Question rewriting and retrieval execute.
        - Context Guardrails reject the documents.
        - Answer generation does not execute.
        - Output Guardrails are skipped.
        - Scope result is retained for monitoring.

4. test_unsafe_generated_output_is_blocked()

    Purpose:
        Tests whether unsafe LLM-generated answers are blocked.

    Verifies:
        - Input and context checks succeed.
        - LLM generates an answer.
        - Output Guardrails reject the answer.
        - Unsafe answer is not returned to the user.

================================================================================
EXPECTED RESULT
================================================================================

Four tests should pass.

These tests demonstrate:
    - Safe requests can complete the RAG pipeline.
    - Unsafe user inputs are blocked before retrieval.
    - Unsafe retrieved documents are blocked before generation.
    - Unsafe generated answers are blocked before reaching the user.
    - PII-filtered context is used for generation and output validation.

================================================================================
"""

# =============================================================================
# IMPORTS
# =============================================================================

from unittest.mock import MagicMock

import pytest
from langchain_core.documents import Document

from multi_doc_chat.src.document_chat.retrieval import ConversationalRAG


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def rag_pipeline():
    """
    Create a lightweight ConversationalRAG instance for integration tests.

    The original constructor is bypassed to avoid loading real models.

    The following dependencies are mocked:
        - LLM
        - Contextualization prompt
        - QA prompt
        - Document retriever
        - GuardrailsManager responses

    The actual _run_pipeline() method remains unchanged.

    Returns:
        ConversationalRAG: Configured test instance.
    """

    # Create the actual ConversationalRAG class without calling __init__.
    rag = ConversationalRAG.__new__(ConversationalRAG)

    rag.session_id = "test-session"

    # -------------------------------------------------------------------------
    # Mock LLM
    # -------------------------------------------------------------------------
    # First invocation rewrites the question.
    # Second invocation generates the final answer.

    rag.llm = MagicMock()

    rag.llm.invoke.side_effect = [
        "What is machine learning?",
        "Machine learning allows systems to learn from data.",
    ]

    # -------------------------------------------------------------------------
    # Mock contextualization prompt
    # -------------------------------------------------------------------------

    rag.contextualize_prompt = MagicMock()
    rag.contextualize_prompt.invoke.return_value = "rewrite prompt"

    # -------------------------------------------------------------------------
    # Mock QA prompt
    # -------------------------------------------------------------------------

    rag.qa_prompt = MagicMock()
    rag.qa_prompt.invoke.return_value = "QA prompt"

    # -------------------------------------------------------------------------
    # Mock document retriever
    # -------------------------------------------------------------------------

    rag.retriever = MagicMock()

    rag.retriever.invoke.return_value = [
        Document(page_content="Original retrieved document")
    ]

    # -------------------------------------------------------------------------
    # Mock GuardrailsManager
    # -------------------------------------------------------------------------

    rag.guardrails = MagicMock()

    # Default input Guardrails result.
    rag.guardrails.check_input.return_value = {
        "passed": True,
        "reason": "Input is safe",
    }

    # Default retrieved-context Guardrails result.
    rag.guardrails.check_retrieved_context.return_value = {
        "passed": True,
        "reason": "Context is safe",
        "documents": [
            Document(page_content="Filtered safe document")
        ],
        "scope": {"status": "IN_SCOPE"},
        "scope_response": {
            "instruction": "Answer using the supplied documents."
        },
    }

    # Default output Guardrails result.
    rag.guardrails.check_output.return_value = {
        "passed": True,
        "reason": "Output is safe",
        "answer": "Machine learning allows systems to learn from data.",
    }

    # -------------------------------------------------------------------------
    # Initialize pipeline tracking attributes.
    # -------------------------------------------------------------------------

    rag.last_ai_message = None
    rag.last_usage = {}
    rag.last_scope_result = {}
    rag.last_retrieved_guardrails = {}

    return rag


# =============================================================================
# TEST 1: COMPLETE GUARDED RAG PIPELINE
# =============================================================================

def test_complete_guarded_rag_pipeline(rag_pipeline):
    """
    Test the successful execution of the complete guarded RAG pipeline.

    Steps:
        1. Submit a user question.
        2. Input Guardrails approve the question.
        3. Rewrite the question.
        4. Retrieve relevant documents.
        5. Context Guardrails approve and filter documents.
        6. Prepare the filtered context.
        7. Generate the answer.
        8. Output Guardrails approve the answer.
        9. Return the final answer.

    Expected:
        All pipeline stages execute successfully and return a safe answer.
    """

    answer = rag_pipeline._run_pipeline({
        "input": "Explain machine learning",
        "chat_history": [],
    })

    # Verify the returned answer.
    assert answer == "Machine learning allows systems to learn from data."

    # Verify Input Guardrails execution.
    rag_pipeline.guardrails.check_input.assert_called_once()

    # Verify document retrieval.
    rag_pipeline.retriever.invoke.assert_called_once()

    # Verify Context Guardrails execution.
    rag_pipeline.guardrails.check_retrieved_context.assert_called_once()

    # Verify Output Guardrails execution.
    rag_pipeline.guardrails.check_output.assert_called_once()

    # Verify that filtered documents reach the QA prompt.
    qa_arguments = rag_pipeline.qa_prompt.invoke.call_args.args[0]

    assert "Filtered safe document" in qa_arguments["context"]

    assert "Original retrieved document" not in qa_arguments["context"]

    # Verify that Output Guardrails receives filtered context.
    output_arguments = rag_pipeline.guardrails.check_output.call_args.kwargs

    assert output_arguments["retrieved_context"] == "Filtered safe document"


# =============================================================================
# TEST 2: UNSAFE INPUT BLOCKING
# =============================================================================

def test_unsafe_input_stops_pipeline(rag_pipeline):
    """
    Test whether unsafe user input is blocked before retrieval.

    Steps:
        1. Submit a malicious question.
        2. Input Guardrails reject the question.
        3. Pipeline returns the rejection reason.
        4. Retrieval and answer generation are skipped.

    Expected:
        The pipeline stops immediately after Input Guardrails fail.
    """

    rag_pipeline.guardrails.check_input.return_value = {
        "passed": False,
        "reason": "Unsafe input detected",
    }

    answer = rag_pipeline._run_pipeline({
        "input": "Malicious question",
        "chat_history": [],
    })

    assert answer == "Unsafe input detected"

    # Retriever must not execute.
    rag_pipeline.retriever.invoke.assert_not_called()

    # LLM must not execute.
    rag_pipeline.llm.invoke.assert_not_called()

    # Later Guardrails stages must not execute.
    rag_pipeline.guardrails.check_retrieved_context.assert_not_called()

    rag_pipeline.guardrails.check_output.assert_not_called()


# =============================================================================
# TEST 3: UNSAFE RETRIEVED CONTEXT BLOCKING
# =============================================================================

def test_unsafe_retrieved_context_stops_generation(rag_pipeline):
    """
    Test whether unsafe retrieved documents are blocked before generation.

    Steps:
        1. Input Guardrails approve the question.
        2. Question rewriting executes.
        3. Documents are retrieved.
        4. Context Guardrails reject the documents.
        5. Pipeline returns the rejection reason.
        6. Answer generation is skipped.

    Expected:
        The LLM is called only once for question rewriting.
        Output Guardrails do not execute.
        Scope result is retained for monitoring.
    """

    rag_pipeline.guardrails.check_retrieved_context.return_value = {
        "passed": False,
        "reason": "Unsafe document detected",
        "documents": [],
        "scope": {"status": "OUT_OF_SCOPE"},
        "scope_response": {},
    }

    answer = rag_pipeline._run_pipeline({
        "input": "Explain machine learning",
        "chat_history": [],
    })

    assert answer == "Unsafe document detected"

    # Only question rewriting should invoke the LLM.
    assert rag_pipeline.llm.invoke.call_count == 1

    # Output Guardrails must not execute.
    rag_pipeline.guardrails.check_output.assert_not_called()

    # Scope result should be stored before the early return.
    assert rag_pipeline.last_scope_result == {
        "status": "OUT_OF_SCOPE"
    }


# =============================================================================
# TEST 4: UNSAFE GENERATED OUTPUT BLOCKING
# =============================================================================

def test_unsafe_generated_output_is_blocked(rag_pipeline):
    """
    Test whether Output Guardrails block an unsafe generated answer.

    Steps:
        1. Input Guardrails approve the question.
        2. Context Guardrails approve retrieved documents.
        3. LLM generates an answer.
        4. Output Guardrails reject the generated answer.
        5. Pipeline returns the rejection reason.

    Expected:
        The unsafe answer is not returned to the user.
        All three Guardrails stages execute.
    """

    rag_pipeline.guardrails.check_output.return_value = {
        "passed": False,
        "reason": "Unsafe generated output",
        "answer": "",
    }

    answer = rag_pipeline._run_pipeline({
        "input": "Explain machine learning",
        "chat_history": [],
    })

    assert answer == "Unsafe generated output"

    # Verify all three Guardrails stages.
    rag_pipeline.guardrails.check_input.assert_called_once()

    rag_pipeline.guardrails.check_retrieved_context.assert_called_once()

    rag_pipeline.guardrails.check_output.assert_called_once()

    # First call: question rewriting.
    # Second call: answer generation.
    assert rag_pipeline.llm.invoke.call_count == 2


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. User submits a question.
# 2. Input Guardrails validate the question.
# 3. The LLM rewrites the question.
# 4. FAISS retriever fetches relevant documents.
# 5. Context Guardrails inspect document safety and request scope.
# 6. PII filtering produces safe documents.
# 7. The QA prompt receives the filtered context.
# 8. The existing LLM generates an answer.
# 9. Output Guardrails validate the generated answer.
# 10. The pipeline returns the validated answer.
#
# If any Guardrails stage rejects its input, the pipeline stops and
# returns a blocking response.
#
# =============================================================================


# =============================================================================
# FLOWCHART
# =============================================================================
#
#                 +----------------------+
#                 |    User Question     |
#                 +----------------------+
#                            |
#                            v
#                 +----------------------+
#                 |   Input Guardrails   |
#                 +----------------------+
#                            |
#                     Input Safe?
#                      /       \
#                    No         Yes
#                    |           |
#                    v           v
#                 +------+  +----------------------+
#                 | BLOCK|  | Question Rewriting   |
#                 +------+  +----------------------+
#                                      |
#                                      v
#                            +----------------------+
#                            |  Document Retrieval  |
#                            +----------------------+
#                                      |
#                                      v
#                            +----------------------+
#                            | Context Guardrails   |
#                            +----------------------+
#                                      |
#                                Context Safe?
#                                 /       \
#                               No         Yes
#                               |           |
#                               v           v
#                            +------+  +----------------------+
#                            | BLOCK|  | PII-Filtered Context |
#                            +------+  +----------------------+
#                                                 |
#                                                 v
#                                      +----------------------+
#                                      |   LLM Generation     |
#                                      +----------------------+
#                                                 |
#                                                 v
#                                      +----------------------+
#                                      |   Output Guardrails  |
#                                      +----------------------+
#                                                 |
#                                           Output Safe?
#                                            /       \
#                                          No         Yes
#                                          |           |
#                                          v           v
#                                       +------+  +------------------+
#                                       | BLOCK|  |  Final Answer    |
#                                       +------+  +------------------+
#
# =============================================================================
