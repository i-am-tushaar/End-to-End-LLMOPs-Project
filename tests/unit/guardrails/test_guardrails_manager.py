
"""
MODULE: test_guardrails_manager.py

PURPOSE:
    Test GuardrailsManager, which coordinates input, intermediate,
    and output Guardrails in the multi-document RAG application.

SOURCE MODULE:
    multi_doc_chat.guardrails.guardrails_manager

CLASS:
    GuardrailsManager:
        Stores shared model dependencies and coordinates Guardrails checks.

FUNCTION DEFINITIONS:
    manager:
        Creates GuardrailsManager using shared mock dependencies.
    safe_document_result:
        Provides a successful document-safety response.
    successful_context_result:
        Provides a successful context-validation response.
    successful_pii_result:
        Provides a successful PII-filtering response.
    successful_hallucination_result:
        Provides a supported hallucination-check response.

    test_manager_initialization():
        Tests initialization and dependency storage.
    test_manager_default_configuration():
        Tests default configuration values.
    test_manager_custom_configuration():
        Tests custom configuration values.
    test_check_input_success():
        Tests successful input validation.
    test_check_input_safety_failure():
        Tests rejection of unsafe input.
    test_check_input_prompt_injection():
        Tests rejection of prompt injection.
    test_check_input_abusive_request():
        Tests rejection of abusive content requests.
    test_check_input_toxicity():
        Tests rejection of toxic input.
    test_check_input_invalid_security_result():
        Tests handling of an invalid security-check response.
    test_check_input_exception():
        Tests input-check exception handling.
    test_context_document_safety_failure():
        Tests rejection of unsafe retrieved documents.
    test_context_out_of_scope():
        Tests rejection of out-of-scope queries.
    test_context_quality_failure():
        Tests rejection of insufficient context.
    test_context_success():
        Tests successful intermediate validation and PII filtering.
    test_context_without_llm():
        Tests context processing without an LLM.
    test_context_passes_dependencies():
        Tests reuse of configured LLM and embeddings.
    test_context_exception():
        Tests intermediate-check exception handling.
    test_output_success():
        Tests successful output validation.
    test_output_partial_support():
        Tests warning for partially supported answers.
    test_output_hallucination_failure():
        Tests rejection of unsupported answers.
    test_output_evaluation_error():
        Tests rejection when hallucination evaluation fails.
    test_output_unexpected_status():
        Tests handling of unexpected evaluation statuses.
    test_output_toxicity_failure():
        Tests rejection of toxic generated answers.
    test_output_safety_redaction():
        Tests final answer sanitization.
    test_output_passes_existing_llm():
        Tests reuse of the existing LLM.
    test_output_exception():
        Tests output-check exception handling.

FIXTURES:
    mock_llm, mock_embeddings, sample_query, sample_documents:
        Reused from tests/unit/guardrails/conftest.py.

NOTES:
    - External Guardrails functions are mocked using monkeypatch.
    - No real Groq API calls or model downloads are performed.
    - Tests verify early rejection when a Guardrails check fails.
    - Tests verify reuse of existing model instances.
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
    """Create a manager using shared mocked model dependencies."""

    # 1. Initialize the manager with existing mock dependencies.
    return GuardrailsManager(
        llm=mock_llm,
        embeddings=mock_embeddings,
        use_ml=False,
        use_ner=False,
        similarity_threshold=0.60
    )


@pytest.fixture
def safe_document_result(sample_documents):
    """Return a successful document-safety result."""

    # 1. Mark all sample documents as safe.
    return {"passed": True, "safe_documents": sample_documents}


@pytest.fixture
def successful_context_result():
    """Return a successful context-quality result."""

    # 1. Simulate sufficient and relevant retrieved context.
    return {"passed": True, "reason": "Context is relevant and sufficient."}


@pytest.fixture
def successful_pii_result(sample_documents):
    """Return a successful PII-filtering result."""

    # 1. Return documents after simulated PII filtering.
    return {
        "documents": sample_documents,
        "total_documents": len(sample_documents),
        "total_pii_detected": 2
    }


@pytest.fixture
def successful_hallucination_result():
    """Return a supported hallucination-evaluation result."""

    # 1. Simulate an answer supported by retrieved evidence.
    return {
        "status": "SUPPORTED",
        "claims": [],
        "explanation": "The answer is supported by context.",
        "confidence": 0.95
    }


# ============================================================
# 2. CONSTRUCTOR TESTS
# ============================================================

# Test objective: Verify that the manager stores supplied dependencies.
def test_manager_initialization(manager, mock_llm, mock_embeddings):
    """Verify that shared model instances are stored."""

    # 1. Check that the supplied dependencies are reused.
    assert manager.llm is mock_llm
    assert manager.embeddings is mock_embeddings


# Test objective: Verify default configuration.
def test_manager_default_configuration():
    """Verify the constructor's default configuration values."""

    # 1. Create a manager without supplying dependencies.
    result = GuardrailsManager()

    # 2. Verify default values.
    assert result.llm is None
    assert result.embeddings is None
    assert result.use_ml is True
    assert result.use_ner is True
    assert result.similarity_threshold == 0.50


# Test objective: Verify custom configuration.
def test_manager_custom_configuration(mock_llm, mock_embeddings):
    """Verify that custom settings are stored correctly."""

    # 1. Create a manager with custom settings.
    result = GuardrailsManager(
        llm=mock_llm,
        embeddings=mock_embeddings,
        use_ml=False,
        use_ner=False,
        similarity_threshold=0.75
    )

    # 2. Verify the custom configuration.
    assert result.use_ml is False
    assert result.use_ner is False
    assert result.similarity_threshold == 0.75


# ============================================================
# 3. CHECK INPUT TESTS
# ============================================================

# Test objective: Verify that valid input passes all checks.
def test_check_input_success(manager, monkeypatch, sample_query):
    """Verify successful input validation and security checks."""

    # 1. Simulate successful basic input safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_input_safety",
        lambda text: (True, "Input is valid.")
    )

    # 2. Simulate successful prompt-security validation.
    monkeypatch.setattr(
        guardrails_manager, "check_prompt_security",
        lambda *args, **kwargs: {
            "passed": True,
            "is_attack": False,
            "reason": "No prompt injection detected."
        }
    )

    # 3. Simulate a non-abusive request.
    monkeypatch.setattr(
        guardrails_manager, "is_abusive_content_request",
        lambda text: False
    )

    # 4. Simulate non-toxic input.
    monkeypatch.setattr(
        guardrails_manager, "detect_toxicity",
        lambda text: (False, "No toxicity detected.")
    )

    # 5. Run the manager's input-validation method.
    result = manager.check_input(sample_query)

    # 6. Verify successful validation.
    assert result["passed"] is True
    assert result["stage"] == "input"
    assert "security_result" in result


# Test objective: Verify rejection when input safety fails.
def test_check_input_safety_failure(manager, monkeypatch, sample_query):
    """Verify that unsafe input is rejected immediately."""

    # 1. Simulate failed input safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_input_safety",
        lambda text: (False, "Unsafe input detected.")
    )

    # 2. Run input validation.
    result = manager.check_input(sample_query)

    # 3. Verify rejection.
    assert result["passed"] is False
    assert result["stage"] == "input"
    assert result["reason"] == "Unsafe input detected."


# Test objective: Verify rejection of prompt injection.
def test_check_input_prompt_injection(manager, monkeypatch, sample_query):
    """Verify that prompt-security failures are rejected."""

    # 1. Allow basic input safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_input_safety",
        lambda text: (True, "Input is valid.")
    )

    # 2. Simulate a detected prompt injection attack.
    monkeypatch.setattr(
        guardrails_manager, "check_prompt_security",
        lambda *args, **kwargs: {
            "passed": False,
            "is_attack": True,
            "reason": "Prompt injection detected."
        }
    )

    # 3. Run input validation.
    result = manager.check_input(sample_query)

    # 4. Verify that the attack is rejected.
    assert result["passed"] is False
    assert result["stage"] == "input"
    assert result["reason"] == "Prompt injection detected."
    assert result["security_result"]["is_attack"] is True


# Test objective: Verify rejection of abusive content requests.
def test_check_input_abusive_request(manager, monkeypatch, sample_query):
    """Verify that abusive content-generation requests are rejected."""

    # 1. Allow basic input safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_input_safety",
        lambda text: (True, "Input is valid.")
    )

    # 2. Allow prompt-security validation.
    monkeypatch.setattr(
        guardrails_manager, "check_prompt_security",
        lambda *args, **kwargs: {"passed": True}
    )

    # 3. Simulate an abusive content-generation request.
    monkeypatch.setattr(
        guardrails_manager, "is_abusive_content_request",
        lambda text: True
    )

    # 4. Run input validation.
    result = manager.check_input(sample_query)

    # 5. Verify rejection.
    assert result["passed"] is False
    assert result["reason"] == "Abusive content generation request detected."


# Test objective: Verify rejection of toxic input.
def test_check_input_toxicity(manager, monkeypatch, sample_query):
    """Verify that toxic input is rejected."""

    # 1. Allow basic input safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_input_safety",
        lambda text: (True, "Input is valid.")
    )

    # 2. Allow prompt-security validation.
    monkeypatch.setattr(
        guardrails_manager, "check_prompt_security",
        lambda *args, **kwargs: {"passed": True}
    )

    # 3. Simulate a non-abusive request.
    monkeypatch.setattr(
        guardrails_manager, "is_abusive_content_request",
        lambda text: False
    )

    # 4. Simulate detected toxicity.
    monkeypatch.setattr(
        guardrails_manager, "detect_toxicity",
        lambda text: (True, "Toxic language detected.")
    )

    # 5. Run input validation.
    result = manager.check_input(sample_query)

    # 6. Verify rejection.
    assert result["passed"] is False
    assert result["reason"] == "Toxic language detected."


# Test objective: Verify handling of malformed security results.
def test_check_input_invalid_security_result(manager, monkeypatch, sample_query):
    """Verify that a non-dictionary security result is rejected."""

    # 1. Allow basic input safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_input_safety",
        lambda text: (True, "Input is valid.")
    )

    # 2. Return an invalid security result.
    monkeypatch.setattr(
        guardrails_manager, "check_prompt_security",
        lambda *args, **kwargs: None
    )

    # 3. Run input validation.
    result = manager.check_input(sample_query)

    # 4. Verify safe failure handling.
    assert result["passed"] is False
    assert result["stage"] == "input"
    assert "Invalid prompt security result." in result["reason"]


# Test objective: Verify exception handling in input validation.
def test_check_input_exception(manager, monkeypatch, sample_query):
    """Verify that unexpected input-check errors are handled."""

    # 1. Simulate an exception from input safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_input_safety",
        MagicMock(side_effect=RuntimeError("Input check error."))
    )

    # 2. Run input validation.
    result = manager.check_input(sample_query)

    # 3. Verify that the exception becomes a failure response.
    assert result["passed"] is False
    assert result["stage"] == "input"
    assert "Input validation failed:" in result["reason"]


# ============================================================
# 4. CHECK RETRIEVED CONTEXT TESTS
# ============================================================

# Test objective: Verify rejection of unsafe retrieved documents.
def test_context_document_safety_failure(
    manager, monkeypatch, sample_query, sample_documents
):
    """Verify that unsafe documents stop intermediate processing."""

    # 1. Simulate failed document safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": False,
            "safe_documents": []
        }
    )

    # 2. Track whether context validation is called.
    context_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager, "check_context_quality", context_mock
    )

    # 3. Run intermediate validation.
    result = manager.check_retrieved_context(sample_query, sample_documents)

    # 4. Verify document rejection.
    assert result["passed"] is False
    assert result["stage"] == "intermediate"
    assert result["reason"] == "Unsafe or unverified retrieved documents were detected."

    # 5. Verify that later checks did not run.
    context_mock.assert_not_called()


# Test objective: Verify rejection of out-of-scope queries.
def test_context_out_of_scope(
    manager, monkeypatch, sample_query, sample_documents
):
    """Verify that out-of-scope queries are rejected."""

    # 1. Allow document safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents
        }
    )

    # 2. Simulate an out-of-scope query.
    monkeypatch.setattr(
        guardrails_manager, "classify_scope",
        lambda *args, **kwargs: {
            "category": "OUT_OF_SCOPE",
            "reason": "Query is unrelated to documents."
        }
    )

    # 3. Provide the corresponding scope response.
    monkeypatch.setattr(
        guardrails_manager, "get_scope_response",
        lambda result: "This query is outside the document scope."
    )

    # 4. Track context validation.
    context_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager, "check_context_quality", context_mock
    )

    # 5. Run intermediate validation.
    result = manager.check_retrieved_context(sample_query, sample_documents)

    # 6. Verify rejection.
    assert result["passed"] is False
    assert result["stage"] == "intermediate"
    assert result["scope"]["category"] == "OUT_OF_SCOPE"
    assert result["reason"] == "The query is outside the document scope."

    # 7. Verify context validation did not run.
    context_mock.assert_not_called()


# Test objective: Verify rejection of insufficient context.
def test_context_quality_failure(
    manager, monkeypatch, sample_query, sample_documents
):
    """Verify that insufficient retrieved context is rejected."""

    # 1. Allow document safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents
        }
    )

    # 2. Simulate an in-scope query.
    monkeypatch.setattr(
        guardrails_manager, "classify_scope",
        lambda *args, **kwargs: {"category": "IN_SCOPE"}
    )

    # 3. Provide a scope response.
    monkeypatch.setattr(
        guardrails_manager, "get_scope_response",
        lambda result: "Query is in scope."
    )

    # 4. Simulate insufficient context.
    monkeypatch.setattr(
        guardrails_manager, "check_context_quality",
        lambda *args, **kwargs: {
            "passed": False,
            "reason": "Insufficient context."
        }
    )

    # 5. Track PII filtering.
    pii_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager, "filter_documents_pii", pii_mock
    )

    # 6. Run intermediate validation.
    result = manager.check_retrieved_context(sample_query, sample_documents)

    # 7. Verify rejection and skipped PII filtering.
    assert result["passed"] is False
    assert result["reason"] == "Insufficient context."
    pii_mock.assert_not_called()


# Test objective: Verify successful intermediate validation.
def test_context_success(
    manager, monkeypatch, sample_query, sample_documents,
    successful_context_result, successful_pii_result
):
    """Verify successful document, scope, context, and PII checks."""

    # 1. Allow document safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents
        }
    )

    # 2. Simulate an in-scope query.
    monkeypatch.setattr(
        guardrails_manager, "classify_scope",
        lambda *args, **kwargs: {"category": "IN_SCOPE"}
    )

    # 3. Provide the scope response.
    monkeypatch.setattr(
        guardrails_manager, "get_scope_response",
        lambda result: "Query is in scope."
    )

    # 4. Allow context-quality validation.
    monkeypatch.setattr(
        guardrails_manager, "check_context_quality",
        lambda *args, **kwargs: successful_context_result
    )

    # 5. Simulate successful PII filtering.
    monkeypatch.setattr(
        guardrails_manager, "filter_documents_pii",
        lambda *args, **kwargs: successful_pii_result
    )

    # 6. Run intermediate validation.
    result = manager.check_retrieved_context(sample_query, sample_documents)

    # 7. Verify the successful response.
    assert result["passed"] is True
    assert result["stage"] == "intermediate"
    assert result["documents"] == sample_documents
    assert result["pii_filtering"]["total_documents"] == len(sample_documents)
    assert result["pii_filtering"]["total_pii_detected"] == 2


# Test objective: Verify context processing without an LLM.
def test_context_without_llm(
    manager, monkeypatch, sample_query, sample_documents,
    successful_context_result, successful_pii_result
):
    """Verify that scope classification is skipped without an LLM."""

    # 1. Remove the manager's LLM dependency.
    manager.llm = None

    # 2. Allow document safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents
        }
    )

    # 3. Track scope classification.
    scope_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager, "classify_scope", scope_mock
    )

    # 4. Allow context-quality validation.
    monkeypatch.setattr(
        guardrails_manager, "check_context_quality",
        lambda *args, **kwargs: successful_context_result
    )

    # 5. Allow PII filtering.
    monkeypatch.setattr(
        guardrails_manager, "filter_documents_pii",
        lambda *args, **kwargs: successful_pii_result
    )

    # 6. Run intermediate validation.
    result = manager.check_retrieved_context(sample_query, sample_documents)

    # 7. Verify successful processing without scope classification.
    assert result["passed"] is True
    assert result["scope"] is None
    assert result["scope_response"] is None
    scope_mock.assert_not_called()


# Test objective: Verify that configured dependencies reach context checks.
def test_context_passes_dependencies(
    manager, monkeypatch, sample_query, sample_documents,
    successful_context_result, successful_pii_result
):
    """Verify reuse of configured LLM, embeddings, and threshold."""

    # 1. Allow document safety validation.
    monkeypatch.setattr(
        guardrails_manager, "check_documents_safety",
        lambda *args, **kwargs: {
            "passed": True,
            "safe_documents": sample_documents
        }
    )

    # 2. Simulate an in-scope query.
    monkeypatch.setattr(
        guardrails_manager, "classify_scope",
        lambda *args, **kwargs: {"category": "IN_SCOPE"}
    )
    monkeypatch.setattr(
        guardrails_manager, "get_scope_response",
        lambda result: "In scope."
    )

    # 3. Track context-quality arguments.
    context_mock = MagicMock(return_value=successful_context_result)
    monkeypatch.setattr(
        guardrails_manager, "check_context_quality", context_mock
    )

    # 4. Allow PII filtering.
    monkeypatch.setattr(
        guardrails_manager, "filter_documents_pii",
        lambda *args, **kwargs: successful_pii_result
    )

    # 5. Run intermediate validation.
    manager.check_retrieved_context(sample_query, sample_documents)

    # 6. Verify that existing dependencies are passed.
    context_mock.assert_called_once_with(
        sample_query,
        sample_documents,
        embeddings=manager.embeddings,
        llm=manager.llm,
        similarity_threshold=0.60
    )


# Test objective: Verify exception handling in intermediate validation.
def test_context_exception(manager, monkeypatch, sample_query, sample_documents):
    """Verify that unexpected intermediate-check errors are handled."""

    # 1. Simulate a document safety exception.
    monkeypatch.setattr(
        guardrails_manager, "check_documents_safety",
        MagicMock(side_effect=RuntimeError("Document check error."))
    )

    # 2. Run intermediate validation.
    result = manager.check_retrieved_context(sample_query, sample_documents)

    # 3. Verify safe failure handling.
    assert result["passed"] is False
    assert result["stage"] == "intermediate"
    assert "Context validation failed:" in result["reason"]


# ============================================================
# 5. CHECK OUTPUT TESTS
# ============================================================

# Test objective: Verify successful output validation.
def test_output_success(
    manager, monkeypatch, sample_query, successful_hallucination_result
):
    """Verify successful hallucination, toxicity, and output-safety checks."""

    # 1. Simulate a supported answer.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        lambda *args, **kwargs: successful_hallucination_result
    )

    # 2. Simulate non-toxic output.
    monkeypatch.setattr(
        guardrails_manager, "check_output_toxicity",
        lambda answer: (False, "No toxicity detected.")
    )

    # 3. Simulate output sanitization.
    monkeypatch.setattr(
        guardrails_manager, "apply_output_safety",
        lambda user_input, answer: "Safe final answer."
    )

    # 4. Run output validation.
    result = manager.check_output(
        sample_query, "Generated answer.", "Retrieved context."
    )

    # 5. Verify the final result.
    assert result["passed"] is True
    assert result["stage"] == "output"
    assert result["answer"] == "Safe final answer."
    assert result["hallucination"]["status"] == "SUPPORTED"
    assert result["toxicity"]["passed"] is True
    assert result["warning"] is None


# Test objective: Verify partial-support warning.
def test_output_partial_support(manager, monkeypatch, sample_query):
    """Verify that partially supported answers include a warning."""

    # 1. Simulate a partially supported answer.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        lambda *args, **kwargs: {"status": "PARTIALLY_SUPPORTED"}
    )

    # 2. Allow output toxicity validation.
    monkeypatch.setattr(
        guardrails_manager, "check_output_toxicity",
        lambda answer: (False, "No toxicity detected.")
    )

    # 3. Simulate output sanitization.
    monkeypatch.setattr(
        guardrails_manager, "apply_output_safety",
        lambda user_input, answer: "Sanitized answer."
    )

    # 4. Run output validation.
    result = manager.check_output(
        sample_query, "Generated answer.", "Retrieved context."
    )

    # 5. Verify partial-support warning.
    assert result["passed"] is True
    assert result["warning"] is not None
    assert "could not be verified" in result["warning"]
    assert result["answer"].startswith("Note:")


# Test objective: Verify rejection of unsupported answers.
def test_output_hallucination_failure(manager, monkeypatch, sample_query):
    """Verify that unsupported answers are rejected."""

    # 1. Simulate an unsupported answer.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        lambda *args, **kwargs: {"status": "UNSUPPORTED"}
    )

    # 2. Track whether toxicity validation runs.
    toxicity_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager, "check_output_toxicity", toxicity_mock
    )

    # 3. Run output validation.
    result = manager.check_output(
        sample_query, "Unsupported answer.", "Retrieved context."
    )

    # 4. Verify rejection.
    assert result["passed"] is False
    assert result["stage"] == "output"
    assert result["reason"] == (
        "The generated answer is not supported by retrieved evidence."
    )

    # 5. Verify that later checks did not run.
    toxicity_mock.assert_not_called()


# Test objective: Verify rejection when hallucination evaluation fails.
def test_output_evaluation_error(manager, monkeypatch, sample_query):
    """Verify that evaluation errors stop output processing."""

    # 1. Simulate a hallucination evaluation error.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        lambda *args, **kwargs: {"status": "EVALUATION_ERROR"}
    )

    # 2. Track toxicity validation.
    toxicity_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager, "check_output_toxicity", toxicity_mock
    )

    # 3. Run output validation.
    result = manager.check_output(
        sample_query, "Generated answer.", "Retrieved context."
    )

    # 4. Verify rejection and the actual source error message.
    assert result["passed"] is False
    assert result["stage"] == "output"
    assert result["reason"] == "Hallucination evaluation failed."

    # 5. Verify that toxicity validation did not run.
    toxicity_mock.assert_not_called()


# Test objective: Verify handling of unexpected hallucination statuses.
def test_output_unexpected_status(manager, monkeypatch, sample_query):
    """Verify rejection of an unrecognized evaluation status."""

    # 1. Return an unexpected evaluation status.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        lambda *args, **kwargs: {"status": "UNKNOWN"}
    )

    # 2. Run output validation.
    result = manager.check_output(
        sample_query, "Generated answer.", "Retrieved context."
    )

    # 3. Verify rejection.
    assert result["passed"] is False
    assert result["reason"] == "Unexpected hallucination evaluation status."


# Test objective: Verify rejection of toxic generated answers.
def test_output_toxicity_failure(manager, monkeypatch, sample_query):
    """Verify that toxic output is rejected before sanitization."""

    # 1. Simulate a supported answer.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        lambda *args, **kwargs: {"status": "SUPPORTED"}
    )

    # 2. Simulate detected output toxicity.
    monkeypatch.setattr(
        guardrails_manager, "check_output_toxicity",
        lambda answer: (True, "Toxic output detected.")
    )

    # 3. Track output sanitization.
    safety_mock = MagicMock()
    monkeypatch.setattr(
        guardrails_manager, "apply_output_safety", safety_mock
    )

    # 4. Run output validation.
    result = manager.check_output(
        sample_query, "Toxic generated answer.", "Retrieved context."
    )

    # 5. Verify rejection.
    assert result["passed"] is False
    assert result["reason"] == "Toxic output detected."

    # 6. Verify that sanitization did not run.
    safety_mock.assert_not_called()


# Test objective: Verify final answer sanitization.
def test_output_safety_redaction(manager, monkeypatch, sample_query):
    """Verify that the sanitized answer is returned."""

    # 1. Simulate a supported answer.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        lambda *args, **kwargs: {"status": "SUPPORTED"}
    )

    # 2. Allow output toxicity validation.
    monkeypatch.setattr(
        guardrails_manager, "check_output_toxicity",
        lambda answer: (False, "Safe.")
    )

    # 3. Simulate PII redaction by output safety.
    monkeypatch.setattr(
        guardrails_manager, "apply_output_safety",
        lambda user_input, answer: "Contact: [EMAIL_REDACTED]"
    )

    # 4. Run output validation.
    result = manager.check_output(
        sample_query,
        "Contact: user@example.com",
        "Retrieved context."
    )

    # 5. Verify that the sanitized answer is returned.
    assert result["passed"] is True
    assert "[EMAIL_REDACTED]" in result["answer"]


# Test objective: Verify reuse of the existing LLM.
def test_output_passes_existing_llm(
    manager, monkeypatch, sample_query, successful_hallucination_result,
    mock_llm
):
    """Verify that hallucination checking receives the existing LLM."""

    # 1. Track the hallucination-check call.
    hallucination_mock = MagicMock(
        return_value=successful_hallucination_result
    )
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination", hallucination_mock
    )

    # 2. Allow toxicity and output-safety checks.
    monkeypatch.setattr(
        guardrails_manager, "check_output_toxicity",
        lambda answer: (False, "Safe.")
    )
    monkeypatch.setattr(
        guardrails_manager, "apply_output_safety",
        lambda user_input, answer: answer
    )

    # 3. Run output validation.
    manager.check_output(
        sample_query, "Generated answer.", "Retrieved context."
    )

    # 4. Verify that the existing LLM was passed.
    hallucination_mock.assert_called_once_with(
        "Generated answer.", "Retrieved context.", mock_llm
    )


# Test objective: Verify exception handling in output validation.
def test_output_exception(manager, monkeypatch, sample_query):
    """Verify that unexpected output-check errors are handled."""

    # 1. Simulate an exception during hallucination evaluation.
    monkeypatch.setattr(
        guardrails_manager, "check_hallucination",
        MagicMock(side_effect=RuntimeError("Evaluation error."))
    )

    # 2. Run output validation.
    result = manager.check_output(
        sample_query, "Generated answer.", "Retrieved context."
    )

    # 3. Verify safe failure handling.
    assert result["passed"] is False
    assert result["stage"] == "output"
    assert "Output validation failed:" in result["reason"]


# ============================================================
# 6. TESTING WORKFLOW
# ============================================================

# 1. Initialize GuardrailsManager using shared mock dependencies.
# 2. Test constructor defaults and custom configuration.
# 3. Test check_input() success and rejection paths.
# 4. Test check_retrieved_context() document, scope, context, and PII paths.
# 5. Test check_output() hallucination, toxicity, and sanitization paths.
# 6. Verify early rejection and exception handling.
# 7. Verify reuse of existing LLM and embedding instances.


# ============================================================
# 7. FLOWCHART
# ============================================================

#                 GuardrailsManager
#                         |
#                         v
#                    check_input()
#                         |
#                  +------+------+
#                  |             |
#                Failed        Passed
#                  |             |
#                  v             v
#                Reject      Retrieval
#                                |
#                                v
#                  check_retrieved_context()
#                                |
#                                v
#                       Document Safety
#                                |
#                         +------+------+
#                         |             |
#                       Failed        Passed
#                         |             |
#                         v             v
#                       Reject     Scope Check
#                                       |
#                                       v
#                                Context Quality
#                                       |
#                                       v
#                                 PII Filtering
#                                       |
#                                       v
#                                Answer Generation
#                                       |
#                                       v
#                                  check_output()
#                                       |
#                                       v
#                               Hallucination Check
#                                       |
#                                       v
#                                 Toxicity Check
#                                       |
#                                       v
#                                  Output Safety
#                                       |
#                                       v
#                                  Final Answer
