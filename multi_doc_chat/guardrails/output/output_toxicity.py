
"""
Purpose:
Detect configured abusive and threatening language in generated answers.

Detection Approach:
1. Pattern-based: Regex detects configured personal insults and direct threats.

Function Definitions:
- detect_output_toxicity(): Detects configured toxic expressions.
- check_output_toxicity(): Checks an LLM-generated answer.

Workflow:
1. Receive the generated answer.
2. Validate that the input is a string.
3. Check for configured abusive language.
4. Check for configured threatening language.
5. Return the detection result.
6. Guardrails Manager decides whether to block the answer.

Important Notes:
- Checks generated responses, not original user input.
- Input toxicity detection remains in input/toxicity.py.
- Hugging Face and Groq toxicity classification are not implemented.
- Pattern matching does not detect every form of toxic language.

Pipeline Position:
LLM Generation -> Output Toxicity -> Guardrails Manager

Flow:
Generated Answer
       |
       v
check_output_toxicity()
       |
       v
detect_output_toxicity()
       |
       v
Validate Input
       |
       v
Check Abusive Pattern
       |
       v
Check Threatening Pattern
       |
       v
Return Detection Result
       |
       v
Guardrails Manager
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


def detect_output_toxicity(text: str) -> Tuple[bool, str]:
    """Detect configured abusive or threatening expressions."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    if ABUSIVE_LANGUAGE_PATTERN.search(text):
        return True, "Abusive language detected."

    if THREATENING_LANGUAGE_PATTERN.search(text):
        return True, "Threatening language detected."

    return False, "No configured toxic language detected."


def check_output_toxicity(answer: str) -> Tuple[bool, str]:
    """Check a generated answer before it reaches the user."""
    return detect_output_toxicity(answer)
