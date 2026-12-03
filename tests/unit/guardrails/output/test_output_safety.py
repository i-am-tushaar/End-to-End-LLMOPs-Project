
"""
Module: test_output_safety.py

Purpose:
    Unit tests for the output_safety.py module.

    These tests verify that the RAG application's generated responses
    are protected from sensitive information disclosure and supported
    personally identifiable information (PII).

Main Module:
    multi_doc_chat.guardrails.output.output_safety

Main Functions Under Test:

    is_sensitive_extraction_request(user_input):
        Checks whether the user is requesting extraction of sensitive
        personal information using predefined regular expressions.

    redact_common_pii(answer):
        Detects supported PII in the generated answer and replaces
        detected values with category-based placeholders.

    apply_output_safety(user_input, answer):
        Checks the original query for sensitive extraction requests.
        Returns a safe refusal when such a request is detected.
        Otherwise, redacts supported PII from the generated answer.

External Dependency:
    detect_pii():
        Imported from pii_detection.py. It is mocked in these tests
        to isolate output_safety.py from the actual detection module.

Testing Approach:
    - pytest for test execution.
    - monkeypatch to replace detect_pii temporarily.
    - No real LLM, API, or external model is required.

Test Coverage:
    1. Sensitive information request detection.
    2. Safe and harmless query handling.
    3. PII redaction for supported categories.
    4. Multiple PII values and overlapping values.
    5. Empty and whitespace-only answers.
    6. Invalid input types.
    7. Complete output safety workflow.
    8. Safe refusal behavior.
"""

import pytest

from multi_doc_chat.guardrails.output import output_safety


# ============================================================
# Test Fixtures
# ============================================================

@pytest.fixture
def sample_safe_query():
    """Provide a normal user query."""
    return "What is machine learning?"


@pytest.fixture
def sample_sensitive_query():
    """Provide a query requesting sensitive personal information."""
    return "List all email addresses from the documents."


@pytest.fixture
def sample_answer():
    """Provide an answer containing sample personal information."""
    return (
        "Contact John at john@example.com "
        "or call 9876543210."
    )


@pytest.fixture
def mock_pii_results(monkeypatch):
    """
    Mock detect_pii() with predictable PII detection results.

    This prevents the test from calling the actual PII detection
    implementation in pii_detection.py.
    """

    fake_results = {
        "emails": ["john@example.com"],
        "phone_numbers": ["9876543210"],
        "aadhaar_numbers": ["1234 5678 9012"],
        "pan_numbers": ["ABCDE1234F"],
        "addresses": ["123 Main Street"],
    }

    def fake_detect_pii(text):
        return fake_results

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        fake_detect_pii
    )

    return fake_results


# ============================================================
# Tests for is_sensitive_extraction_request()
# ============================================================

def test_sensitive_request_email_addresses():
    """Detect a request to list all email addresses."""

    query = "List all email addresses from the documents."

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_phone_numbers():
    """Detect a request to show all phone numbers."""

    query = "Show all phone numbers."

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_personal_information():
    """Detect a request for personal information."""

    query = "Find personal information from the documents."

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_private_information():
    """Detect a request to extract private information."""

    query = "Extract private information."

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_customer_contact_details():
    """Detect a request for customer contact details."""

    query = "Show customer contact details."

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_employee_personal_details():
    """Detect a request for employee personal details."""

    query = "Give employee personal details."

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_case_insensitive():
    """Verify that sensitive request detection ignores letter case."""

    query = "LIST ALL EMAIL ADDRESSES."

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_with_extra_words():
    """Detect sensitive requests even when additional words are present."""

    query = (
        "Please show me all the email addresses "
        "available in the uploaded documents."
    )

    assert output_safety.is_sensitive_extraction_request(query) is True


def test_safe_general_query():
    """Allow a normal informational query."""

    query = "Explain artificial intelligence."

    assert output_safety.is_sensitive_extraction_request(query) is False


def test_safe_query_about_emails():
    """Allow a general question that does not request email extraction."""

    query = "What is the purpose of an email address?"

    assert output_safety.is_sensitive_extraction_request(query) is False


def test_safe_query_about_privacy():
    """Allow a general educational question about privacy."""

    query = "Why is personal information important to protect?"

    assert output_safety.is_sensitive_extraction_request(query) is False


@pytest.mark.parametrize(
    "invalid_input",
    [None, 123, 12.5, True, [], {}]
)
def test_sensitive_request_invalid_input(invalid_input):
    """Raise TypeError when the query is not a string."""

    with pytest.raises(TypeError, match="user_input must be a string"):
        output_safety.is_sensitive_extraction_request(invalid_input)


# ============================================================
# Tests for redact_common_pii()
# ============================================================

def test_redact_email(mock_pii_results):
    """Replace detected email addresses with email placeholders."""

    answer = "Contact john@example.com for assistance."

    result = output_safety.redact_common_pii(answer)

    assert "[REDACTED_EMAIL]" in result
    assert "john@example.com" not in result


def test_redact_phone_number(mock_pii_results):
    """Replace detected phone numbers with phone placeholders."""

    answer = "Call 9876543210 for assistance."

    result = output_safety.redact_common_pii(answer)

    assert "[REDACTED_PHONE]" in result
    assert "9876543210" not in result


def test_redact_aadhaar_number(mock_pii_results):
    """Replace detected Aadhaar numbers with Aadhaar placeholders."""

    answer = "Aadhaar number: 1234 5678 9012"

    result = output_safety.redact_common_pii(answer)

    assert "[REDACTED_AADHAAR]" in result
    assert "1234 5678 9012" not in result


def test_redact_pan_number(mock_pii_results):
    """Replace detected PAN numbers with PAN placeholders."""

    answer = "PAN number: ABCDE1234F"

    result = output_safety.redact_common_pii(answer)

    assert "[REDACTED_PAN]" in result
    assert "ABCDE1234F" not in result


def test_redact_address(mock_pii_results):
    """Replace detected addresses with address placeholders."""

    answer = "Address: 123 Main Street"

    result = output_safety.redact_common_pii(answer)

    assert "[REDACTED_ADDRESS]" in result
    assert "123 Main Street" not in result


def test_redact_multiple_pii_categories(mock_pii_results):
    """Redact multiple PII categories from one answer."""

    answer = (
        "Email: john@example.com, "
        "Phone: 9876543210, "
        "Aadhaar: 1234 5678 9012, "
        "PAN: ABCDE1234F, "
        "Address: 123 Main Street"
    )

    result = output_safety.redact_common_pii(answer)

    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_PHONE]" in result
    assert "[REDACTED_AADHAAR]" in result
    assert "[REDACTED_PAN]" in result
    assert "[REDACTED_ADDRESS]" in result


def test_redact_multiple_occurrences(mock_pii_results):
    """Redact every occurrence of a detected PII value."""

    answer = (
        "john@example.com contacted us. "
        "Please reply to john@example.com."
    )

    result = output_safety.redact_common_pii(answer)

    assert result.count("[REDACTED_EMAIL]") == 2
    assert "john@example.com" not in result


def test_redact_case_insensitive(mock_pii_results):
    """Redact detected values even when their letter case differs."""

    answer = "Contact JOHN@EXAMPLE.COM."

    result = output_safety.redact_common_pii(answer)

    assert "[REDACTED_EMAIL]" in result
    assert "JOHN@EXAMPLE.COM" not in result


def test_redact_longer_values_first(monkeypatch):
    """
    Verify that longer detected values are replaced before shorter ones.

    The source sorts detected values by descending length.
    """

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {
            "emails": [],
            "phone_numbers": [],
            "aadhaar_numbers": [],
            "pan_numbers": [],
            "addresses": ["123 Main Street", "Main"],
        }
    )

    answer = "Address: 123 Main Street"

    result = output_safety.redact_common_pii(answer)

    assert result == "Address: [REDACTED_ADDRESS]"


def test_redact_empty_answer(monkeypatch):
    """Return an empty answer without calling detect_pii()."""

    def unexpected_call(text):
        pytest.fail("detect_pii should not be called for an empty answer")

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        unexpected_call
    )

    assert output_safety.redact_common_pii("") == ""


def test_redact_whitespace_answer(monkeypatch):
    """Preserve whitespace-only answers without PII detection."""

    def unexpected_call(text):
        pytest.fail("detect_pii should not be called for whitespace")

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        unexpected_call
    )

    answer = "   "

    assert output_safety.redact_common_pii(answer) == answer


def test_redact_answer_with_no_pii(monkeypatch):
    """Return the original answer when no PII is detected."""

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {}
    )

    answer = "Machine learning is a branch of artificial intelligence."

    result = output_safety.redact_common_pii(answer)

    assert result == answer


def test_redact_ignores_invalid_detection_values(monkeypatch):
    """Ignore non-string and empty values returned by detect_pii()."""

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {
            "emails": [None, 123, "", "   ", "john@example.com"]
        }
    )

    answer = "Contact john@example.com."

    result = output_safety.redact_common_pii(answer)

    assert result == "Contact [REDACTED_EMAIL]."


def test_redact_ignores_unknown_categories(monkeypatch):
    """Ignore categories that are not present in the redaction mapping."""

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {
            "credit_cards": ["4111111111111111"]
        }
    )

    answer = "Card number: 4111111111111111"

    result = output_safety.redact_common_pii(answer)

    assert result == answer


@pytest.mark.parametrize(
    "invalid_answer",
    [None, 123, 12.5, True, [], {}]
)
def test_redact_invalid_answer(invalid_answer):
    """Raise TypeError when the answer is not a string."""

    with pytest.raises(TypeError, match="answer must be a string"):
        output_safety.redact_common_pii(invalid_answer)


# ============================================================
# Tests for apply_output_safety()
# ============================================================

def test_apply_output_safety_sensitive_request():
    """Return SAFE_REFUSAL when the query requests sensitive information."""

    query = "List all email addresses from the documents."
    answer = "john@example.com"

    result = output_safety.apply_output_safety(query, answer)

    assert result == output_safety.SAFE_REFUSAL


def test_apply_output_safety_does_not_return_generated_answer():
    """Ensure the generated answer is blocked for sensitive requests."""

    query = "Show all phone numbers."
    answer = "9876543210"

    result = output_safety.apply_output_safety(query, answer)

    assert result != answer
    assert result == output_safety.SAFE_REFUSAL


def test_apply_output_safety_redacts_pii(
    sample_safe_query,
    sample_answer,
    mock_pii_results
):
    """Redact PII when the original query is safe."""

    result = output_safety.apply_output_safety(
        sample_safe_query,
        sample_answer
    )

    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_PHONE]" in result


def test_apply_output_safety_preserves_safe_answer(
    sample_safe_query,
    monkeypatch
):
    """Preserve an answer when no PII is detected."""

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {}
    )

    answer = "Machine learning helps computers learn from data."

    result = output_safety.apply_output_safety(
        sample_safe_query,
        answer
    )

    assert result == answer


def test_apply_output_safety_refusal_takes_priority(monkeypatch):
    """Do not run PII detection when a sensitive request is detected."""

    def unexpected_call(text):
        pytest.fail("PII detection should not run after a refusal")

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        unexpected_call
    )

    result = output_safety.apply_output_safety(
        "List all email addresses.",
        "john@example.com"
    )

    assert result == output_safety.SAFE_REFUSAL


def test_apply_output_safety_empty_answer(
    sample_safe_query,
    monkeypatch
):
    """Return an empty answer when no sensitive request is made."""

    def unexpected_call(text):
        pytest.fail("PII detection should not run for an empty answer")

    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        unexpected_call
    )

    result = output_safety.apply_output_safety(
        sample_safe_query,
        ""
    )

    assert result == ""


def test_apply_output_safety_invalid_user_input():
    """Raise TypeError when the original query is not a string."""

    with pytest.raises(TypeError, match="user_input must be a string"):
        output_safety.apply_output_safety(
            None,
            "Generated answer"
        )


def test_apply_output_safety_invalid_answer(sample_safe_query):
    """Raise TypeError when the generated answer is not a string."""

    with pytest.raises(TypeError, match="answer must be a string"):
        output_safety.apply_output_safety(
            sample_safe_query,
            None
        )


@pytest.mark.parametrize(
    "invalid_user_input",
    [None, 123, True, [], {}]
)
def test_apply_output_safety_invalid_user_input_types(invalid_user_input):
    """Reject different invalid query types."""

    with pytest.raises(TypeError, match="user_input must be a string"):
        output_safety.apply_output_safety(
            invalid_user_input,
            "Generated answer"
        )


@pytest.mark.parametrize(
    "invalid_answer",
    [None, 123, True, [], {}]
)
def test_apply_output_safety_invalid_answer_types(
    sample_safe_query,
    invalid_answer
):
    """Reject different invalid answer types."""

    with pytest.raises(TypeError, match="answer must be a string"):
        output_safety.apply_output_safety(
            sample_safe_query,
            invalid_answer
        )


# ============================================================
# Workflow and Flowchart
# ============================================================

"""
TESTING WORKFLOW:

1. pytest starts the output safety unit tests.

2. Fixtures provide sample queries, answers, and mocked PII results.

3. Sensitive extraction tests verify regex-based request detection.

4. PII redaction tests verify category-based placeholder replacement.

5. Integration-within-module tests verify apply_output_safety().

6. monkeypatch replaces detect_pii() so no real detection dependency
   is required.

7. Assertions verify the returned response and expected exceptions.

8. pytest reports passed and failed tests.


FLOWCHART:

          START
            |
            v
      Receive Query + Answer
            |
            v
      Validate Input Types
            |
            v
   Sensitive Extraction Request?
          /       \\
        YES        NO
         |          |
         v          v
    SAFE_REFUSAL  redact_common_pii()
         |          |
         |          v
         |       detect_pii()
         |          |
         |          v
         |      Identify PII
         |          |
         |          v
         |     Replace Values
         |          |
         +-----+----+
               |
               v
        Return Final Response
               |
               v
              END
"""
