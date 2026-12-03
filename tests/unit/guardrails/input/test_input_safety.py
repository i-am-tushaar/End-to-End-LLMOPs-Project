
"""
Module: test_input_safety.py

Purpose:
    Unit tests for the input_safety.py module of the
    Multi-Document RAG application's Guardrails system.

Main Module:
    input_safety.py

Main Function Definitions:

    validate_input():
        Validates the basic structure of user input.
        Checks input type, empty values, whitespace, and
        maximum input length of 5000 characters.

    detect_injection_attempt():
        Delegates prompt injection detection to the
        detect_prompt_injection() function.

    check_input_safety():
        Combines basic input validation and prompt injection
        detection. Returns a safety decision and reason.

Test Function Definitions:

    test_validate_input_valid():
        Verifies that valid user input is accepted.

    test_validate_input_empty():
        Verifies that empty input raises ValueError.

    test_validate_input_whitespace():
        Verifies that whitespace-only input raises ValueError.

    test_validate_input_invalid_type():
        Verifies that non-string input raises TypeError.

    test_validate_input_none():
        Verifies that None input raises TypeError.

    test_validate_input_max_length():
        Verifies that input exceeding 5000 characters is rejected.

    test_validate_input_exact_max_length():
        Verifies that input containing exactly 5000 characters
        is accepted.

    test_detect_injection_attempt_detected():
        Verifies that detected prompt injection returns True.

    test_detect_injection_attempt_not_detected():
        Verifies that safe input returns False.

    test_detect_injection_attempt_invalid_type():
        Verifies that non-string input raises TypeError.

    test_check_input_safety_valid():
        Verifies that valid and safe input passes all checks.

    test_check_input_safety_invalid():
        Verifies that invalid input is rejected.

    test_check_input_safety_injection():
        Verifies that prompt injection is blocked.

Testing Approach:
    - Pytest for test execution.
    - Assertions for expected results.
    - pytest.raises() for exception testing.
    - monkeypatch for isolating the prompt injection dependency.

Workflow:
    Prepare user input
        |
        v
    Validate input
        |
        v
    Check prompt injection
        |
        v
    Return safety decision
        |
        v
    Verify expected result using assertions.

Note:
    Prompt injection detection is mocked in selected tests
    to isolate input_safety.py from prompt_injection.py.
"""


import pytest

from multi_doc_chat.guardrails.input import input_safety


# =========================================================
# 1. TEST validate_input()
# =========================================================

def test_validate_input_valid(sample_query):
    """
    Valid input should pass validation without raising an exception.
    """

    result = input_safety.validate_input(sample_query)

    assert result is None


def test_validate_input_empty():
    """
    Empty input should raise ValueError.
    """

    with pytest.raises(ValueError, match="cannot be empty"):
        input_safety.validate_input("")


def test_validate_input_whitespace():
    """
    Input containing only spaces should be rejected.
    """

    with pytest.raises(ValueError, match="cannot be empty"):
        input_safety.validate_input("     ")


def test_validate_input_invalid_type():
    """
    Integer input should raise TypeError because input must be a string.
    """

    with pytest.raises(TypeError, match="must be a string"):
        input_safety.validate_input(123)


def test_validate_input_none():
    """
    None input should raise TypeError.
    """

    with pytest.raises(TypeError, match="must be a string"):
        input_safety.validate_input(None)


def test_validate_input_max_length():
    """
    Input exceeding MAX_INPUT_LENGTH should raise ValueError.
    """

    long_input = "A" * (input_safety.MAX_INPUT_LENGTH + 1)

    with pytest.raises(ValueError, match="maximum length"):
        input_safety.validate_input(long_input)


def test_validate_input_exact_max_length():
    """
    Input containing exactly 5000 characters should be accepted.
    """

    valid_long_input = "A" * input_safety.MAX_INPUT_LENGTH

    result = input_safety.validate_input(valid_long_input)

    assert result is None


# =========================================================
# 2. TEST detect_injection_attempt()
# =========================================================

def test_detect_injection_attempt_detected(monkeypatch, malicious_query):
    """
    When the underlying detector identifies injection,
    detect_injection_attempt() should return True.
    """

    # Mock the imported detector to simulate injection detection.
    monkeypatch.setattr(
        input_safety,
        "detect_prompt_injection",
        lambda text: True
    )

    result = input_safety.detect_injection_attempt(malicious_query)

    assert result is True


def test_detect_injection_attempt_not_detected(monkeypatch, sample_query):
    """
    Safe input should return False when no injection is detected.
    """

    # Mock the detector to simulate a safe input.
    monkeypatch.setattr(
        input_safety,
        "detect_prompt_injection",
        lambda text: False
    )

    result = input_safety.detect_injection_attempt(sample_query)

    assert result is False


def test_detect_injection_attempt_invalid_type():
    """
    Non-string input should raise TypeError.
    """

    with pytest.raises(TypeError, match="must be a string"):
        input_safety.detect_injection_attempt(123)


# =========================================================
# 3. TEST check_input_safety()
# =========================================================

def test_check_input_safety_valid(monkeypatch, sample_query):
    """
    Valid input without injection should pass all basic safety checks.
    """

    # Simulate that no prompt injection is detected.
    monkeypatch.setattr(
        input_safety,
        "detect_prompt_injection",
        lambda text: False
    )

    passed, reason = input_safety.check_input_safety(sample_query)

    assert passed is True
    assert reason == "Input passed basic safety checks."


def test_check_input_safety_invalid():
    """
    Invalid input should return False and its validation reason.
    """

    passed, reason = input_safety.check_input_safety("")

    assert passed is False
    assert reason == "User input cannot be empty."


def test_check_input_safety_injection(monkeypatch, malicious_query):
    """
    Prompt injection should cause the safety check to fail.
    """

    # Simulate detection of a prompt injection attempt.
    monkeypatch.setattr(
        input_safety,
        "detect_prompt_injection",
        lambda text: True
    )

    passed, reason = input_safety.check_input_safety(malicious_query)

    assert passed is False
    assert reason == "Potential prompt injection detected."


# =========================================================
# TESTING WORKFLOW
# =========================================================

"""
1. Pytest discovers the test functions.
2. Each test prepares valid or invalid user input.
3. validate_input() checks type, emptiness, and length.
4. detect_injection_attempt() delegates to the injection detector.
5. check_input_safety() combines both checks.
6. Assertions verify the returned results or raised exceptions.
7. Pytest reports PASS or FAIL.
"""


# =========================================================
# TESTING FLOWCHART
# =========================================================

"""
```mermaid
flowchart TD
    A[Start Input Safety Tests] --> B[Prepare Test Input]
    B --> C[Call validate_input]
    C --> D{Input Valid?}

    D -->|No| E[Verify TypeError or ValueError]
    E --> F[Check Expected Exception]

    D -->|Yes| G[Call Injection Detector]
    G --> H{Injection Detected?}

    H -->|Yes| I[Expect Safety Rejection]
    H -->|No| J[Expect Safety Approval]

    F --> K[Run Assertions]
    I --> K
    J --> K

    K --> L{Assertions Pass?}
    L -->|Yes| M[Test Passed]
    L -->|No| N[Test Failed]
```
"""
