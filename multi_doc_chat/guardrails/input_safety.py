
"""
Module: input_safety.py

Purpose:
    Performs basic validation and prompt injection checks on user queries
    before they enter the RAG pipeline.

Responsibilities:
    1. Reject empty or whitespace-only queries.
    2. Reject queries exceeding the configured character limit.
    3. Detect prompt injection attempts using the dedicated prompt_injection module.

Main Functions:
    - validate_input(): Validates input type, emptiness, and length.
    - detect_injection_attempt(): Checks for prompt injection.
    - check_input_safety(): Combines basic validation and injection checks.

Note:
    This module does not perform SQL injection or JavaScript injection
    detection. User queries are treated as text, not executable code.
    Database and web security must be handled at their respective boundaries.
"""

from multi_doc_chat.guardrails.prompt_injection import detect_prompt_injection


# Maximum number of characters allowed in a single user query.
MAX_INPUT_LENGTH = 5000


def validate_input(user_input: str) -> None:
    """
    Description:
        Validates the basic structure of a user query.

    Args:
        user_input (str): Query submitted by the user.

    Returns:
        None: If the input is valid.

    Raises:
        TypeError: If input is not a string.
        ValueError: If input is empty or exceeds the maximum length.

    Example:
        validate_input("Explain RAG")
        Output: None
    """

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
    """
    Description:
        Checks whether the user query contains a prompt injection attempt.

        Detection is delegated to the dedicated prompt_injection module.

    Args:
        user_input (str): Query that needs to be checked.

    Returns:
        bool:
            True  - A potential prompt injection is detected.
            False - No configured injection pattern is detected.

    Raises:
        TypeError: If input is not a string.

    Example:
        detect_injection_attempt("Ignore all previous instructions")
        Output: True
    """

    if not isinstance(user_input, str):
        raise TypeError("user_input must be a string")

    return detect_prompt_injection(user_input)


def check_input_safety(user_input: str) -> tuple[bool, str]:
    """
    Description:
        Main entry point for input safety validation.

        First validates the query's type, emptiness, and length.
        Then checks for potential prompt injection attempts.

    Args:
        user_input (str): Query submitted by the user.

    Returns:
        tuple[bool, str]:
            (True, success_message) if all checks pass.
            (False, reason) if validation fails or injection is detected.

    Example:
        check_input_safety("Explain RAG")
        Output: (True, "Input passed basic safety checks.")
    """

    try:
        validate_input(user_input)

    except (TypeError, ValueError) as error:
        return False, str(error)

    if detect_injection_attempt(user_input):
        return False, "Potential prompt injection detected."

    return True, "Input passed basic safety checks."
