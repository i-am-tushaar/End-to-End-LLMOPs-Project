
"""
Purpose:
Detect common Personally Identifiable Information (PII) in text.

Detection Approach:
1. Rule-based: Uses regular expressions to detect supported PII patterns.
2. No ML classifier or LLM is used.

Function Definitions:
- _validate_text(): Validates input.
- detect_emails(): Detects email addresses.
- detect_phone_numbers(): Detects phone-number-like values.
- detect_aadhaar(): Detects Aadhaar-like numbers.
- detect_pan(): Detects PAN-like numbers.
- detect_identity_numbers(): Combines Aadhaar and PAN detection.
- detect_addresses(): Detects labelled addresses.
- detect_pii(): Combines all detection results.

Workflow:
1. Receive text from the calling module.
2. Validate the input.
3. Run individual regex-based detectors.
4. Mask Aadhaar and PAN before phone detection.
5. Combine results into a PII dictionary.
6. Return detected values to the calling module.

Important Notes:
- Identity numbers are checked by format, not officially verified.
- Address detection supports labelled formats only.
- False positives and missed detections are possible.

Pipeline Position:
output_safety.py -> detect_pii() -> PII Detection
-> Return Categories -> Redact Sensitive Values

Flow:
              Input Text
                  |
                  v
              detect_pii()
                  |
                  v
           _validate_text()
                  |
                  v
           Regex Detection
                  |
       +----------+----------+
       |     |     |    |    |
     Email Phone Aadhaar PAN Address
       |     |     |    |    |
       |     v     |    |    |
       |  Mask ID Numbers   |
       +-----+-----+----+----+
                  |
                  v
          PII Result Dictionary
                  |
                  v
          output_safety.py
                  |
                  v
             Redaction
"""

import re
from typing import Dict, List


# PII detection patterns
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

AADHAAR_PATTERN = re.compile(
    r"(?<!\d)(?:\d{4}[\s-]?){2}\d{4}(?!\d)"
)

PAN_PATTERN = re.compile(
    r"\b[A-Z]{5}\d{4}[A-Z]\b",
    re.IGNORECASE,
)

PHONE_PATTERN = re.compile(
    r"(?<!\w)\+?\d(?:[\s().-]*\d){9,14}(?!\w)"
)

ADDRESS_PATTERN = re.compile(
    r"\b(?:home\s+address|residential\s+address|address)"
    r"\s*[:\-]\s*([^\n;]{8,180})",
    re.IGNORECASE,
)


def _validate_text(text: str) -> None:
    """Ensure the input is a string."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")


def detect_emails(text: str) -> List[str]:
    """Detect email addresses."""
    _validate_text(text)
    return EMAIL_PATTERN.findall(text)


def detect_aadhaar(text: str) -> List[str]:
    """Detect Aadhaar-like 12-digit numbers."""
    _validate_text(text)
    return AADHAAR_PATTERN.findall(text)


def detect_pan(text: str) -> List[str]:
    """Detect PAN-like identity numbers."""
    _validate_text(text)
    return PAN_PATTERN.findall(text)


def detect_identity_numbers(text: str) -> List[str]:
    """Detect Aadhaar and PAN numbers together."""
    _validate_text(text)
    return detect_aadhaar(text) + detect_pan(text)


def detect_phone_numbers(text: str) -> List[str]:
    """Detect phone-number-like sequences."""
    _validate_text(text)

    masked_text = AADHAAR_PATTERN.sub(
        lambda match: " " * len(match.group()), text
    )
    masked_text = PAN_PATTERN.sub(
        lambda match: " " * len(match.group()), masked_text
    )

    return PHONE_PATTERN.findall(masked_text)


def detect_addresses(text: str) -> List[str]:
    """Detect recognizable labelled addresses."""
    _validate_text(text)

    return [
        address.strip()
        for address in ADDRESS_PATTERN.findall(text)
    ]


def detect_pii(text: str) -> Dict[str, List[str]]:
    """Detect all supported PII categories."""
    _validate_text(text)

    aadhaar_numbers = detect_aadhaar(text)
    pan_numbers = detect_pan(text)

    return {
        "emails": detect_emails(text),
        "phone_numbers": detect_phone_numbers(text),
        "aadhaar_numbers": aadhaar_numbers,
        "pan_numbers": pan_numbers,
        "identity_numbers": aadhaar_numbers + pan_numbers,
        "addresses": detect_addresses(text),
    }
