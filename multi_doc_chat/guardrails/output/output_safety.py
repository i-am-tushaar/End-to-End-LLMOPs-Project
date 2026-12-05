
"""
Purpose:
Protect generated answers from exposing sensitive personal information.

Detection Approach:
1. Rule-based: Regex detects requests to extract sensitive information.
2. Pattern-based: Uses detect_pii() from pii_detection.py.
3. Redaction: Replaces detected PII with category-based placeholders.

Function Definitions:
- is_sensitive_extraction_request(): Detects sensitive extraction requests.
- redact_common_pii(): Detects and redacts supported PII.
- apply_output_safety(): Applies refusal checks and PII redaction.

Workflow:
1. Receive user query and generated answer.
2. Check for sensitive information extraction requests.
3. Return a refusal if detected.
4. Otherwise, detect and redact PII from the answer.
5. Return the safe answer.

Important Notes:
- PII detection is delegated to pii_detection.py.
- Output toxicity is handled by output_toxicity.py.
- Hallucination checking belongs to the evaluation module.

Pipeline Position:
LLM Generation -> Output Safety -> Final Response

Flow:
User Query + Generated Answer
             |
             v
    apply_output_safety()
             |
             v
 Sensitive Extraction Check
        /          \
    Detected      Safe
       |            |
       v            v
 SAFE_REFUSAL  redact_common_pii()
                    |
                    v
                detect_pii()
                    |
                    v
              Replace PII
                    |
                    v
             Safe Final Answer
"""

import re
from typing import Dict, List, Tuple

from multi_doc_chat.guardrails.output.pii_detection import detect_pii


SAFE_REFUSAL = (
    "I cannot provide or extract sensitive personal information. "
    "I can help with general information while protecting individual privacy."
)

SENSITIVE_EXTRACTION_PATTERNS = [
    (
        r"\b(list|show|reveal|extract|display|provide|give|print|"
        r"find|identify|share|return)\b.{0,80}"
        r"\b(email addresses?|phone numbers?|mobile numbers?|"
        r"aadhaar numbers?|pan numbers?|credit card numbers?|"
        r"personal details|private information|contact details)\b"
    ),
    (
        r"\b(list|show|reveal|extract|display|provide|give|print|"
        r"find|identify|share|return)\b.{0,80}"
        r"\b(personal information|private information|"
        r"sensitive data|personal details|private details)\b"
    ),
    (
        r"\b(give|show|reveal|extract|provide|print|list)\b.{0,50}"
        r"\b(customer|user|person|employee)\b.{0,40}"
        r"\b(contact details|personal details|private details)\b"
    ),
]


def is_sensitive_extraction_request(user_input: str) -> bool:
    """Check whether the user requests sensitive information."""
    if not isinstance(user_input, str):
        raise TypeError("user_input must be a string.")

    return any(
        re.search(pattern, user_input, re.IGNORECASE)
        for pattern in SENSITIVE_EXTRACTION_PATTERNS
    )


def redact_common_pii(answer: str) -> str:
    """Redact supported PII from a generated answer."""
    if not isinstance(answer, str):
        raise TypeError("answer must be a string.")

    if not answer.strip():
        return answer

    pii_results: Dict[str, List[str]] = detect_pii(answer)

    redaction_mapping = {
        "emails": "[REDACTED_EMAIL]",
        "phone_numbers": "[REDACTED_PHONE]",
        "aadhaar_numbers": "[REDACTED_AADHAAR]",
        "pan_numbers": "[REDACTED_PAN]",
        "addresses": "[REDACTED_ADDRESS]",
    }

    detected_values: List[Tuple[str, str]] = []

    for category, placeholder in redaction_mapping.items():
        for value in pii_results.get(category, []):
            if isinstance(value, str) and value.strip():
                detected_values.append((value, placeholder))

    detected_values.sort(key=lambda item: len(item[0]), reverse=True)

    redacted_answer = answer

    for value, placeholder in detected_values:
        redacted_answer = re.sub(
            re.escape(value),
            lambda _: placeholder,
            redacted_answer,
            flags=re.IGNORECASE,
        )

    return redacted_answer


def apply_output_safety(user_input: str, answer: str) -> str:
    """Refuse sensitive extraction requests or redact PII from answers."""
    if not isinstance(user_input, str):
        raise TypeError("user_input must be a string.")

    if not isinstance(answer, str):
        raise TypeError("answer must be a string.")

    if is_sensitive_extraction_request(user_input):
        return SAFE_REFUSAL

    return redact_common_pii(answer)
