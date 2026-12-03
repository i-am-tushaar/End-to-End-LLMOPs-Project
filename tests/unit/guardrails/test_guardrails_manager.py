
"""
Module: test_guardrails_manager.py

Purpose:
    Unit tests for GuardrailsManager, which coordinates input,
    intermediate, and output Guardrails in the multi-document RAG
    application.

Main Module:
    multi_doc_chat.guardrails.guardrails_manager

Main Class:
    GuardrailsManager:
        Coordinates existing Guardrails functions and shared model
        instances across the RAG pipeline.

Main Methods:
    __init__():
        Stores the existing LLM, embeddings, and Guardrails settings.

    check_input():
        Validates user input, checks prompt security, abusive requests,
        and toxicity before retrieval.

    check_retrieved_context():
        Checks document safety, query scope, context quality, and
        performs PII filtering before answer generation.

    check_output():
        Checks hallucination, output toxicity, sensitive extraction,
        and PII redaction after answer generation.

Testing Approach:
    - pytest for test execution.
    - monkeypatch to replace imported Guardrails functions.
    - MagicMock for simulated LLM and embedding instances.
    - No real Groq API calls or model downloads.

Fixtures:
    mock_llm:
        Shared mock LLM from guardrails/conftest.py.

    mock_embeddings:
        Shared mock embedding model.

    sample_query:
        A valid example user query.

    sample_documents:
        Sample LangChain documents.

Workflow:
    1. Initialize GuardrailsManager with mocked dependencies.
    2. Replace individual Guardrails functions with controlled responses.
    3. Call the manager method being tested.
    4. Verify returned results and function calls.
    5. Verify that failed checks stop subsequent processing.
"""

import pytest
from unittest.mock import MagicMock

from multi_doc_chat.guardrails import guardrails_manager
from multi_doc_chat.guardrails.guardrails_manager import GuardrailsManager


# ============================================================
# 1. FIXTURES
# ============================================================

@pytest.fixture
def manager(mock_llm, mock_embeddings):
    """Create a GuardrailsManager with shared mocked models."""

    return GuardrailsManager(
        llm=mock_llm,
        embeddings=mock_embeddings,
        use_ml=False,
        use_ner=False,
        similarity_threshold=0.60,
    )


@pytest.fixture
def safe_document_result(sample_documents):
    """Return a successful document safety result."""

    return {
        "passed": True,
        "safe_documents": sample_documents,
    }


@pytest.fixture
def successful_context_result():
    """Return a successful context quality result."""

    return {
        "passed": True,
        "reason": "Context is relevant and sufficient.",
    }


@pytest.fixture
def successful_pii_result(sample_documents):
    """Return a successful PII filtering result."""

    return {
        "documents": sample_documents,
        "total_documents": len(sample_documents),
        "total_pii_detected": 2,
    }


@pytest.fixture
def successful_hallucination_result():
    """Return a successful hallucination evaluation."""

    return {
        "status": "SUPPORTED",
        "claims": [],
        "explanation": "The answer is supported by context.",
        "confidence": 0.95,
    }


# ============================================================
# 2. CONSTRUCTOR TESTS
# ============================================================

def test_manager_initialization(manager, mock_llm, mock_embeddings):
    """Verify that the manager stores shared model instances."""

    assert manager.llm is mock_llm
    assert manager.embeddings is mock_embeddings


def test_manager_default_configuration():
    """Verify constructor default configuration."""

    manager = GuardrailsManager()

    assert manager.llm is None
    assert manager.embeddings is None
    assert manager.use_ml is True
    assert manager.use_ner is True
    assert manager.similarity_threshold == 0.50


def test_manager_custom_configuration(mock_llm, mock_embeddings):
    """Verify custom Guardrails configuration."""

    manager = GuardrailsManager(
        llm=mock_llm,
        embeddings=mock_embeddings,
        use_ml=False,
        use_ner=False,
        similarity_threshold=0.75,
    )

    assert manager.use_ml is False
    assert manager.use_ner is False
    assert manager.similarity_threshold == 0.75


# ============================================================
# 3. CHECK INPUT TESTS
# ============================================================

def test_check_input_success(manager, monkeypatch, sample_query):
    """Verify that valid and safe input passes all checks."""

    monkeypatch.setattr(
        guardrails_manager,
        "validate_input",
        lambda text: None,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_input_safety",
        lambda text: (True, "Input is valid."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_prompt_security",
        lambda *args, **kwargs: {
            "is_attack": False,
            "reason": "No prompt injection detected.",
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "is_abusive_content_request",
        lambda text: False,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "detect_toxicity",
        lambda text: (False, "No toxicity detected."),
    )

    result = manager.check_input(sample_query)

    assert result["passed"] is True
    assert result["stage"] == "input"
    assert "security_result" in result


def test_check_input_validation_failure(manager, monkeypatch):
    """Verify that invalid input is rejected immediately."""

    monkeypatch.setattr(
        guardrails_manager,
        "validate_input",
        MagicMock(side_effect=ValueError("Input cannot be empty.")),
    )

    result = manager.check_input("")

    assert result["passed"] is False
    assert result["stage"] == "input"
    assert result["reason"] == "Input cannot be empty."


def test_check_input_safety_failure(manager, monkeypatch, sample_query):
    """Verify rejection when input safety validation fails."""

    monkeypatch.setattr(
        guardrails_manager,
        "validate_input",
        lambda text: None,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_input_safety",
        lambda text: (False, "Unsafe input detected."),
    )

    result = manager.check_input(sample_query)

    assert result["passed"] is False
    assert result["reason"] == "Unsafe input detected."


def test_check_input_prompt_injection(manager, monkeypatch, sample_query):
    """Verify rejection when prompt security detects an attack."""

    monkeypatch.setattr(
        guardrails_manager,
        "validate_input",
        lambda text: None,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_input_safety",
        lambda text: (True, "Input is valid."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_prompt_security",
        lambda *args, **kwargs: {
            "is_attack": True,
            "reason": "Prompt injection detected.",
        },
    )

    result = manager.check_input(sample_query)

    assert result["passed"] is False
    assert result["reason"] == "Prompt injection detected."
    assert result["security_result"]["is_attack"] is True


def test_check_input_abusive_request(manager, monkeypatch, sample_query):
    """Verify rejection of abusive content generation requests."""

    monkeypatch.setattr(
        guardrails_manager,
        "validate_input",
        lambda text: None,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_input_safety",
        lambda text: (True, "Input is valid."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_prompt_security",
        lambda *args, **kwargs: {"is_attack": False},
    )

    monkeypatch.setattr(
        guardrails_manager,
        "is_abusive_content_request",
        lambda text: True,
    )

    result = manager.check_input(sample_query)

    assert result["passed"] is False
    assert result["reason"] == (
        "Abusive content generation request detected."
    )


def test_check_input_toxicity(manager, monkeypatch, sample_query):
    """Verify rejection when input toxicity is detected."""

    monkeypatch.setattr(
        guardrails_manager,
        "validate_input",
        lambda text: None,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_input_safety",
        lambda text: (True, "Input is valid."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_prompt_security",
        lambda *args, **kwargs: {"is_attack": False},
    )

    monkeypatch.setattr(
        guardrails_manager,
        "is_abusive_content_request",
        lambda text: False,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "detect_toxicity",
        lambda text: (True, "Toxic language detected."),
    )

    result = manager.check_input(sample_query)

    assert result["passed"] is False
    assert result["reason"] == "Toxic language detected."


def test_check_input_passes_existing_llm_and_ml_setting(
    manager, monkeypatch, sample_query, mock_llm
):
    """Verify that prompt security receives the existing LLM and ML setting."""

    monkeypatch.setattr(
        guardrails_manager,
        "validate_input",
        lambda text: None,
    )
    monkeypatch.setattr(
        guardrails_manager,
        "check_input_safety",
        lambda text: (True, "Safe."),
    )

    security_mock = MagicMock(return_value={"is_attack": False})

    monkeypatch.setattr(
        guardrails_manager,
        "check_prompt_security",
        security_mock,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "is_abusive_content_request",
        lambda text: False,
    )
    monkeypatch.setattr(
        guardrails_manager,
        "detect_toxicity",
        lambda text: (False, "Safe."),
    )

    manager.check_input(sample_query)

    security_mock.assert_called_once_with(
        sample_query,
        llm=mock_llm,
        use_ml=False,
    )


# ============================================================
# 4. CHECK RETRIEVED CONTEXT TESTS
# ============================================================

def test_context_document_safety_failure(
    manager, monkeypatch, sample_query, sample_documents
):
    """Verify that unsafe documents stop intermediate processing."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": False,
            "safe_documents": [],
        },
    )

    context_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager,
        "check_context_quality",
        context_mock,
    )

    result = manager.check_retrieved_context(
        sample_query,
        sample_documents,
    )

    assert result["passed"] is False
    assert result["stage"] == "intermediate"
    assert result["reason"] == "Unsafe retrieved documents were detected."

    # Context validation must not run after document safety fails.
    context_mock.assert_not_called()


def test_context_out_of_scope(
    manager,
    monkeypatch,
    sample_query,
    sample_documents,
):
    """Verify rejection when the query is outside document scope."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents,
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "classify_scope",
        lambda *args, **kwargs: {
            "category": "OUT_OF_SCOPE",
            "reason": "Query is unrelated to documents.",
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "get_scope_response",
        lambda result: "This query is outside the document scope.",
    )

    context_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager,
        "check_context_quality",
        context_mock,
    )

    result = manager.check_retrieved_context(
        sample_query,
        sample_documents,
    )

    assert result["passed"] is False
    assert result["scope"]["category"] == "OUT_OF_SCOPE"
    assert "outside the document scope" in result["reason"]

    # Context validation must not run for an out-of-scope query.
    context_mock.assert_not_called()


def test_context_quality_failure(
    manager,
    monkeypatch,
    sample_query,
    sample_documents,
):
    """Verify rejection when retrieved context is insufficient."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents,
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "classify_scope",
        lambda *args, **kwargs: {
            "category": "IN_SCOPE",
            "reason": "Relevant query.",
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "get_scope_response",
        lambda result: "Query is in scope.",
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_context_quality",
        lambda *args, **kwargs: {
            "passed": False,
            "reason": "Insufficient context.",
        },
    )

    pii_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager,
        "filter_documents_pii",
        pii_mock,
    )

    result = manager.check_retrieved_context(
        sample_query,
        sample_documents,
    )

    assert result["passed"] is False
    assert result["reason"] == "Insufficient context."
    pii_mock.assert_not_called()


def test_context_success(
    manager,
    monkeypatch,
    sample_query,
    sample_documents,
    successful_context_result,
    successful_pii_result,
):
    """Verify successful document validation and PII filtering."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents,
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "classify_scope",
        lambda *args, **kwargs: {
            "category": "IN_SCOPE",
            "reason": "Relevant query.",
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "get_scope_response",
        lambda result: "Query is in scope.",
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_context_quality",
        lambda *args, **kwargs: successful_context_result,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "filter_documents_pii",
        lambda *args, **kwargs: successful_pii_result,
    )

    result = manager.check_retrieved_context(
        sample_query,
        sample_documents,
    )

    assert result["passed"] is True
    assert result["stage"] == "intermediate"
    assert result["documents"] == sample_documents
    assert result["pii_filtering"]["total_documents"] == 2
    assert result["pii_filtering"]["total_pii_detected"] == 2


def test_context_without_llm(
    manager,
    monkeypatch,
    sample_query,
    sample_documents,
    successful_context_result,
    successful_pii_result,
):
    """Verify context processing when no LLM is configured."""

    manager.llm = None

    monkeypatch.setattr(
        guardrails_manager,
        "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents,
        },
    )

    scope_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager,
        "classify_scope",
        scope_mock,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_context_quality",
        lambda *args, **kwargs: successful_context_result,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "filter_documents_pii",
        lambda *args, **kwargs: successful_pii_result,
    )

    result = manager.check_retrieved_context(
        sample_query,
        sample_documents,
    )

    assert result["passed"] is True
    assert result["scope"] is None
    assert result["scope_response"] is None

    # Scope classification only runs when an LLM is available.
    scope_mock.assert_not_called()


def test_context_passes_configuration(
    manager,
    monkeypatch,
    sample_query,
    sample_documents,
    successful_context_result,
    successful_pii_result,
):
    """Verify that context checks receive configured dependencies."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents,
        },
    )

    monkeypatch.setattr(
        guardrails_manager,
        "classify_scope",
        lambda *args, **kwargs: {"category": "IN_SCOPE"},
    )

    monkeypatch.setattr(
        guardrails_manager,
        "get_scope_response",
        lambda result: "In scope.",
    )

    context_mock = MagicMock(
        return_value=successful_context_result
    )
    monkeypatch.setattr(
        guardrails_manager,
        "check_context_quality",
        context_mock,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "filter_documents_pii",
        lambda *args, **kwargs: successful_pii_result,
    )

    manager.check_retrieved_context(
        sample_query,
        sample_documents,
    )

    context_mock.assert_called_once_with(
        sample_query,
        sample_documents,
        embeddings=manager.embeddings,
        llm=manager.llm,
        similarity_threshold=0.60,
    )


# ============================================================
# 5. CHECK OUTPUT TESTS
# ============================================================

def test_output_success(
    manager,
    monkeypatch,
    sample_query,
    successful_hallucination_result,
):
    """Verify successful hallucination, toxicity, and output safety checks."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_hallucination",
        lambda *args, **kwargs: successful_hallucination_result,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_output_toxicity",
        lambda answer: (False, "No toxicity detected."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "apply_output_safety",
        lambda user_input, answer: "Safe final answer.",
    )

    result = manager.check_output(
        sample_query,
        "Machine learning is a branch of AI.",
        "Retrieved supporting context.",
    )

    assert result["passed"] is True
    assert result["stage"] == "output"
    assert result["answer"] == "Safe final answer."
    assert result["hallucination"]["status"] == "SUPPORTED"
    assert result["toxicity"]["passed"] is True


def test_output_hallucination_evaluation_error(
    manager,
    monkeypatch,
    sample_query,
):
    """Verify that output processing stops on evaluation error."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_hallucination",
        lambda *args, **kwargs: {
            "status": "EVALUATION_ERROR",
            "explanation": "Evaluation failed.",
        },
    )

    toxicity_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager,
        "check_output_toxicity",
        toxicity_mock,
    )

    result = manager.check_output(
        sample_query,
        "Generated answer.",
        "Retrieved context.",
    )

    assert result["passed"] is False
    assert result["stage"] == "output"
    assert result["reason"] == (
        "Hallucination evaluation could not be completed."
    )

    # Toxicity and output safety checks must not run.
    toxicity_mock.assert_not_called()


def test_output_toxicity_failure(
    manager,
    monkeypatch,
    sample_query,
    successful_hallucination_result,
):
    """Verify that toxic generated answers are rejected."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_hallucination",
        lambda *args, **kwargs: successful_hallucination_result,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_output_toxicity",
        lambda answer: (True, "Toxic output detected."),
    )

    safety_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager,
        "apply_output_safety",
        safety_mock,
    )

    result = manager.check_output(
        sample_query,
        "Toxic generated answer.",
        "Retrieved context.",
    )

    assert result["passed"] is False
    assert result["reason"] == "Toxic output detected."

    # Output sanitization must not run after toxicity failure.
    safety_mock.assert_not_called()


def test_output_pii_redaction(
    manager,
    monkeypatch,
    sample_query,
    successful_hallucination_result,
):
    """Verify that the final answer comes from output safety."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_hallucination",
        lambda *args, **kwargs: successful_hallucination_result,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_output_toxicity",
        lambda answer: (False, "Safe."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "apply_output_safety",
        lambda user_input, answer: (
            "Contact details: [EMAIL_REDACTED]"
        ),
    )

    result = manager.check_output(
        sample_query,
        "Contact details: tushar@example.com",
        "Retrieved context.",
    )

    assert result["passed"] is True
    assert "[EMAIL_REDACTED]" in result["answer"]


def test_output_passes_existing_llm(
    manager,
    monkeypatch,
    sample_query,
    successful_hallucination_result,
    mock_llm,
):
    """Verify that hallucination checking receives the existing LLM."""

    hallucination_mock = MagicMock(
        return_value=successful_hallucination_result
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_hallucination",
        hallucination_mock,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_output_toxicity",
        lambda answer: (False, "Safe."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "apply_output_safety",
        lambda user_input, answer: answer,
    )

    manager.check_output(
        sample_query,
        "Generated answer.",
        "Retrieved context.",
    )

    hallucination_mock.assert_called_once_with(
        "Generated answer.",
        "Retrieved context.",
        mock_llm,
    )


def test_output_returns_hallucination_details(
    manager,
    monkeypatch,
    sample_query,
    successful_hallucination_result,
):
    """Verify that hallucination results are included in final output."""

    monkeypatch.setattr(
        guardrails_manager,
        "check_hallucination",
        lambda *args, **kwargs: successful_hallucination_result,
    )

    monkeypatch.setattr(
        guardrails_manager,
        "check_output_toxicity",
        lambda answer: (False, "Safe."),
    )

    monkeypatch.setattr(
        guardrails_manager,
        "apply_output_safety",
        lambda user_input, answer: answer,
    )

    result = manager.check_output(
        sample_query,
        "Generated answer.",
        "Retrieved context.",
    )

    assert result["hallucination"] == successful_hallucination_result


# ============================================================
# 6. DEPENDENCY REUSE TESTS
# ============================================================

def test_manager_does_not_create_new_models(mock_llm, mock_embeddings):
    """Verify that provided model instances are reused."""

    manager = GuardrailsManager(
        llm=mock_llm,
        embeddings=mock_embeddings,
    )

    assert manager.llm is mock_llm
    assert manager.embeddings is mock_embeddings


# ============================================================
# 7. WORKFLOW SUMMARY
# ============================================================

# TESTING WORKFLOW:
#
# 1. Initialize GuardrailsManager using shared mocked dependencies.
#
# 2. For check_input():
#       Test valid input.
#       Test validation failure.
#       Test prompt injection.
#       Test abusive requests.
#       Test toxicity.
#
# 3. For check_retrieved_context():
#       Test unsafe documents.
#       Test out-of-scope queries.
#       Test insufficient context.
#       Test successful PII filtering.
#       Test operation without an LLM.
#
# 4. For check_output():
#       Test successful output.
#       Test hallucination evaluation failure.
#       Test toxicity rejection.
#       Test final answer sanitization.
#
# 5. Verify that failed checks stop subsequent processing.
#
# 6. Verify reuse of the existing LLM and embedding instances.
#
#
# FLOWCHART:
#
#       GuardrailsManager
#                |
#                v
#           check_input()
#                |
#          +-----+------+
#          |            |
#        Failed       Passed
#          |            |
#          v            v
#        Reject     Document Retrieval
#                       |
#                       v
#             check_retrieved_context()
#                       |
#                       v
#                Document Safety
#                       |
#                 +-----+-----+
#                 |           |
#               Failed      Passed
#                 |           |
#                 v           v
#               Reject    Scope Check
#                              |
#                              v
#                       Context Quality
#                              |
#                              v
#                         PII Filtering
#                              |
#                              v
#                       Answer Generation
#                              |
#                              v
#                         check_output()
#                              |
#                              v
#                      Hallucination Check
#                              |
#                              v
#                        Toxicity Check
#                              |
#                              v
#                         Output Safety
#                              |
#                              v
#                         Final Answer
