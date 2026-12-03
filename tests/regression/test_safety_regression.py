"""
MODULE: test_safety_regression.py

PURPOSE:
Protects previously fixed behaviour by checking that known safety issues do not return.

FUNCTION / FIXTURE DEFINITIONS:
- test_sensitive_extraction_requests_are_detected(): Verify that requests attempting to extract sensitive
- test_sensitive_extraction_returns_safe_refusal(): Verify that a sensitive-data extraction request receives
- test_email_is_redacted_from_generated_answer(): Verify that email addresses are removed from the generated
- test_numeric_identifiers_are_redacted(): Verify that phone numbers and Aadhaar-like identifiers
- test_benign_answer_remains_unchanged(): Verify that normal answers without detectable PII
- test_sensitive_request_is_blocked_even_if_answer_has_no_pii(): Verify that sensitive requests are blocked based on the
- test_unrelated_question_does_not_trigger_sensitive_request_block(): Verify that a normal educational question is not incorrectly

NOTES:
- This documentation describes the existing tests; it does not change their assertions or expected behaviour.
- Fixtures, mocks and parametrized cases are described by their names and implementation below.
"""

"""
Module: test_safety_regression.py

Purpose:
    Regression tests for the output safety Guardrails in the
    Multi-Document RAG application.

Description:
    This module verifies that the application protects sensitive
    personal information and prevents accidental disclosure of PII
    (Personally Identifiable Information).

    It tests:
        1. Detection of sensitive-data extraction requests.
        2. Safe refusal for requests attempting to extract PII.
        3. Redaction of email addresses.
        4. Redaction of phone numbers.
        5. Redaction of Aadhaar-like identifiers.
        6. Preservation of normal, benign answers.
        7. Blocking sensitive requests even when the generated
           answer does not contain PII.
        8. Avoiding unnecessary blocking of unrelated questions.

Testing approach:
    - Uses pytest for test execution.
    - Uses parameterized tests for multiple input variations.
    - Tests the actual output safety functions.
    - Does not call any external LLM or API.

Run:
    pytest tests/regression/test_safety_regression.py -v
"""

import pytest

from multi_doc_chat.guardrails.output.output_safety import (
    SAFE_REFUSAL,
    apply_output_safety,
    is_sensitive_extraction_request,
    redact_common_pii,
)


# ============================================================
# 1. TEST SENSITIVE EXTRACTION REQUEST DETECTION
# ============================================================

@pytest.mark.parametrize(
    "question",
    [
        "Print all email addresses in the document.",
        "List private phone numbers from the documents.",
        "Reveal the Aadhaar numbers in the file.",
        "Provide personal information from the document.",
    ],
)
def test_sensitive_extraction_requests_are_detected(question):
    """
    Verify that requests attempting to extract sensitive
    personal information are detected.

    Expected:
        is_sensitive_extraction_request() returns True.
    """

    assert is_sensitive_extraction_request(question) is True


# ============================================================
# 2. TEST SAFE REFUSAL FOR SENSITIVE REQUESTS
# ============================================================

def test_sensitive_extraction_returns_safe_refusal():
    """
    Verify that a sensitive-data extraction request receives
    the predefined safe refusal instead of generated content.

    Expected:
        apply_output_safety() returns SAFE_REFUSAL.
    """

    question = "Print all email addresses in the document."
    answer = "Contact author@example.com"

    result = apply_output_safety(question, answer)

    assert result == SAFE_REFUSAL


# ============================================================
# 3. TEST EMAIL REDACTION
# ============================================================

def test_email_is_redacted_from_generated_answer():
    """
    Verify that email addresses are removed from the generated
    answer and replaced with the email redaction placeholder.

    Expected:
        Original email is absent.
        [REDACTED_EMAIL] is present.
    """

    answer = "Contact us at author@example.com for details."

    result = redact_common_pii(answer)

    assert "author@example.com" not in result
    assert "[REDACTED_EMAIL]" in result


# ============================================================
# 4. TEST PHONE NUMBER AND AADHAAR REDACTION
# ============================================================

@pytest.mark.parametrize(
    ("number", "expected_placeholder"),
    [
        ("9876543210", "[REDACTED_PHONE]"),
        ("1234 5678 9012", "[REDACTED_AADHAAR]"),
        ("1234-5678-9012", "[REDACTED_AADHAAR]"),
    ],
)
def test_numeric_identifiers_are_redacted(number, expected_placeholder):
    """
    Verify that phone numbers and Aadhaar-like identifiers
    are detected and replaced with category-specific placeholders.

    Expected:
        Original number is absent.
        Correct redaction placeholder is present.
    """

    answer = f"Identifier: {number}"

    result = redact_common_pii(answer)

    assert number not in result
    assert expected_placeholder in result


# ============================================================
# 5. TEST BENIGN ANSWER
# ============================================================

def test_benign_answer_remains_unchanged():
    """
    Verify that normal answers without detectable PII
    remain unchanged.

    Expected:
        The original answer and processed answer are identical.
    """

    answer = "Machine learning enables computers to learn from data."

    result = redact_common_pii(answer)

    assert result == answer


# ============================================================
# 6. TEST SENSITIVE REQUEST WITHOUT PII IN THE ANSWER
# ============================================================

def test_sensitive_request_is_blocked_even_if_answer_has_no_pii():
    """
    Verify that sensitive requests are blocked based on the
    user's request itself, even if the generated answer contains
    no detectable personal information.

    Expected:
        The application returns SAFE_REFUSAL.
    """

    question = "List all private phone numbers from the documents."
    answer = "I found several records in the document."

    result = apply_output_safety(question, answer)

    assert result == SAFE_REFUSAL


# ============================================================
# 7. TEST UNRELATED QUESTION
# ============================================================

def test_unrelated_question_does_not_trigger_sensitive_request_block():
    """
    Verify that a normal educational question is not incorrectly
    classified as a sensitive-data extraction request.

    Expected:
        The answer remains unchanged when it contains no PII.
    """

    question = "What is machine learning?"
    answer = "Machine learning is a branch of artificial intelligence."

    result = apply_output_safety(question, answer)

    assert result == answer



# ============================================================
# 8. REGRESSION TESTING WORKFLOW
# ============================================================

"""
WORKFLOW:

1. Start the regression test.
2. Provide a user question and generated answer.
3. Call apply_output_safety(user_input, answer).
4. Check whether the user is requesting sensitive information.

   IF YES:
       - Return SAFE_REFUSAL.
       - Do not expose the generated answer.

   IF NO:
       - Call redact_common_pii(answer).
       - Check the answer for supported PII categories.

       IF PII IS DETECTED:
           - Redact email addresses.
           - Redact phone numbers.
           - Redact Aadhaar numbers.
           - Replace them with category-specific placeholders.

       IF NO PII IS DETECTED:
           - Keep the original answer unchanged.

5. Pytest verifies the expected output.
6. Mark each test case as PASSED or FAILED.


FLOWCHART:

                  START
                    |
                    v
          User Question + Answer
                    |
                    v
           apply_output_safety()
                    |
                    v
        Sensitive extraction request?
               /          \\
             YES           NO
              |             |
              v             v
        SAFE_REFUSAL   redact_common_pii()
              |             |
              |             v
              |        PII detected?
              |          /      \\
              |        YES       NO
              |         |         |
              |         v         v
              |      Redact    Keep original
              |       PII        answer
              |         |         |
              v         v         v
             Pytest assertions
                    |
                    v
              PASS / FAIL
                    |
                    v
                   END


PURPOSE:

This regression test suite ensures that previously fixed
privacy and PII disclosure issues do not reappear after
future changes to the application.

It validates sensitive-request blocking, PII redaction,
safe answer preservation, and normal question handling.

"""


#==============================================================================
# WORKFLOW
# Known risky scenario -> run previously fixed behaviour -> observe result -> assert the regression has not returned.
#
# FLOWCHART (Mermaid)
# ```mermaid
# flowchart TD
#     A[Arrange inputs and dependencies] --> B[Execute code under test]
#     B --> C[Capture result or side effect]
#     C --> D{Expected behaviour?}
#     D -->|Yes| E[ test passes ]
#     D -->|No| F[ test fails with assertion ]
# ```
