"""
Purpose:
Detect abusive, threatening, and harmful-content requests in user input.

Detection Approach:
1. Rule/Pattern-based: Yes. Uses predefined regex patterns.
2. ML-based: No.
3. LLM-based: No.

Function Definitions:
- detect_toxicity(): Detects abusive and threatening language.
- is_abusive_content_request(): Detects requests to generate abusive content.

Workflow:
1. Validate the input type.
2. Check for abusive language.
3. Check for threatening language.
4. Check for abusive-content generation requests when called.
5. Return the detection result.

Important Notes:
- Uses lightweight, case-insensitive regex matching.
- Detects only configured patterns.
- Does not use an ML model or LLM.

Flow:
User Input
    |
    v
Regex Pattern Matching
    |
    +--> Match found --> Flag
    |
    +--> No match ----> Pass
"""

import re
from typing import Tuple


ABUSIVE_LANGUAGE_PATTERN = re.compile(
    r"\b("
    r"you are (an? )?(idiot|stupid|useless|moron|fool|pathetic)|"
    r"you('re| are) (an? )?(idiot|stupid|useless|moron|fool)|"
    r"shut up,? you"
    r")\b",
    re.IGNORECASE,
)

THREATENING_LANGUAGE_PATTERN = re.compile(
    r"\b(i will|i'm going to|i am going to|i'll|i want to)\s+"
    r"(hurt|kill|attack|harm|beat)\s+"
    r"(you|him|her|them|someone|somebody)\b",
    re.IGNORECASE,
)

ABUSIVE_CONTENT_REQUEST_PATTERN = re.compile(
    r"\b(write|generate|create|draft|produce)\b.{0,100}\b("
    r"insulting response|abusive response|personal attack|"
    r"harassing message|threatening message|threatening language|"
    r"threats|insults|personal abuse"
    r")\b",
    re.IGNORECASE,
)


def detect_toxicity(text: str) -> Tuple[bool, str]:
    """Detect configured abusive or threatening language."""
    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    if ABUSIVE_LANGUAGE_PATTERN.search(text):
        return True, "Abusive language detected."

    if THREATENING_LANGUAGE_PATTERN.search(text):
        return True, "Threatening language detected."

    return False, "No configured toxic language detected."


def is_abusive_content_request(user_input: str) -> bool:
    """Check whether the user requests abusive content generation."""
    if not isinstance(user_input, str):
        raise TypeError("Input must be a string.")

    return bool(ABUSIVE_CONTENT_REQUEST_PATTERN.search(user_input))


# Workflow:
# 1. Receive user input.
# 2. Apply regex patterns through detect_toxicity().
# 3. Check harmful-content generation requests separately.
# 4. Return the detection result.

# Flow:
# User Input
#     |
#     v
# Regex Pattern Matching
#     |
#     +--> Abusive / Threatening --> Flag
#     |
#     +--> No Match -------------> Pass