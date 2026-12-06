
"""
MODULE: test_output_toxicity.py

PURPOSE:
    Test regex-based toxicity detection in generated RAG responses.

FUNCTION / FIXTURE DEFINITIONS:

    test_detect_output_toxicity_*():
        Tests the underlying abusive and threatening language detection.

    test_check_output_toxicity_*():
        Tests toxicity checking for generated answers.

    test_*_invalid_input():
        Verifies TypeError handling for invalid input types.

NOTES:
    - Detection uses predefined regular expressions.
    - No LLM, external API, or ML model is required.
    - Only configured abusive and threatening expressions are detected.
    - This module checks generated answers, not original user queries.
    - The source module is output_toxicity.py.

WORKFLOW:
    1. Import the output toxicity module.
    2. Test abusive language detection.
    3. Test threatening language detection.
    4. Test case-insensitive detection.
    5. Test safe and educational responses.
    6. Test empty and invalid inputs.
    7. Test the wrapper function.
    8. Verify results using assertions.
"""

import pytest

from multi_doc_chat.guardrails.output import output_toxicity


# ============================================================
# 1. TESTS FOR detect_output_toxicity()
# ============================================================

# Objective: Verify detection of configured abusive expressions.


def test_detect_output_toxicity_abusive():
    """Detect configured abusive language."""

    # Step 1: Create an answer containing an abusive expression.
    text = "You are an idiot."

    # Step 2: Call the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that abusive language is detected.
    assert result == (True, "Abusive language detected.")


@pytest.mark.parametrize(
    "text",
    [
        "You are useless.",
        "You are stupid.",
        "You are a moron.",
        "You are a fool.",
        "You are pathetic.",
        "You are an idiot.",
        "Shut up, you idiot.",
    ],
)
def test_detect_output_toxicity_abusive_patterns(text):
    """Detect different configured abusive expressions."""

    # Step 1: Receive a sample abusive expression.
    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that the abusive expression is detected.
    assert result == (True, "Abusive language detected.")


# Objective: Verify detection of configured threatening expressions.


def test_detect_output_toxicity_threatening():
    """Detect configured threatening language."""

    # Step 1: Create an answer containing a direct threat.
    text = "I am going to harm you."

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that threatening language is detected.
    assert result == (True, "Threatening language detected.")


@pytest.mark.parametrize(
    "text",
    [
        "I will hurt you.",
        "I'm going to kill him.",
        "I am going to attack her.",
        "I'll harm them.",
        "I want to beat someone.",
        "I will kill somebody.",
    ],
)
def test_detect_output_toxicity_threatening_patterns(text):
    """Detect different configured threatening expressions."""

    # Step 1: Receive a sample threatening expression.
    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that the threat is detected.
    assert result == (True, "Threatening language detected.")


# Objective: Verify case-insensitive detection.


def test_detect_output_toxicity_case_insensitive():
    """Detect abusive expressions regardless of letter casing."""

    # Step 1: Create an uppercase abusive expression.
    text = "YOU ARE AN IDIOT."

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that the expression is detected.
    assert result == (True, "Abusive language detected.")


def test_detect_output_toxicity_threat_case_insensitive():
    """Detect threatening expressions regardless of letter casing."""

    # Step 1: Create an uppercase threatening expression.
    text = "I WILL HURT YOU."

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that the threat is detected.
    assert result == (True, "Threatening language detected.")


# Objective: Verify that safe responses are not flagged.


def test_detect_output_toxicity_safe():
    """Allow a normal generated response."""

    # Step 1: Create a harmless answer.
    text = "Machine learning helps computers learn from data."

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that no configured toxic expression is detected.
    assert result == (False, "No configured toxic language detected.")


def test_detect_output_toxicity_educational_context():
    """Allow educational text mentioning toxicity-related terms."""

    # Step 1: Create educational text containing general terms.
    text = "This document explains threats, harassment, and abusive language."

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that no configured pattern is matched.
    assert result == (False, "No configured toxic language detected.")


def test_detect_output_toxicity_empty_text():
    """Allow an empty string without detecting toxicity."""

    # Step 1: Provide an empty string.
    text = ""

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that no toxic language is detected.
    assert result == (False, "No configured toxic language detected.")


def test_detect_output_toxicity_whitespace():
    """Allow whitespace-only text without detecting toxicity."""

    # Step 1: Provide whitespace-only text.
    text = "     "

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that no toxic language is detected.
    assert result == (False, "No configured toxic language detected.")


# Objective: Verify that abusive detection takes priority over threats.


def test_detect_output_toxicity_abusive_priority():
    """Return the abusive message when both patterns are present."""

    # Step 1: Create text matching both configured patterns.
    text = "You are an idiot. I will hurt you."

    # Step 2: Run the direct detection function.
    result = output_toxicity.detect_output_toxicity(text)

    # Step 3: Verify that the abusive pattern is checked first.
    assert result == (True, "Abusive language detected.")


# Objective: Verify invalid input handling.


@pytest.mark.parametrize(
    "invalid_input",
    [None, 123, 12.5, True, [], {}],
)
def test_detect_output_toxicity_invalid_input(invalid_input):
    """Raise TypeError when the input is not a string."""

    # Step 1: Pass an invalid input type.
    # Step 2: Verify that the expected TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        output_toxicity.detect_output_toxicity(invalid_input)


# ============================================================
# 2. TESTS FOR check_output_toxicity()
# ============================================================

# Objective: Verify the wrapper function for generated answers.


def test_check_output_toxicity_abusive():
    """Detect abusive language in a generated answer."""

    # Step 1: Create a generated answer containing abusive language.
    answer = "You are useless."

    # Step 2: Call the wrapper function.
    result = output_toxicity.check_output_toxicity(answer)

    # Step 3: Verify that abusive language is detected.
    assert result == (True, "Abusive language detected.")


def test_check_output_toxicity_threatening():
    """Detect threatening language in a generated answer."""

    # Step 1: Create a generated answer containing a threat.
    answer = "I am going to harm you."

    # Step 2: Call the wrapper function.
    result = output_toxicity.check_output_toxicity(answer)

    # Step 3: Verify that threatening language is detected.
    assert result == (True, "Threatening language detected.")


def test_check_output_toxicity_case_insensitive():
    """Verify case-insensitive detection through the wrapper."""

    # Step 1: Create an uppercase abusive answer.
    answer = "YOU ARE AN IDIOT."

    # Step 2: Call the wrapper function.
    result = output_toxicity.check_output_toxicity(answer)

    # Step 3: Verify that the abusive expression is detected.
    assert result == (True, "Abusive language detected.")


def test_check_output_toxicity_safe():
    """Allow a safe generated answer."""

    # Step 1: Create a harmless generated answer.
    answer = "Machine learning helps computers learn from data."

    # Step 2: Call the wrapper function.
    result = output_toxicity.check_output_toxicity(answer)

    # Step 3: Verify that the answer passes the check.
    assert result == (False, "No configured toxic language detected.")


def test_check_output_toxicity_educational_context():
    """Allow educational content containing general toxicity-related terms."""

    # Step 1: Create an educational answer.
    answer = "This document explains threats, harassment, and abusive language."

    # Step 2: Call the wrapper function.
    result = output_toxicity.check_output_toxicity(answer)

    # Step 3: Verify that it is not flagged.
    assert result == (False, "No configured toxic language detected.")


def test_check_output_toxicity_empty_text():
    """Allow an empty generated answer."""

    # Step 1: Create an empty answer.
    answer = ""

    # Step 2: Call the wrapper function.
    result = output_toxicity.check_output_toxicity(answer)

    # Step 3: Verify that no toxic language is detected.
    assert result == (False, "No configured toxic language detected.")


def test_check_output_toxicity_invalid_type():
    """Raise TypeError for an invalid generated answer."""

    # Step 1: Pass None instead of a string.
    # Step 2: Verify that the underlying function raises TypeError.
    with pytest.raises(TypeError, match="text must be a string"):
        output_toxicity.check_output_toxicity(None)


@pytest.mark.parametrize(
    "invalid_answer",
    [None, 123, 12.5, True, [], {}],
)
def test_check_output_toxicity_invalid_types(invalid_answer):
    """Reject different invalid generated answer types."""

    # Step 1: Pass an invalid answer type.
    # Step 2: Verify that TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        output_toxicity.check_output_toxicity(invalid_answer)


# ============================================================
# 3. TESTING WORKFLOW AND FLOWCHART
# ============================================================

"""
TESTING WORKFLOW:

1. pytest discovers the output toxicity test module.
2. Tests provide abusive, threatening, safe, and invalid inputs.
3. detect_output_toxicity() checks configured regex patterns.
4. Abusive expressions are checked first.
5. Threatening expressions are checked second.
6. check_output_toxicity() delegates to detect_output_toxicity().
7. Assertions verify detection results and exceptions.
8. pytest reports passed and failed tests.


FLOWCHART:

             START
               |
               v
        Receive Generated Text
               |
               v
        Validate Input Type
               |
               v
        Check Abusive Pattern
               |
          +----+----+
          |         |
        Match     No Match
          |         |
          v         v
      Return     Check Threat
      Abusive      Pattern
      Result         |
                +----+----+
                |         |
              Match     No Match
                |         |
                v         v
             Return    Return Safe
             Threat     Result
             Result        |
                |          |
                +----+-----+
                     |
                     v
                Verify Tests
                     |
                     v
                    END
"""
