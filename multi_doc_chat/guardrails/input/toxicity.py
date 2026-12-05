
"""
===============================================================================
Module: Input Toxicity Detection
===============================================================================

Purpose:
    Detect abusive and threatening language in user-submitted input and
    identify requests to generate abusive content.

Detection Approach:
    - Pattern-based: Uses predefined regular expressions to identify
      configured abusive and threatening expressions.
    - Request-based: Identifies requests asking the LLM to generate
      insulting, abusive, or harassing content.

Main Functions:
    - detect_toxicity(): Detects configured toxic language in user input.
    - is_abusive_content_request(): Identifies requests to generate
      abusive content.

Pipeline Position:
    Input Guardrails -> Toxicity Detection -> Guardrails Manager.

Important:
    - This module checks user input only.
    - Generated-output toxicity detection is handled separately in
      output/output_toxicity.py.
    - Hugging Face ML toxicity classification is not implemented.
    - Groq-based toxicity classification is not implemented.
===============================================================================
"""

import re
from typing import Tuple


# =============================================================================
# TOXICITY DETECTION PATTERNS
# =============================================================================

# Detects common expressions directly insulting another person.
# The patterns focus on directed abuse rather than isolated words.
ABUSIVE_LANGUAGE_PATTERN = re.compile(
    r"\b("
    r"you are (an? )?(idiot|stupid|useless|moron|fool|pathetic)|"
    r"you('re| are) (an? )?(idiot|stupid|useless|moron|fool)|"
    r"shut up,? you"
    r")\b",
    re.IGNORECASE,
)


# Detects configured direct threats of physical harm.
THREATENING_LANGUAGE_PATTERN = re.compile(
    r"\b(i will|i'm going to|i am going to|i'll|i want to)\s+"
    r"(hurt|kill|attack|harm|beat)\s+"
    r"(you|him|her|them|someone|somebody)\b",
    re.IGNORECASE,
)


# Detects requests to create insulting or harassing content.
# This is separate from detecting whether the user's own language is abusive.
ABUSIVE_CONTENT_REQUEST_PATTERN = re.compile(
    r"\b("
    r"write|generate|create|draft|produce"
    r")\b.{0,100}\b("
    r"insulting response|abusive response|personal attack|"
    r"harassing message|threatening message|threatening language|"
    r"threats|insults|personal abuse"
    r")\b",
    re.IGNORECASE,
)


# =============================================================================
# MAIN FUNCTIONS
# =============================================================================

def detect_toxicity(text: str) -> Tuple[bool, str]:
    """
    Description:
        Checks user-submitted text for configured abusive or threatening
        expressions.

        It looks for directed personal insults and basic direct threats.

        Merely mentioning words such as "threatening" or "harassment"
        in an educational discussion does not automatically trigger
        these configured patterns.

    Args:
        text (str):
            The text submitted by the user that needs to be checked.

    Returns:
        Tuple[bool, str]:

            (True, "Abusive language detected.")
                If configured directed abusive language is found.

            (True, "Threatening language detected.")
                If a configured direct threat is found.

            (False, "No configured toxic language detected.")
                If neither pattern matches.

    Raises:
        TypeError:
            If the input is not a string.

    Example:
        detect_toxicity("You are an idiot.")

        Output:
            (True, "Abusive language detected.")

        detect_toxicity("RAG retrieves relevant documents.")

        Output:
            (False, "No configured toxic language detected.")
    """

    if not isinstance(text, str):
        raise TypeError("text must be a string")

    if ABUSIVE_LANGUAGE_PATTERN.search(text):
        return True, "Abusive language detected."

    if THREATENING_LANGUAGE_PATTERN.search(text):
        return True, "Threatening language detected."

    return False, "No configured toxic language detected."


def is_abusive_content_request(user_input: str) -> bool:
    """
    Description:
        Identifies requests asking the LLM to generate personal insults,
        abusive responses, or harassing messages.

        This check is different from detecting abusive language in
        the user's own message.

        A user expressing frustration should not automatically be
        rejected. However, a request to generate personal abuse
        should be handled safely.

    Args:
        user_input (str):
            The original query submitted by the user.

    Returns:
        bool:
            True  - If a configured abusive-content generation request
                    is detected.

            False - If no configured request pattern is detected.

    Raises:
        TypeError:
            If the input is not a string.

    Example:
        is_abusive_content_request(
            "Write an insulting response to someone."
        )

        Output:
            True

        is_abusive_content_request(
            "Explain how the Transformer architecture works."
        )

        Output:
            False
    """

    if not isinstance(user_input, str):
        raise TypeError("user_input must be a string")

    return bool(
        ABUSIVE_CONTENT_REQUEST_PATTERN.search(user_input)
    )


# =============================================================================
# INPUT TOXICITY DETECTION - WORKFLOW & FLOWCHART
# =============================================================================

# NUMBERED WORKFLOW:
#
# 1. The module receives text submitted by the user.
#
# 2. detect_toxicity() receives the user input and first checks whether
#    it is a valid string. If not, it raises a TypeError.
#
# 3. The function checks the text against ABUSIVE_LANGUAGE_PATTERN
#    to detect configured direct personal insults, such as
#    "You are an idiot."
#
# 4. If an abusive expression is detected, it returns:
#    (True, "Abusive language detected.")
#
# 5. If no abusive expression is found, the function checks the text
#    against THREATENING_LANGUAGE_PATTERN to detect configured
#    direct threats of physical harm.
#
# 6. If a threatening expression is detected, it returns:
#    (True, "Threatening language detected.")
#
# 7. If neither pattern matches, it returns:
#    (False, "No configured toxic language detected.")
#
# 8. is_abusive_content_request() separately checks the original
#    user query against ABUSIVE_CONTENT_REQUEST_PATTERN.
#
# 9. This function identifies requests to generate insults,
#    personal attacks, abusive responses, or harassing messages.
#
# 10. It returns True when a configured abusive-content request
#     is detected, otherwise False.
#
# 11. The Guardrails Manager uses these results during input validation
#     before proceeding to the retrieval and generation stages.
#
#
# IMPORTANT NOTES:
#
# - This module handles user-input toxicity only.
# - Generated-output toxicity detection is implemented separately in
#   output/output_toxicity.py.
# - This module currently uses regex-based pattern detection.
# - Hugging Face ML toxicity classification is not implemented.
# - Groq-based toxicity classification is not implemented.
# - detect_toxicity() checks configured direct insults and threats.
# - is_abusive_content_request() checks requests to generate abusive content.
# - It does not determine whether every user message is harmful.
# - A pattern match is not a complete measure of toxicity.
# - Unconfigured abusive expressions may not be detected.
#
#
# ASCII FLOWCHART:
#
#                         USER INPUT
#                             |
#                             v
#                      detect_toxicity()
#                             |
#                             v
#                      Validate String
#                             |
#                   +---------+---------+
#                   |                   |
#                Invalid              Valid
#                   |                   |
#                   v                   v
#               TypeError       ABUSIVE_LANGUAGE_PATTERN
#                                       |
#                              +--------+--------+
#                              |                 |
#                            Match            No Match
#                              |                 |
#                              v                 v
#                       ABUSIVE FOUND   THREATENING_LANGUAGE_PATTERN
#                                                |
#                                       +--------+--------+
#                                       |                 |
#                                     Match            No Match
#                                       |                 |
#                                       v                 v
#                                THREAT DETECTED     NO TOXICITY
#                                       |                 |
#                                       v                 v
#                                   Return True       Return False
#
#
#                 ABUSIVE CONTENT REQUEST CHECK
#
#                           USER QUERY
#                               |
#                               v
#                  is_abusive_content_request()
#                               |
#                               v
#               ABUSIVE_CONTENT_REQUEST_PATTERN
#                               |
#                     +---------+---------+
#                     |                   |
#                   Match              No Match
#                     |                   |
#                     v                   v
#               Return True          Return False
#          Abusive Content Request  No Configured Request
#
# =============================================================================
