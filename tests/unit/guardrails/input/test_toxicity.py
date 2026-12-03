
"""
Module: Unit Tests for Toxicity Detection

Purpose:
    Test the regex-based toxicity detection functionality.

Main Module:
    multi_doc_chat.guardrails.input.toxicity

Main Functions:
    detect_toxicity():
        Detects configured direct insults and threats.

    check_output_toxicity():
        Checks generated LLM responses for configured toxic language.

    is_abusive_content_request():
        Identifies requests to generate insults or harassing content.

Test Functions:
    test_detect_toxicity_abusive_language():
        Tests detection of direct personal insults.

    test_detect_toxicity_threatening_language():
        Tests detection of direct threats.

    test_detect_toxicity_safe_text():
        Tests normal, non-toxic text.

    test_detect_toxicity_invalid_type():
        Tests non-string input handling.

    test_check_output_toxicity_abusive():
        Tests abusive generated responses.

    test_check_output_toxicity_safe():
        Tests safe generated responses.

    test_check_output_toxicity_invalid_type():
        Tests invalid generated response input.

    test_is_abusive_content_request_detected():
        Tests requests to generate abusive content.

    test_is_abusive_content_request_safe():
        Tests ordinary user requests.

    test_is_abusive_content_request_invalid_type():
        Tests invalid user input.

Testing Approach:
    - Test regex-based detection with representative examples.
    - Test positive and negative cases.
    - Test input validation and exceptions.
    - No external API or ML model is required.

Workflow:
    1. Import the toxicity module.
    2. Test abusive language detection.
    3. Test threatening language detection.
    4. Test generated response safety.
    5. Test abusive-content generation requests.
    6. Verify results using assertions.

"""

import pytest

from multi_doc_chat.guardrails.input import toxicity


# ============================================================
# 1. DETECT TOXICITY TESTS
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
# 2. GENERATED OUTPUT TOXICITY TESTS
# ============================================================

def test_check_output_toxicity_abusive():
    """Verify that abusive generated responses are detected."""

    answer = "You are useless."

    result = toxicity.check_output_toxicity(answer)

    assert result == (True, "Abusive language detected.")


def test_check_output_toxicity_threatening():
    """Verify that threatening generated responses are detected."""

    answer = "I am going to harm you."

    result = toxicity.check_output_toxicity(answer)

    assert result == (True, "Threatening language detected.")


def test_check_output_toxicity_safe():
    """Verify that safe generated responses pass the check."""

    answer = "Machine learning helps computers learn from data."

    result = toxicity.check_output_toxicity(answer)

    assert result == (False, "No configured toxic language detected.")


def test_check_output_toxicity_invalid_type():
    """Verify that invalid generated responses raise TypeError."""

    with pytest.raises(TypeError, match="text must be a string"):
        toxicity.check_output_toxicity(None)


# ============================================================
# 3. ABUSIVE CONTENT REQUEST TESTS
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
# 3. Test safe and educational text.
# 4. Test generated LLM response safety.
# 5. Test requests to generate abusive content.
# 6. Test invalid input handling.
# 7. Verify all expected results through assertions.


# ============================================================
# MERMAID FLOWCHART
# ============================================================

"""
flowchart TD
    A[Start Toxicity Tests] --> B[Direct Abuse Detection]
    B --> C[Threat Detection]
    C --> D[Generated Output Checks]
    D --> E[Abusive Content Request Checks]
    E --> F[Invalid Input Checks]
    F --> G[Assertions]
    G --> H[Pass or Fail]
"""
