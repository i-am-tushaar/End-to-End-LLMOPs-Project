"""
Module: input_safety.py

Purpose:
    Validates user queries and detects prompt-injection attempts
    before document retrieval.

Function Definitions:
    validate_input(user_input):
        Checks input type, empty input, and maximum length.
        Raises TypeError or ValueError if validation fails.

    detect_injection_attempt(user_input):
        Delegates prompt-injection detection to prompt_injection.py.
        Returns True if an injection attempt is detected, otherwise False.

    check_input_safety(user_input):
        Coordinates input validation and injection detection.
        Returns a tuple containing the validation status and message.

Workflow:
    Guardrails Manager
        -> check_input_safety()
        -> validate_input()
        -> detect_injection_attempt()
        -> Allow or Block.

Important Notes:
    - Maximum input length: 5000 characters.
    - Injection patterns are maintained in prompt_injection.py.
    - No toxicity, ML, or LLM-based checks are performed here.
    - Guardrails Manager uses the result to control RAG execution.
"""

from .prompt_injection import detect_prompt_injection


MAX_INPUT_LENGTH = 5000


def validate_input(user_input: str) -> None:
    """Validate input type, emptiness, and maximum length."""

    if not isinstance(user_input, str):
        raise TypeError("user_input must be a string")

    if not user_input.strip():
        raise ValueError("User input cannot be empty.")

    if len(user_input) > MAX_INPUT_LENGTH:
        raise ValueError(
            f"User input exceeds the maximum length of "
            f"{MAX_INPUT_LENGTH} characters."
        )


def detect_injection_attempt(user_input: str) -> bool:
    """Delegate prompt-injection detection to prompt_injection.py."""

    if not isinstance(user_input, str):
        raise TypeError("user_input must be a string")

    return detect_prompt_injection(user_input)


def check_input_safety(user_input: str) -> tuple[bool, str]:
    """Run basic validation and prompt-injection checks."""

    try:
        validate_input(user_input)
    except (TypeError, ValueError) as error:
        return False, str(error)

    if detect_injection_attempt(user_input):
        return False, "Potential prompt injection detected."

    return True, "Input passed basic safety checks."


# WORKFLOW:
#
# 1. Guardrails Manager calls check_input_safety().
# 2. validate_input() checks type, empty input, and length.
# 3. detect_injection_attempt() checks for prompt injection.
# 4. Invalid or malicious input is blocked.
# 5. Valid input proceeds to query rewriting.


# FLOWCHART:
#
#       User Query
#            |
#            v
#    check_input_safety()
#            |
#            v
#     validate_input()
#            |
#            v
#    Input Valid?
#       /       \
#     No         Yes
#     |           |
#   BLOCK         v
#          detect_injection_attempt()
#                  |
#             Detected?
#              /     \
#            Yes      No
#             |        |
#           BLOCK    ALLOW
#                      |
#                      v
#                Query Rewriting