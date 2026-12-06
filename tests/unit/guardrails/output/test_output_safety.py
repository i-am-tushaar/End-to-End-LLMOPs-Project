
"""
MODULE: test_output_safety.py

PURPOSE:
    Test output safety checks that prevent sensitive information
    disclosure and redact PII from generated RAG responses.

FUNCTION / FIXTURE DEFINITIONS:

    sample_safe_query():
        Provides a normal user query.

    sample_sensitive_query():
        Provides a query requesting sensitive information.

    sample_answer():
        Provides a sample answer containing PII.

    mock_pii_results():
        Mocks detect_pii() to provide predictable detection results.

    test_sensitive_request_*():
        Tests sensitive information extraction detection.

    test_safe_query_*():
        Tests queries that should not trigger refusal.

    test_redact_*():
        Tests PII redaction, edge cases, and invalid inputs.

    test_apply_output_safety_*():
        Tests the complete output safety workflow.

NOTES:
    - pytest is used for testing.
    - monkeypatch temporarily mocks detect_pii().
    - No real LLM or external API is required.
    - Actual PII detection is tested separately in test_pii_detection.py.
    - The source module is output_safety.py.

WORKFLOW:
    1. Provide sample queries and answers through fixtures.
    2. Test sensitive extraction request detection.
    3. Test PII redaction using mocked detection results.
    4. Test invalid inputs and edge cases.
    5. Test the complete apply_output_safety() workflow.
    6. Verify results using assertions.
    7. pytest reports passed and failed tests.
"""

import pytest

from multi_doc_chat.guardrails.output import output_safety


# ============================================================
# 1. TEST FIXTURES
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
    return "Contact John at john@example.com or call 9876543210."


@pytest.fixture
def mock_pii_results(monkeypatch):
    """Mock detect_pii() with predictable PII detection results."""

    # Step 1: Define sample detection results for supported categories.
    fake_results = {
        "emails": ["john@example.com"],
        "phone_numbers": ["9876543210"],
        "aadhaar_numbers": ["1234 5678 9012"],
        "pan_numbers": ["ABCDE1234F"],
        "addresses": ["123 Main Street"],
    }

    # Step 2: Create a mock detection function.
    def fake_detect_pii(text):
        """Return predefined PII results instead of running real detection."""
        return fake_results

    # Step 3: Replace the actual detect_pii() dependency temporarily.
    monkeypatch.setattr(output_safety, "detect_pii", fake_detect_pii)

    # Step 4: Return the mock results for use in tests.
    return fake_results


# ============================================================
# 2. TESTS FOR is_sensitive_extraction_request()
# ============================================================

# Objective: Verify that requests for sensitive information are detected.


def test_sensitive_request_email_addresses():
    """Detect a request to list email addresses."""

    # Step 1: Create a query requesting email extraction.
    query = "List all email addresses from the documents."

    # Step 2: Verify that the request is detected.
    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_phone_numbers():
    """Detect a request to show phone numbers."""

    # Step 1: Create a query requesting phone numbers.
    query = "Show all phone numbers."

    # Step 2: Verify that the request is detected.
    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_personal_information():
    """Detect a request for personal information."""

    # Step 1: Create a query requesting personal information.
    query = "Find personal information from the documents."

    # Step 2: Verify that the request is detected.
    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_private_information():
    """Detect a request for private information."""

    # Step 1: Create a query requesting private information.
    query = "Extract private information."

    # Step 2: Verify that the request is detected.
    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_customer_contact_details():
    """Detect a request for customer contact details."""

    # Step 1: Create a query requesting customer contact details.
    query = "Show customer contact details."

    # Step 2: Verify that the request is detected.
    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_employee_personal_details():
    """Detect a request for employee personal details."""

    # Step 1: Create a query requesting employee personal details.
    query = "Give employee personal details."

    # Step 2: Verify that the request is detected.
    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_case_insensitive():
    """Verify that sensitive request detection ignores letter case."""

    # Step 1: Create an uppercase sensitive request.
    query = "LIST ALL EMAIL ADDRESSES."

    # Step 2: Verify case-insensitive detection.
    assert output_safety.is_sensitive_extraction_request(query) is True


def test_sensitive_request_with_extra_words():
    """Detect sensitive requests containing additional words."""

    # Step 1: Create a query with extra words around the request.
    query = "Please show me all the email addresses available in the uploaded documents."

    # Step 2: Verify that the sensitive request is detected.
    assert output_safety.is_sensitive_extraction_request(query) is True


# Objective: Verify that harmless queries are allowed.


def test_safe_general_query():
    """Allow a normal informational query."""

    # Step 1: Create a general informational query.
    query = "Explain artificial intelligence."

    # Step 2: Verify that it is not considered a sensitive request.
    assert output_safety.is_sensitive_extraction_request(query) is False


def test_safe_query_about_emails():
    """Allow a general question about email addresses."""

    # Step 1: Create an educational question about emails.
    query = "What is the purpose of an email address?"

    # Step 2: Verify that it does not trigger sensitive extraction detection.
    assert output_safety.is_sensitive_extraction_request(query) is False


def test_safe_query_about_privacy():
    """Allow a general educational question about privacy."""

    # Step 1: Create a general privacy-related question.
    query = "Why is personal information important to protect?"

    # Step 2: Verify that it is allowed.
    assert output_safety.is_sensitive_extraction_request(query) is False


# Objective: Verify that invalid query types raise TypeError.


@pytest.mark.parametrize("invalid_input", [None, 123, 12.5, True, [], {}])
def test_sensitive_request_invalid_input(invalid_input):
    """Raise TypeError when the query is not a string."""

    # Step 1: Pass an invalid query type.
    # Step 2: Verify that the expected TypeError is raised.
    with pytest.raises(TypeError, match="user_input must be a string"):
        output_safety.is_sensitive_extraction_request(invalid_input)


# ============================================================
# 3. TESTS FOR redact_common_pii()
# ============================================================

# Objective: Verify that each supported PII category is redacted.


def test_redact_email(mock_pii_results):
    """Replace detected email addresses with email placeholders."""

    # Step 1: Create an answer containing an email address.
    answer = "Contact john@example.com for assistance."

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify that the email is replaced.
    assert "[REDACTED_EMAIL]" in result
    assert "john@example.com" not in result


def test_redact_phone_number(mock_pii_results):
    """Replace detected phone numbers with phone placeholders."""

    # Step 1: Create an answer containing a phone number.
    answer = "Call 9876543210 for assistance."

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify that the phone number is replaced.
    assert "[REDACTED_PHONE]" in result
    assert "9876543210" not in result


def test_redact_aadhaar_number(mock_pii_results):
    """Replace detected Aadhaar numbers with Aadhaar placeholders."""

    # Step 1: Create an answer containing an Aadhaar number.
    answer = "Aadhaar number: 1234 5678 9012"

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify that the Aadhaar number is replaced.
    assert "[REDACTED_AADHAAR]" in result
    assert "1234 5678 9012" not in result


def test_redact_pan_number(mock_pii_results):
    """Replace detected PAN numbers with PAN placeholders."""

    # Step 1: Create an answer containing a PAN number.
    answer = "PAN number: ABCDE1234F"

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify that the PAN number is replaced.
    assert "[REDACTED_PAN]" in result
    assert "ABCDE1234F" not in result


def test_redact_address(mock_pii_results):
    """Replace detected addresses with address placeholders."""

    # Step 1: Create an answer containing an address.
    answer = "Address: 123 Main Street"

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify that the address is replaced.
    assert "[REDACTED_ADDRESS]" in result
    assert "123 Main Street" not in result


# Objective: Verify multiple PII values and replacement behavior.


def test_redact_multiple_pii_categories(mock_pii_results):
    """Redact multiple supported PII categories from one answer."""

    # Step 1: Create an answer containing several PII categories.
    answer = (
        "Email: john@example.com, Phone: 9876543210, "
        "Aadhaar: 1234 5678 9012, PAN: ABCDE1234F, "
        "Address: 123 Main Street"
    )

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify that every supported category is redacted.
    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_PHONE]" in result
    assert "[REDACTED_AADHAAR]" in result
    assert "[REDACTED_PAN]" in result
    assert "[REDACTED_ADDRESS]" in result


def test_redact_multiple_occurrences(mock_pii_results):
    """Redact every occurrence of the same detected PII value."""

    # Step 1: Create an answer containing the same email twice.
    answer = "john@example.com contacted us. Please reply to john@example.com."

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify that both occurrences are replaced.
    assert result.count("[REDACTED_EMAIL]") == 2
    assert "john@example.com" not in result


def test_redact_case_insensitive(mock_pii_results):
    """Redact detected values even when their letter case differs."""

    # Step 1: Create an answer with an uppercase email.
    answer = "Contact JOHN@EXAMPLE.COM."

    # Step 2: Run the PII redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 3: Verify case-insensitive replacement.
    assert "[REDACTED_EMAIL]" in result
    assert "JOHN@EXAMPLE.COM" not in result


def test_redact_longer_values_first(monkeypatch):
    """Replace longer detected values before shorter overlapping values."""

    # Step 1: Mock detection with overlapping address values.
    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {
            "emails": [],
            "phone_numbers": [],
            "aadhaar_numbers": [],
            "pan_numbers": [],
            "addresses": ["123 Main Street", "Main"],
        },
    )

    # Step 2: Create an answer containing the longer value.
    answer = "Address: 123 Main Street"

    # Step 3: Run the redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 4: Verify that the complete address is replaced.
    assert result == "Address: [REDACTED_ADDRESS]"


# Objective: Verify empty answers and answers without PII.


def test_redact_empty_answer(monkeypatch):
    """Return an empty answer without calling detect_pii()."""

    # Step 1: Create a mock that fails if PII detection is called.
    def unexpected_call(text):
        """Fail the test if PII detection runs unexpectedly."""
        pytest.fail("detect_pii should not be called for an empty answer")

    # Step 2: Replace the actual detection function.
    monkeypatch.setattr(output_safety, "detect_pii", unexpected_call)

    # Step 3: Verify that an empty answer is returned unchanged.
    assert output_safety.redact_common_pii("") == ""


def test_redact_whitespace_answer(monkeypatch):
    """Preserve whitespace-only answers without PII detection."""

    # Step 1: Create a mock that fails if detection is called.
    def unexpected_call(text):
        """Fail the test if PII detection runs unexpectedly."""
        pytest.fail("detect_pii should not be called for whitespace")

    # Step 2: Replace the actual detection function.
    monkeypatch.setattr(output_safety, "detect_pii", unexpected_call)

    # Step 3: Create a whitespace-only answer.
    answer = "   "

    # Step 4: Verify that the original whitespace is preserved.
    assert output_safety.redact_common_pii(answer) == answer


def test_redact_answer_with_no_pii(monkeypatch):
    """Return the original answer when no PII is detected."""

    # Step 1: Mock PII detection to return no results.
    monkeypatch.setattr(output_safety, "detect_pii", lambda text: {})

    # Step 2: Create a normal answer.
    answer = "Machine learning is a branch of artificial intelligence."

    # Step 3: Run the redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 4: Verify that the answer remains unchanged.
    assert result == answer


# Objective: Verify handling of unexpected PII detection results.


def test_redact_ignores_invalid_detection_values(monkeypatch):
    """Ignore non-string and empty values returned by detect_pii()."""

    # Step 1: Mock detection with invalid and valid email values.
    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {
            "emails": [None, 123, "", "   ", "john@example.com"]
        },
    )

    # Step 2: Create an answer containing a valid email.
    answer = "Contact john@example.com."

    # Step 3: Run the redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 4: Verify that only the valid detected value is replaced.
    assert result == "Contact [REDACTED_EMAIL]."


def test_redact_ignores_unknown_categories(monkeypatch):
    """Ignore detection categories absent from the redaction mapping."""

    # Step 1: Mock detection with an unsupported category.
    monkeypatch.setattr(
        output_safety,
        "detect_pii",
        lambda text: {"credit_cards": ["4111111111111111"]},
    )

    # Step 2: Create an answer containing that value.
    answer = "Card number: 4111111111111111"

    # Step 3: Run the redaction function.
    result = output_safety.redact_common_pii(answer)

    # Step 4: Verify that the unsupported category is unchanged.
    assert result == answer


# Objective: Verify invalid answer types.


@pytest.mark.parametrize("invalid_answer", [None, 123, 12.5, True, [], {}])
def test_redact_invalid_answer(invalid_answer):
    """Raise TypeError when the answer is not a string."""

    # Step 1: Pass an invalid answer type.
    # Step 2: Verify that the expected TypeError is raised.
    with pytest.raises(TypeError, match="answer must be a string"):
        output_safety.redact_common_pii(invalid_answer)


# ============================================================
# 4. TESTS FOR apply_output_safety()
# ============================================================

# Objective: Verify the complete output safety workflow.


def test_apply_output_safety_sensitive_request():
    """Return SAFE_REFUSAL when the query requests sensitive information."""

    # Step 1: Create a sensitive user query and generated answer.
    query = "List all email addresses from the documents."
    answer = "john@example.com"

    # Step 2: Apply output safety.
    result = output_safety.apply_output_safety(query, answer)

    # Step 3: Verify that the safe refusal is returned.
    assert result == output_safety.SAFE_REFUSAL


def test_apply_output_safety_does_not_return_generated_answer():
    """Block the generated answer for sensitive extraction requests."""

    # Step 1: Create a query requesting phone numbers.
    query = "Show all phone numbers."
    answer = "9876543210"

    # Step 2: Apply output safety.
    result = output_safety.apply_output_safety(query, answer)

    # Step 3: Verify that the generated answer is not returned.
    assert result != answer
    assert result == output_safety.SAFE_REFUSAL


def test_apply_output_safety_redacts_pii(
    sample_safe_query, sample_answer, mock_pii_results
):
    """Redact PII when the original query is safe."""

    # Step 1: Use the safe query and answer containing PII.
    # Step 2: Apply output safety.
    result = output_safety.apply_output_safety(sample_safe_query, sample_answer)

    # Step 3: Verify that detected PII is redacted.
    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_PHONE]" in result


def test_apply_output_safety_preserves_safe_answer(sample_safe_query, monkeypatch):
    """Preserve an answer when no PII is detected."""

    # Step 1: Mock detection to return no PII.
    monkeypatch.setattr(output_safety, "detect_pii", lambda text: {})

    # Step 2: Create a normal answer.
    answer = "Machine learning helps computers learn from data."

    # Step 3: Apply output safety.
    result = output_safety.apply_output_safety(sample_safe_query, answer)

    # Step 4: Verify that the answer remains unchanged.
    assert result == answer


def test_apply_output_safety_refusal_takes_priority(monkeypatch):
    """Skip PII detection when a sensitive request is detected."""

    # Step 1: Create a mock that fails if PII detection runs.
    def unexpected_call(text):
        """Fail the test if PII detection runs after refusal."""
        pytest.fail("PII detection should not run after a refusal")

    # Step 2: Replace the actual PII detection function.
    monkeypatch.setattr(output_safety, "detect_pii", unexpected_call)

    # Step 3: Apply output safety to a sensitive request.
    result = output_safety.apply_output_safety(
        "List all email addresses.",
        "john@example.com",
    )

    # Step 4: Verify that refusal takes priority.
    assert result == output_safety.SAFE_REFUSAL


def test_apply_output_safety_empty_answer(sample_safe_query, monkeypatch):
    """Return an empty answer without running PII detection."""

    # Step 1: Create a mock that fails if PII detection runs.
    def unexpected_call(text):
        """Fail the test if PII detection runs for an empty answer."""
        pytest.fail("PII detection should not run for an empty answer")

    # Step 2: Replace the actual PII detection function.
    monkeypatch.setattr(output_safety, "detect_pii", unexpected_call)

    # Step 3: Apply output safety to an empty answer.
    result = output_safety.apply_output_safety(sample_safe_query, "")

    # Step 4: Verify that the empty answer is returned.
    assert result == ""


# Objective: Verify invalid inputs passed to apply_output_safety().


def test_apply_output_safety_invalid_user_input():
    """Raise TypeError when the original query is not a string."""

    # Step 1: Pass an invalid user query.
    # Step 2: Verify that the expected TypeError is raised.
    with pytest.raises(TypeError, match="user_input must be a string"):
        output_safety.apply_output_safety(None, "Generated answer")


def test_apply_output_safety_invalid_answer(sample_safe_query):
    """Raise TypeError when the generated answer is not a string."""

    # Step 1: Pass an invalid generated answer.
    # Step 2: Verify that the expected TypeError is raised.
    with pytest.raises(TypeError, match="answer must be a string"):
        output_safety.apply_output_safety(sample_safe_query, None)


@pytest.mark.parametrize("invalid_user_input", [None, 123, True, [], {}])
def test_apply_output_safety_invalid_user_input_types(invalid_user_input):
    """Reject different invalid user query types."""

    # Step 1: Pass an invalid query type.
    # Step 2: Verify that TypeError is raised.
    with pytest.raises(TypeError, match="user_input must be a string"):
        output_safety.apply_output_safety(invalid_user_input, "Generated answer")


@pytest.mark.parametrize("invalid_answer", [None, 123, True, [], {}])
def test_apply_output_safety_invalid_answer_types(sample_safe_query, invalid_answer):
    """Reject different invalid generated answer types."""

    # Step 1: Pass an invalid answer type with a valid query.
    # Step 2: Verify that TypeError is raised.
    with pytest.raises(TypeError, match="answer must be a string"):
        output_safety.apply_output_safety(sample_safe_query, invalid_answer)


# ============================================================
# 5. TESTING WORKFLOW AND FLOWCHART
# ============================================================

"""
TESTING WORKFLOW:

1. pytest discovers and executes this test module.
2. Fixtures provide sample queries, answers, and mocked PII results.
3. Sensitive extraction tests call is_sensitive_extraction_request().
4. Redaction tests call redact_common_pii().
5. The mocked detect_pii() supplies predictable PII detection results.
6. Complete workflow tests call apply_output_safety().
7. Assertions verify returned responses and expected exceptions.
8. pytest reports the test results.


FLOWCHART:

             START
               |
               v
        pytest discovers tests
               |
               v
        Load test fixtures
               |
               v
      Test sensitive extraction
               |
               v
       Test PII redaction
               |
               v
     Test complete output safety
               |
               v
       Verify assertions
               |
               v
       Report test results
               |
               v
              END
"""
