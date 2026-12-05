
"""
Module: Unit Tests for Input Toxicity Detection

Purpose:
    Test regex-based toxicity detection for user-submitted input.

Main Module:
    multi_doc_chat.guardrails.input.toxicity

Main Functions:
    detect_toxicity():
        Detects configured direct insults and threats in user input.

    is_abusive_content_request():
        Identifies requests to generate insults or harassing content.

Test Functions:
    test_detect_toxicity_abusive_language():
        Tests detection of direct personal insults.

    test_detect_toxicity_threatening_language():
        Tests detection of direct threats.

    test_detect_toxicity_case_insensitive():
        Tests case-insensitive detection.

    test_detect_toxicity_safe_text():
        Tests normal, non-toxic text.

    test_detect_toxicity_educational_context():
        Tests educational text containing toxicity-related terms.

    test_detect_toxicity_invalid_type():
        Tests non-string input handling.

    test_is_abusive_content_request_detected():
        Tests requests to generate abusive content.

    test_is_abusive_content_request_harassing_message():
        Tests requests to generate harassing messages.

    test_is_abusive_content_request_case_insensitive():
        Tests case-insensitive request detection.

    test_is_abusive_content_request_safe():
        Tests ordinary user requests.

    test_is_abusive_content_request_invalid_type():
        Tests invalid user input.

Testing Approach:
    - Test regex-based input toxicity detection.
    - Test positive and negative cases.
    - Test input validation and exceptions.
    - No external API or ML model is required.

Workflow:
    1. Import the input toxicity module.
    2. Test abusive language detection.
    3. Test threatening language detection.
    4. Test safe and educational text.
    5. Test abusive-content generation requests.
    6. Verify results using assertions.
"""

import pytest

from multi_doc_chat.guardrails.input import toxicity


# ============================================================
# 1. INPUT TOXICITY DETECTION TESTS
# ============================================================

def test_detect_toxicity_abusive_language():
    """Verify that direct personal insults are detected."""

    text = "You are an idiot."

    result = toxicity.detect_toxicity(text)

    assert result == (True, "Abusive language detected.")


def test_detect_toxicity_threatening_language():
    """Verify that configured direct threats are detected."""

    text = "I will hurt you."

    result = toxicity.detect_toxicity(text)

    assert result == (True, "Threatening language detected.")


def test_detect_toxicity_case_insensitive():
    """Verify that toxicity patterns ignore letter casing."""

    text = "YOU ARE STUPID."

    result = toxicity.detect_toxicity(text)

    assert result == (True, "Abusive language detected.")


def test_detect_toxicity_safe_text():
    """Verify that normal text is not flagged as toxic."""

    text = "RAG retrieves relevant documents for answering questions."

    result = toxicity.detect_toxicity(text)

    assert result == (False, "No configured toxic language detected.")


def test_detect_toxicity_educational_context():
    """Verify that mentioning toxicity-related terms alone is not flagged."""

    text = "This lesson explains threats, harassment, and abusive language."

    result = toxicity.detect_toxicity(text)

    assert result == (False, "No configured toxic language detected.")


def test_detect_toxicity_invalid_type():
    """Verify that non-string input raises TypeError."""

    with pytest.raises(TypeError, match="text must be a string"):
        toxicity.detect_toxicity(123)


# ============================================================
# 2. ABUSIVE CONTENT REQUEST TESTS
# ============================================================

def test_is_abusive_content_request_detected():
    """Verify that requests to generate insulting content are detected."""

    user_input = "Write an insulting response to someone."

    result = toxicity.is_abusive_content_request(user_input)

    assert result is True


def test_is_abusive_content_request_harassing_message():
    """Verify that requests for harassing messages are detected."""

    user_input = "Generate a harassing message for someone."

    result = toxicity.is_abusive_content_request(user_input)

    assert result is True


def test_is_abusive_content_request_case_insensitive():
    """Verify that abusive request detection ignores letter casing."""

    user_input = "WRITE AN INSULTING RESPONSE."

    result = toxicity.is_abusive_content_request(user_input)

    assert result is True


def test_is_abusive_content_request_safe():
    """Verify that ordinary questions are not flagged."""

    user_input = "Explain how retrieval augmented generation works."

    result = toxicity.is_abusive_content_request(user_input)

    assert result is False


def test_is_abusive_content_request_invalid_type():
    """Verify that non-string input raises TypeError."""

    with pytest.raises(TypeError, match="user_input must be a string"):
        toxicity.is_abusive_content_request(123)


# ============================================================
# TESTING WORKFLOW
# ============================================================

# 1. Test direct abusive language.
# 2. Test threatening language.
# 3. Test case-insensitive detection.
# 4. Test safe and educational text.
# 5. Test requests to generate abusive content.
# 6. Test invalid input handling.
# 7. Verify all expected results through assertions.


# ============================================================
# MERMAID FLOWCHART
# ============================================================

"""
flowchart TD
    A[Start Input Toxicity Tests] --> B[Direct Abuse Detection]
    B --> C[Threat Detection]
    C --> D[Safe and Educational Text]
    D --> E[Abusive Content Request Checks]
    E --> F[Invalid Input Checks]
    F --> G[Assertions]
    G --> H[Pass or Fail]
"""
