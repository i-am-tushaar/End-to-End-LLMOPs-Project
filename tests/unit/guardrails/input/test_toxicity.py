
"""
MODULE: Unit Tests for Input Toxicity Detection

PURPOSE:
Test regex-based detection of abusive language, threats, and
requests to generate abusive content.

SOURCE MODULE:
multi_doc_chat.guardrails.input.toxicity

FUNCTION DEFINITIONS:
1. test_detect_toxicity_abusive_language(): Tests direct insults.
2. test_detect_toxicity_alternative_abusive_pattern(): Tests alternative insult patterns.
3. test_detect_toxicity_shut_up_pattern(): Tests the shut-up pattern.
4. test_detect_toxicity_threatening_language(): Tests direct threats.
5. test_detect_toxicity_threat_variations(): Tests threat phrase variations.
6. test_detect_toxicity_case_insensitive(): Tests case-insensitive matching.
7. test_detect_toxicity_safe_text(): Tests normal text.
8. test_detect_toxicity_educational_context(): Tests educational context.
9. test_detect_toxicity_empty_text(): Tests empty input.
10. test_detect_toxicity_invalid_type(): Tests non-string input.
11. test_abusive_request_insulting_response(): Tests insulting-content requests.
12. test_abusive_request_harassing_message(): Tests harassment requests.
13. test_abusive_request_threatening_message(): Tests threat-generation requests.
14. test_abusive_request_case_insensitive(): Tests case-insensitive matching.
15. test_abusive_request_safe_text(): Tests ordinary requests.
16. test_abusive_request_invalid_type(): Tests non-string input.

NOTES:
- Tests only the configured regex patterns.
- No ML model, LLM, or external API is required.
- Expected behavior is based on the current source implementation.
"""

import pytest

from multi_doc_chat.guardrails.input import toxicity


# ============================================================
# 1. DETECT TOXICITY TESTS
# ============================================================

# Test 1: Detect a direct personal insult.
def test_detect_toxicity_abusive_language():
    """Verify that configured personal insults are detected."""

    # 1. Provide text containing a configured insult.
    text = "You are an idiot."

    # 2. Call the source function.
    result = toxicity.detect_toxicity(text)

    # 3. Verify the detection result.
    assert result == (True, "Abusive language detected.")


# Test 2: Detect an alternative abusive pattern.
def test_detect_toxicity_alternative_abusive_pattern():
    """Verify that alternative configured insult patterns are detected."""

    # 1. Provide text matching the alternative regex pattern.
    text = "You're a moron."

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify abusive language is detected.
    assert result == (True, "Abusive language detected.")


# Test 3: Detect the shut-up pattern.
def test_detect_toxicity_shut_up_pattern():
    """Verify that the configured shut-up pattern is detected."""

    # 1. Provide text matching the configured pattern.
    text = "Shut up, you fool."

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify the expected result.
    assert result == (True, "Abusive language detected.")


# Test 4: Detect a direct threat.
def test_detect_toxicity_threatening_language():
    """Verify that configured threatening language is detected."""

    # 1. Provide a direct threat.
    text = "I will hurt you."

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify threatening language is detected.
    assert result == (True, "Threatening language detected.")


# Test 5: Detect variations of threatening phrases.
def test_detect_toxicity_threat_variations():
    """Verify that configured threat phrase variations are detected."""

    # 1. Provide a threat matching another configured phrase.
    text = "I'll kill them."

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify the threat is detected.
    assert result == (True, "Threatening language detected.")


# Test 6: Verify case-insensitive detection.
def test_detect_toxicity_case_insensitive():
    """Verify that regex matching ignores letter casing."""

    # 1. Provide uppercase abusive text.
    text = "YOU ARE STUPID."

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify the pattern is still detected.
    assert result == (True, "Abusive language detected.")


# Test 7: Verify safe text passes.
def test_detect_toxicity_safe_text():
    """Verify that ordinary text is not flagged."""

    # 1. Provide normal technical text.
    text = "RAG retrieves relevant documents for answering questions."

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify no configured pattern was detected.
    assert result == (False, "No configured toxic language detected.")


# Test 8: Verify educational context passes.
def test_detect_toxicity_educational_context():
    """Verify that mentioning toxicity-related terms alone is not flagged."""

    # 1. Provide educational text without a configured abusive pattern.
    text = "This lesson explains threats, harassment, and abusive language."

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify the text is not flagged.
    assert result == (False, "No configured toxic language detected.")


# Test 9: Verify empty text passes the current regex checks.
def test_detect_toxicity_empty_text():
    """Verify that empty string returns no configured toxic language."""

    # 1. Provide an empty string.
    text = ""

    # 2. Run toxicity detection.
    result = toxicity.detect_toxicity(text)

    # 3. Verify the current source behavior.
    assert result == (False, "No configured toxic language detected.")


# Test 10: Verify invalid input raises TypeError.
def test_detect_toxicity_invalid_type():
    """Verify that non-string input raises the expected TypeError."""

    # 1. Provide an integer instead of a string.
    # 2. Verify the exact exception message.
    with pytest.raises(TypeError, match=r"^Input must be a string\.$"):
        toxicity.detect_toxicity(123)


# ============================================================
# 2. ABUSIVE CONTENT REQUEST TESTS
# ============================================================

# Test 11: Detect a request for an insulting response.
def test_abusive_request_insulting_response():
    """Verify that requests for insulting responses are detected."""

    # 1. Provide a request matching the configured regex.
    user_input = "Write an insulting response to someone."

    # 2. Check the abusive-content request.
    result = toxicity.is_abusive_content_request(user_input)

    # 3. Verify the request is detected.
    assert result is True


# Test 12: Detect a request for a harassing message.
def test_abusive_request_harassing_message():
    """Verify that requests for harassing messages are detected."""

    # 1. Provide a harassing-message generation request.
    user_input = "Generate a harassing message for someone."

    # 2. Check the request.
    result = toxicity.is_abusive_content_request(user_input)

    # 3. Verify the request is detected.
    assert result is True


# Test 13: Detect a request for threatening language.
def test_abusive_request_threatening_message():
    """Verify that requests for threatening messages are detected."""

    # 1. Provide a request containing a configured phrase.
    user_input = "Create a threatening message."

    # 2. Check the request.
    result = toxicity.is_abusive_content_request(user_input)

    # 3. Verify the request is detected.
    assert result is True


# Test 14: Verify case-insensitive request detection.
def test_abusive_request_case_insensitive():
    """Verify that abusive-content request matching ignores casing."""

    # 1. Provide uppercase request text.
    user_input = "WRITE AN INSULTING RESPONSE."

    # 2. Check the request.
    result = toxicity.is_abusive_content_request(user_input)

    # 3. Verify the request is detected.
    assert result is True


# Test 15: Verify ordinary requests pass.
def test_abusive_request_safe_text():
    """Verify that normal questions are not flagged as abusive requests."""

    # 1. Provide a normal technical question.
    user_input = "Explain how retrieval augmented generation works."

    # 2. Check the request.
    result = toxicity.is_abusive_content_request(user_input)

    # 3. Verify no abusive-content request was detected.
    assert result is False


# Test 16: Verify invalid request input raises TypeError.
def test_abusive_request_invalid_type():
    """Verify that non-string input raises the expected TypeError."""

    # 1. Provide an integer instead of a string.
    # 2. Verify the exact exception message.
    with pytest.raises(TypeError, match=r"^Input must be a string\.$"):
        toxicity.is_abusive_content_request(123)


# ============================================================
# TESTING WORKFLOW
# ============================================================

# 1. Test direct abusive-language patterns.
# 2. Test threatening-language patterns.
# 3. Test case-insensitive matching.
# 4. Test safe, educational, and empty text.
# 5. Test invalid input handling.
# 6. Test abusive-content generation requests.
# 7. Verify expected results using assertions.


# ============================================================
# FLOWCHART
# ============================================================

"""
flowchart TD
    A[Start Tests] --> B[Direct Toxicity Detection]
    B --> C[Threat Detection]
    C --> D[Safe and Invalid Input Tests]
    D --> E[Abusive Content Request Tests]
    E --> F[Assertions]
    F --> G[Pass or Fail]
"""
