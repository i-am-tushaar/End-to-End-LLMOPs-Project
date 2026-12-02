
"""
Module: pii_detection.py

Purpose:
This module detects Personally Identifiable Information (PII) in text
used by the Multi-Document RAG application.

PII is information that can identify or help identify an individual.
Exposing this information unnecessarily can create privacy risks.

Responsibilities:
1. Detect email addresses.
2. Detect phone numbers.
3. Detect Aadhaar-like identity numbers.
4. Detect PAN identity numbers.
5. Detect recognizable, explicitly labelled home addresses.
6. Provide a combined function to detect supported PII types.

Main Functions:
- detect_emails(): Finds email addresses.
- detect_phone_numbers(): Finds phone-number-like values.
- detect_aadhaar(): Finds Aadhaar-like numbers.
- detect_pan(): Finds PAN-like identity numbers.
- detect_identity_numbers(): Finds supported identity numbers.
- detect_addresses(): Finds recognizable labelled addresses.
- detect_pii(): Detects all supported PII types together.

Dependency:
This module uses Python's built-in re module for pattern matching.

Note:
Detection is based on recognizable text patterns. It does not verify
whether an identity number is genuine or belongs to a specific person.

Address detection is limited to recognizable labelled formats.
Unlabelled, incomplete, unusual, or multilingual addresses may not
be detected. False positives are also possible.
"""

import re
from typing import Dict, List


# Detects common email address formats.
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)


# Detects 12-digit Aadhaar-like numbers.
# Supports continuous digits, spaces, and hyphens.
AADHAAR_PATTERN = re.compile(
    r"(?<!\d)(?:\d{4}[\s-]?){2}\d{4}(?!\d)"
)


# Detects common Indian PAN-like formats:
# Five letters, four digits, and one letter.
PAN_PATTERN = re.compile(
    r"\b[A-Z]{5}\d{4}[A-Z]\b",
    re.IGNORECASE,
)


# Detects phone-number-like sequences containing 10 to 15 digits.
# Supports an optional plus sign and common separators.
PHONE_PATTERN = re.compile(
    r"(?<!\w)\+?\d(?:[\s().-]*\d){9,14}(?!\w)"
)


# Detects recognizable addresses when explicitly labelled.
# Examples:
# Address: 24 Park Street, Lucknow, Uttar Pradesh
# Home Address: Flat 12, Gomti Nagar, Lucknow
ADDRESS_PATTERN = re.compile(
    r"\b(?:home\s+address|residential\s+address|address)"
    r"\s*[:\-]\s*([^\n;]{8,180})",
    re.IGNORECASE,
)


def _validate_text(text: str) -> None:
    """
    Description:
        Validates the input before performing PII detection.

        This helper ensures that the supplied content is a string.
        All public detection functions use it to maintain consistent
        input validation.

    Args:
        text (str): Text that needs to be inspected.

    Returns:
        None: Returns nothing when the input is valid.

    Raises:
        TypeError: If the supplied input is not a string.
    """

    if not isinstance(text, str):
        raise TypeError("text must be a string")


def detect_emails(text: str) -> List[str]:
    """
    Description:
        Finds common email address formats in the supplied text.

        Examples include:
        - john@gmail.com
        - support@example.com

    Args:
        text (str): Text that needs to be scanned.

    Returns:
        List[str]: All detected email addresses.

    Raises:
        TypeError: If the input is not a string.
    """

    _validate_text(text)

    return EMAIL_PATTERN.findall(text)


def detect_aadhaar(text: str) -> List[str]:
    """
    Description:
        Finds Aadhaar-like 12-digit identity numbers.

        It supports numbers written continuously or separated
        into groups using spaces or hyphens.

    Args:
        text (str): Text that needs to be scanned.

    Returns:
        List[str]: Detected Aadhaar-like values.

    Raises:
        TypeError: If the input is not a string.
    """

    _validate_text(text)

    return AADHAAR_PATTERN.findall(text)


def detect_pan(text: str) -> List[str]:
    """
    Description:
        Finds values matching the common Indian PAN format.

        A PAN-like value contains:
        - Five letters
        - Four digits
        - One final letter

        This function checks the format only. It does not verify
        the identity number against an official database.

    Args:
        text (str): Text that needs to be scanned.

    Returns:
        List[str]: Detected PAN-like values.

    Raises:
        TypeError: If the input is not a string.
    """

    _validate_text(text)

    return PAN_PATTERN.findall(text)


def detect_identity_numbers(text: str) -> List[str]:
    """
    Description:
        Detects the supported identity-number formats together.

        Currently supported:
        - Aadhaar-like 12-digit numbers.
        - PAN-like Indian identity numbers.

    Args:
        text (str): Text that needs to be scanned.

    Returns:
        List[str]: Detected identity-number values.

    Raises:
        TypeError: If the input is not a string.
    """

    _validate_text(text)

    return detect_aadhaar(text) + detect_pan(text)


def detect_phone_numbers(text: str) -> List[str]:
    """
    Description:
        Finds phone-number-like sequences containing 10 to 15 digits.

        It supports common separators, including spaces, brackets,
        dots, and hyphens.

        Aadhaar-like and PAN-like identity numbers are masked before
        phone detection to reduce duplicate or incorrect matches.

    Args:
        text (str): Text that needs to be scanned.

    Returns:
        List[str]: Detected phone-number-like values.

    Raises:
        TypeError: If the input is not a string.
    """

    _validate_text(text)

    masked_text = AADHAAR_PATTERN.sub(
        lambda match: " " * len(match.group()),
        text,
    )

    masked_text = PAN_PATTERN.sub(
        lambda match: " " * len(match.group()),
        masked_text,
    )

    return PHONE_PATTERN.findall(masked_text)


def detect_addresses(text: str) -> List[str]:
    """
    Description:
        Finds recognizable home or residential addresses when
        they are introduced by labels such as:
        - Address:
        - Home Address:
        - Residential Address:

        This provides basic address detection for labelled text.

        It does not reliably identify unlabelled addresses or
        every possible international address format.

    Args:
        text (str): Text that needs to be scanned.

    Returns:
        List[str]: Detected address text following supported labels.

    Raises:
        TypeError: If the input is not a string.
    """

    _validate_text(text)

    addresses = ADDRESS_PATTERN.findall(text)

    return [address.strip() for address in addresses]


def detect_pii(text: str) -> Dict[str, List[str]]:
    """
    Description:
        Detects all supported PII categories in one function call.

        This is the main detection function used by other modules,
        particularly output_safety.py.

        It returns detected values grouped by their PII category.

    Args:
        text (str): Text that needs to be scanned for personal information.

    Returns:
        Dict[str, List[str]]: A dictionary containing:
            - emails
            - phone_numbers
            - aadhaar_numbers
            - pan_numbers
            - identity_numbers
            - addresses

        The identity_numbers field combines Aadhaar-like and PAN-like
        values. Those values are also available under their individual
        category keys.

    Raises:
        TypeError: If the input is not a string.

    Example:
        detect_pii(
            "Email: john@gmail.com, Phone: 9876543210, "
            "ID: 1234 5678 9012, PAN: ABCDE1234F, "
            "Address: 24 Park Street, Lucknow"
        )

        Output:
        {
            'emails': ['john@gmail.com'],
            'phone_numbers': ['9876543210'],
            'aadhaar_numbers': ['1234 5678 9012'],
            'pan_numbers': ['ABCDE1234F'],
            'identity_numbers': ['1234 5678 9012', 'ABCDE1234F'],
            'addresses': ['24 Park Street, Lucknow']
        }
    """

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



# =============================================================================
# PII DETECTION - WORKFLOW & FLOWCHART
# =============================================================================
#
# NUMBERED WORKFLOW:
#
# 1. detect_pii() receives the text that needs to be checked for personal
#    information.
#
# 2. _validate_text() checks whether the input is a valid string.
#
# 3. Individual detection functions use predefined regex patterns to
#    identify emails, phone numbers, Aadhaar-like numbers, and PAN numbers.
#
# 4. Phone detection masks Aadhaar and PAN values first to reduce
#    duplicate or incorrect phone-number matches.
#
# 5. detect_addresses() searches for recognizable addresses introduced
#    by labels such as Address, Home Address, or Residential Address.
#
# 6. detect_identity_numbers() combines the detected Aadhaar and PAN values.
#
# 7. detect_pii() combines all detection results into a dictionary
#    containing separate lists for each supported PII category.
#
# 8. The calling module, such as output_safety.py, uses these results
#    to identify and redact sensitive information.
#
# ASCII FLOWCHART:
#
#                       Input Text
#                           |
#                           v
#                      detect_pii()
#                           |
#                           v
#                     Validate Input
#                           |
#                           v
#                    Regex Detection
#                           |
#          +----------------+----------------+
#          |        |        |       |        |
#        Email    Phone   Aadhaar   PAN    Address
#          |        |        |       |        |
#          |        v        |       |        |
#          |   Mask Aadhaar  |       |        |
#          |    and PAN      |       |        |
#          |        |        |       |        |
#          +--------+--------+-------+--------+
#                           |
#                           v
#                  Combine Detection Results
#                           |
#                           v
#                   Return PII Dictionary
#                           |
#                           v
#                Used by Output Safety Module
#
# IMPORTANT NOTES:
#
# - Detection uses Python regex patterns, not ML or an LLM.
# - Identity numbers are checked by format only, not officially verified.
# - Address detection supports recognizable labelled formats only.
# - False positives and missed detections are possible.
#
# =============================================================================