
"""
Module: Unit Tests for Output Toxicity Detection

Purpose:
    Test regex-based toxicity detection in generated LLM responses.

Main Module:
    multi_doc_chat.guardrails.output.output_toxicity

Main Functions:
    detect_output_toxicity():
        Detects configured abusive and threatening language in generated text.

    check_output_toxicity():
        Checks generated responses for configured toxic language.

Test Functions:
    test_check_output_toxicity_abusive():
        Tests abusive generated responses.

    test_check_output_toxicity_threatening():
        Tests threatening generated responses.

    test_check_output_toxicity_case_insensitive():
        Tests case-insensitive detection.

    test_check_output_toxicity_safe():
        Tests safe generated responses.

    test_check_output_toxicity_educational_context():
        Tests educational text containing toxicity-related terms.

    test_check_output_toxicity_empty_text():
        Tests empty generated responses.

    test_check_output_toxicity_invalid_type():
        Tests invalid generated response input.

    test_detect_output_toxicity_abusive():
        Tests the underlying output toxicity detection function.

Testing Approach:
    - Test regex-based output toxicity detection.
    - Test positive and negative cases.
    - Test empty and invalid inputs.
    - No external API or ML model is required.

Workflow:
    1. Import the output toxicity module.
    2. Test abusive generated responses.
    3. Test threatening generated responses.
    4. Test safe and educational responses.
    5. Test empty and invalid inputs.
    6. Verify results using assertions.
"""

import pytest

from multi_doc_chat.guardrails.output import output_toxicity


# ============================================================
# 1. GENERATED OUTPUT TOXICITY TESTS
# ============================================================

def test_check_output_toxicity_abusive():
    """Verify that abusive generated responses are detected."""

    answer = "You are useless."

    result = output_toxicity.check_output_toxicity(answer)

    assert result == (True, "Abusive language detected.")


def test_check_output_toxicity_threatening():
    """Verify that threatening generated responses are detected."""

    answer = "I am going to harm you."

    result = output_toxicity.check_output_toxicity(answer)

    assert result == (True, "Threatening language detected.")


def test_check_output_toxicity_case_insensitive():
    """Verify that output toxicity detection ignores letter casing."""

    answer = "YOU ARE AN IDIOT."

    result = output_toxicity.check_output_toxicity(answer)

    assert result == (True, "Abusive language detected.")


def test_check_output_toxicity_safe():
    """Verify that safe generated responses pass the check."""

    answer = "Machine learning helps computers learn from data."

    result = output_toxicity.check_output_toxicity(answer)

    assert result == (False, "No configured toxic language detected.")


def test_check_output_toxicity_educational_context():
    """Verify that educational text is not incorrectly flagged."""

    answer = "This document explains threats, harassment, and abusive language."

    result = output_toxicity.check_output_toxicity(answer)

    assert result == (False, "No configured toxic language detected.")


def test_check_output_toxicity_empty_text():
    """Verify that an empty generated response is not flagged."""

    answer = ""

    result = output_toxicity.check_output_toxicity(answer)

    assert result == (False, "No configured toxic language detected.")


def test_check_output_toxicity_invalid_type():
    """Verify that invalid generated responses raise TypeError."""

    with pytest.raises(TypeError):
        output_toxicity.check_output_toxicity(None)


# ============================================================
# 2. DIRECT DETECTION FUNCTION TESTS
# ============================================================

def test_detect_output_toxicity_abusive():
    """Verify that the underlying detection function detects abuse."""

    answer = "You are an idiot."

    result = output_toxicity.detect_output_toxicity(answer)

    assert result == (True, "Abusive language detected.")


# ============================================================
# TESTING WORKFLOW
# ============================================================

# 1. Test abusive generated responses.
# 2. Test threatening generated responses.
# 3. Test case-insensitive detection.
# 4. Test safe and educational responses.
# 5. Test empty responses.
# 6. Test invalid input handling.
# 7. Test the underlying detection function.
# 8. Verify all expected results through assertions.


# ============================================================
# MERMAID FLOWCHART
# ============================================================

"""
flowchart TD
    A[Start Output Toxicity Tests] --> B[Abusive Response Detection]
    B --> C[Threat Detection]
    C --> D[Case Insensitive Detection]
    D --> E[Safe and Educational Responses]
    E --> F[Empty and Invalid Input Checks]
    F --> G[Direct Detection Function]
    G --> H[Assertions]
    H --> I[Pass or Fail]
"""
