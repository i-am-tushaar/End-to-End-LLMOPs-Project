
"""
Module: test_pii_detection.py

Purpose:
    Unit tests for the pii_detection.py module.

    These tests verify that the Multi-Document RAG application can
    identify supported Personally Identifiable Information (PII)
    using predefined regular-expression patterns.

Main Module:
    multi_doc_chat.guardrails.output.pii_detection

Main Functions Under Test:

    _validate_text(text):
        Validates that the supplied input is a string.

    detect_emails(text):
        Detects common email address formats.

    detect_aadhaar(text):
        Detects 12-digit Aadhaar-like numbers in continuous,
        space-separated, or hyphen-separated formats.

    detect_pan(text):
        Detects PAN-like numbers containing five letters,
        four digits, and one final letter.

    detect_identity_numbers(text):
        Combines Aadhaar-like and PAN-like identity numbers.

    detect_phone_numbers(text):
        Detects phone-number-like sequences containing
        10 to 15 digits.

    detect_addresses(text):
        Detects recognizable addresses introduced by labels
        such as Address, Home Address, or Residential Address.

    detect_pii(text):
        Detects all supported PII categories and returns
        the results in a dictionary.

Main Class:
    None. This module contains standalone functions.

Testing Approach:
    - pytest for test execution.
    - Parametrized tests for multiple input variations.
    - No real LLM, ML model, or external API is required.
    - Tests use the actual regex implementation.

Test Coverage:
    1. Input validation.
    2. Email detection.
    3. Aadhaar detection.
    4. PAN detection.
    5. Identity-number detection.
    6. Phone-number detection.
    7. Address detection.
    8. Combined PII detection.
    9. Duplicate detection prevention.
    10. Invalid input handling.
"""

import pytest

from multi_doc_chat.guardrails.output import pii_detection


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def sample_email_text():
    """Provide text containing email addresses."""

    return (
        "Contact john@gmail.com or support@example.com "
        "for assistance."
    )


@pytest.fixture
def sample_identity_text():
    """Provide text containing Aadhaar and PAN-like values."""

    return (
        "Aadhaar: 1234 5678 9012. "
        "PAN: ABCDE1234F."
    )


@pytest.fixture
def sample_phone_text():
    """Provide text containing phone-number-like values."""

    return (
        "Contact: 9876543210, "
        "+91 98765 43210, "
        "and 98765-43210."
    )


@pytest.fixture
def sample_address_text():
    """Provide text containing explicitly labelled addresses."""

    return (
        "Address: 24 Park Street, Lucknow, Uttar Pradesh\n"
        "Home Address: Flat 12, Gomti Nagar, Lucknow"
    )


@pytest.fixture
def sample_complete_text():
    """Provide text containing all supported PII categories."""

    return (
        "Email: john@gmail.com, "
        "Phone: 9876543210, "
        "Aadhaar: 1234 5678 9012, "
        "PAN: ABCDE1234F, "
        "Address: 24 Park Street, Lucknow"
    )


# ============================================================
# Tests for _validate_text()
# ============================================================

def test_validate_text_valid_string():
    """Accept a valid string."""

    result = pii_detection._validate_text("Hello world")

    assert result is None


def test_validate_text_empty_string():
    """Accept an empty string as a valid string input."""

    result = pii_detection._validate_text("")

    assert result is None


@pytest.mark.parametrize(
    "invalid_input",
    [None, 123, 12.5, True, [], {}, set()]
)
def test_validate_text_invalid_input(invalid_input):
    """Raise TypeError for non-string input."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection._validate_text(invalid_input)


# ============================================================
# Tests for detect_emails()
# ============================================================

def test_detect_single_email():
    """Detect one email address."""

    text = "Contact john@gmail.com."

    result = pii_detection.detect_emails(text)

    assert result == ["john@gmail.com"]


def test_detect_multiple_emails(sample_email_text):
    """Detect multiple email addresses."""

    result = pii_detection.detect_emails(sample_email_text)

    assert result == [
        "john@gmail.com",
        "support@example.com"
    ]


def test_detect_email_with_special_characters():
    """Detect common email characters such as dots and plus signs."""

    text = "Contact john.doe+test@example.co.in."

    result = pii_detection.detect_emails(text)

    assert result == ["john.doe+test@example.co.in"]


def test_detect_email_case_preserved():
    """Preserve the original letter case of detected emails."""

    text = "Contact JOHN@EXAMPLE.COM."

    result = pii_detection.detect_emails(text)

    assert result == ["JOHN@EXAMPLE.COM"]


def test_detect_emails_no_match():
    """Return an empty list when no email is present."""

    result = pii_detection.detect_emails(
        "There is no email address here."
    )

    assert result == []


def test_detect_emails_invalid_input():
    """Reject non-string email detection input."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_emails(None)


# ============================================================
# Tests for detect_aadhaar()
# ============================================================

def test_detect_aadhaar_continuous_digits():
    """Detect a continuous 12-digit Aadhaar-like number."""

    text = "Aadhaar: 123456789012"

    result = pii_detection.detect_aadhaar(text)

    assert result == ["123456789012"]


def test_detect_aadhaar_space_separated():
    """Detect an Aadhaar-like number separated by spaces."""

    text = "Aadhaar: 1234 5678 9012"

    result = pii_detection.detect_aadhaar(text)

    assert result == ["1234 5678 9012"]


def test_detect_aadhaar_hyphen_separated():
    """Detect an Aadhaar-like number separated by hyphens."""

    text = "Aadhaar: 1234-5678-9012"

    result = pii_detection.detect_aadhaar(text)

    assert result == ["1234-5678-9012"]


def test_detect_multiple_aadhaar_numbers():
    """Detect multiple Aadhaar-like numbers."""

    text = (
        "First: 123456789012. "
        "Second: 9876 5432 1098."
    )

    result = pii_detection.detect_aadhaar(text)

    assert result == [
        "123456789012",
        "9876 5432 1098"
    ]


def test_detect_aadhaar_invalid_length():
    """Do not detect numbers with fewer or more than 12 digits."""

    text = "12345678901 and 1234567890123"

    result = pii_detection.detect_aadhaar(text)

    assert result == []


def test_detect_aadhaar_no_match():
    """Return an empty list when no Aadhaar-like value exists."""

    result = pii_detection.detect_aadhaar(
        "No identity number is present."
    )

    assert result == []


def test_detect_aadhaar_invalid_input():
    """Reject non-string Aadhaar detection input."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_aadhaar(123)


# ============================================================
# Tests for detect_pan()
# ============================================================

def test_detect_pan_valid_format():
    """Detect a PAN-like number."""

    text = "PAN: ABCDE1234F"

    result = pii_detection.detect_pan(text)

    assert result == ["ABCDE1234F"]


def test_detect_pan_lowercase():
    """Detect PAN-like values regardless of letter case."""

    text = "PAN: abcde1234f"

    result = pii_detection.detect_pan(text)

    assert result == ["abcde1234f"]


def test_detect_pan_mixed_case():
    """Detect mixed-case PAN-like values."""

    text = "PAN: AbCdE1234f"

    result = pii_detection.detect_pan(text)

    assert result == ["AbCdE1234f"]


def test_detect_multiple_pan_numbers():
    """Detect multiple PAN-like values."""

    text = "ABCDE1234F and PQRST5678G"

    result = pii_detection.detect_pan(text)

    assert result == ["ABCDE1234F", "PQRST5678G"]


@pytest.mark.parametrize(
    "invalid_pan",
    [
        "ABCD1234F",
        "ABCDEF1234F",
        "ABCDE123F",
        "ABCDE12345F",
        "12345ABCDE",
    ]
)
def test_detect_pan_invalid_formats(invalid_pan):
    """Reject values that do not match the PAN pattern."""

    result = pii_detection.detect_pan(invalid_pan)

    assert result == []


def test_detect_pan_no_match():
    """Return an empty list when no PAN-like value exists."""

    result = pii_detection.detect_pan(
        "No PAN number is available."
    )

    assert result == []


def test_detect_pan_invalid_input():
    """Reject non-string PAN detection input."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_pan(None)


# ============================================================
# Tests for detect_identity_numbers()
# ============================================================

def test_detect_identity_numbers_aadhaar_and_pan(
    sample_identity_text
):
    """Detect both Aadhaar-like and PAN-like values."""

    result = pii_detection.detect_identity_numbers(
        sample_identity_text
    )

    assert result == [
        "1234 5678 9012",
        "ABCDE1234F"
    ]


def test_detect_identity_numbers_only_aadhaar():
    """Detect Aadhaar when PAN is absent."""

    result = pii_detection.detect_identity_numbers(
        "Aadhaar: 123456789012"
    )

    assert result == ["123456789012"]


def test_detect_identity_numbers_only_pan():
    """Detect PAN when Aadhaar is absent."""

    result = pii_detection.detect_identity_numbers(
        "PAN: ABCDE1234F"
    )

    assert result == ["ABCDE1234F"]


def test_detect_identity_numbers_no_match():
    """Return an empty list when no identity number is found."""

    result = pii_detection.detect_identity_numbers(
        "No identity numbers here."
    )

    assert result == []


def test_detect_identity_numbers_invalid_input():
    """Reject non-string identity detection input."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_identity_numbers(None)


# ============================================================
# Tests for detect_phone_numbers()
# ============================================================

def test_detect_phone_ten_digits():
    """Detect a 10-digit phone-number-like sequence."""

    result = pii_detection.detect_phone_numbers(
        "Call 9876543210."
    )

    assert result == ["9876543210"]


def test_detect_phone_with_country_code():
    """Detect a phone number with a plus sign and country code."""

    result = pii_detection.detect_phone_numbers(
        "Call +91 98765 43210."
    )

    assert result == ["+91 98765 43210"]


def test_detect_phone_with_hyphens():
    """Detect a phone number containing hyphens."""

    result = pii_detection.detect_phone_numbers(
        "Call 98765-43210."
    )

    assert result == ["98765-43210"]


def test_detect_phone_with_parentheses():
    """Detect a phone number containing parentheses."""

    result = pii_detection.detect_phone_numbers(
        "Call (987) 654-3210."
    )

    assert result == ["987) 654-3210"]


def test_detect_phone_multiple_numbers(sample_phone_text):
    """Detect multiple phone-number-like values."""

    result = pii_detection.detect_phone_numbers(
        sample_phone_text
    )

    assert result == [
        "9876543210",
        "+91 98765 43210",
        "98765-43210"
    ]


def test_detect_phone_masks_aadhaar():
    """Ensure Aadhaar-like numbers are not also detected as phones."""

    text = "Aadhaar: 1234 5678 9012"

    result = pii_detection.detect_phone_numbers(text)

    assert result == []


def test_detect_phone_masks_pan():
    """Ensure PAN-like numbers are not detected as phone numbers."""

    text = "PAN: ABCDE1234F"

    result = pii_detection.detect_phone_numbers(text)

    assert result == []


def test_detect_phone_no_match():
    """Return an empty list when no phone-like value is present."""

    result = pii_detection.detect_phone_numbers(
        "No phone number is available."
    )

    assert result == []


def test_detect_phone_invalid_input():
    """Reject non-string phone detection input."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_phone_numbers(None)


# ============================================================
# Tests for detect_addresses()
# ============================================================

def test_detect_address_label():
    """Detect an address introduced by the Address label."""

    text = "Address: 24 Park Street, Lucknow, Uttar Pradesh"

    result = pii_detection.detect_addresses(text)

    assert result == ["24 Park Street, Lucknow, Uttar Pradesh"]


def test_detect_home_address_label():
    """Detect an address introduced by the Home Address label."""

    text = "Home Address: Flat 12, Gomti Nagar, Lucknow"

    result = pii_detection.detect_addresses(text)

    assert result == ["Flat 12, Gomti Nagar, Lucknow"]


def test_detect_residential_address_label():
    """Detect an address introduced by the Residential Address label."""

    text = "Residential Address: 24 Park Street, Lucknow"

    result = pii_detection.detect_addresses(text)

    assert result == ["24 Park Street, Lucknow"]


def test_detect_address_hyphen_separator():
    """Detect an address when the label uses a hyphen."""

    text = "Address - 24 Park Street, Lucknow"

    result = pii_detection.detect_addresses(text)

    assert result == ["24 Park Street, Lucknow"]


def test_detect_multiple_addresses(sample_address_text):
    """Detect multiple explicitly labelled addresses."""

    result = pii_detection.detect_addresses(sample_address_text)

    assert result == [
        "24 Park Street, Lucknow, Uttar Pradesh",
        "Flat 12, Gomti Nagar, Lucknow"
    ]


def test_detect_address_case_insensitive():
    """Detect address labels regardless of letter case."""

    text = "home address: Flat 12, Gomti Nagar"

    result = pii_detection.detect_addresses(text)

    assert result == ["Flat 12, Gomti Nagar"]


def test_detect_address_stops_at_newline():
    """Ensure address matching does not cross into another line."""

    text = (
        "Address: 24 Park Street, Lucknow\n"
        "Phone: 9876543210"
    )

    result = pii_detection.detect_addresses(text)

    assert result == ["24 Park Street, Lucknow"]


def test_detect_address_stops_at_semicolon():
    """Ensure address matching stops at a semicolon."""

    text = "Address: 24 Park Street, Lucknow; Other details"

    result = pii_detection.detect_addresses(text)

    assert result == ["24 Park Street, Lucknow"]


def test_detect_address_requires_label():
    """Do not detect an unlabelled address."""

    text = "24 Park Street, Lucknow, Uttar Pradesh"

    result = pii_detection.detect_addresses(text)

    assert result == []


def test_detect_address_no_match():
    """Return an empty list when no labelled address exists."""

    result = pii_detection.detect_addresses(
        "No address information is available."
    )

    assert result == []


def test_detect_address_invalid_input():
    """Reject non-string address detection input."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_addresses(None)


# ============================================================
# Tests for detect_pii()
# ============================================================

def test_detect_pii_all_categories(sample_complete_text):
    """Detect all supported PII categories together."""

    result = pii_detection.detect_pii(sample_complete_text)

    assert result["emails"] == ["john@gmail.com"]

    assert result["phone_numbers"] == ["9876543210"]

    assert result["aadhaar_numbers"] == [
        "1234 5678 9012"
    ]

    assert result["pan_numbers"] == ["ABCDE1234F"]

    assert result["identity_numbers"] == [
        "1234 5678 9012",
        "ABCDE1234F"
    ]

    assert result["addresses"] == [
        "24 Park Street, Lucknow"
    ]


def test_detect_pii_dictionary_keys():
    """Verify that all documented result categories are returned."""

    result = pii_detection.detect_pii("No PII is present.")

    assert set(result.keys()) == {
        "emails",
        "phone_numbers",
        "aadhaar_numbers",
        "pan_numbers",
        "identity_numbers",
        "addresses",
    }


def test_detect_pii_empty_text():
    """Return empty lists for every category when text is empty."""

    result = pii_detection.detect_pii("")

    assert result == {
        "emails": [],
        "phone_numbers": [],
        "aadhaar_numbers": [],
        "pan_numbers": [],
        "identity_numbers": [],
        "addresses": [],
    }


def test_detect_pii_no_pii():
    """Return empty detection results for ordinary text."""

    result = pii_detection.detect_pii(
        "Machine learning helps computers learn from data."
    )

    assert all(values == [] for values in result.values())


def test_detect_pii_identity_numbers_consistency(
    sample_identity_text
):
    """Verify that identity_numbers combines Aadhaar and PAN results."""

    result = pii_detection.detect_pii(sample_identity_text)

    expected = (
        result["aadhaar_numbers"] +
        result["pan_numbers"]
    )

    assert result["identity_numbers"] == expected


def test_detect_pii_does_not_duplicate_aadhaar_as_phone():
    """Verify that Aadhaar is not duplicated in phone results."""

    text = "Aadhaar: 1234 5678 9012"

    result = pii_detection.detect_pii(text)

    assert result["aadhaar_numbers"] == [
        "1234 5678 9012"
    ]

    assert result["phone_numbers"] == []


def test_detect_pii_does_not_duplicate_pan_as_phone():
    """Verify that PAN is not duplicated in phone results."""

    text = "PAN: ABCDE1234F"

    result = pii_detection.detect_pii(text)

    assert result["pan_numbers"] == ["ABCDE1234F"]

    assert result["phone_numbers"] == []


def test_detect_pii_invalid_input():
    """Reject non-string input in the combined detection function."""

    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_pii(None)


@pytest.mark.parametrize(
    "invalid_input",
    [123, 12.5, True, [], {}, set()]
)
def test_all_public_functions_reject_invalid_types(invalid_input):
    """Verify consistent input validation across public functions."""

    functions = [
        pii_detection.detect_emails,
        pii_detection.detect_aadhaar,
        pii_detection.detect_pan,
        pii_detection.detect_identity_numbers,
        pii_detection.detect_phone_numbers,
        pii_detection.detect_addresses,
        pii_detection.detect_pii,
    ]

    for function in functions:
        with pytest.raises(TypeError, match="text must be a string"):
            function(invalid_input)


# ============================================================
# Testing Workflow and Flowchart
# ============================================================

"""
TESTING WORKFLOW:

1. pytest starts the PII detection unit tests.

2. Fixtures provide sample text containing different PII categories.

3. Input validation tests verify that only strings are accepted.

4. Individual detector tests verify email, Aadhaar, PAN, phone,
   and address detection.

5. Identity-number tests verify the combination of Aadhaar and PAN.

6. Phone-number tests verify that Aadhaar and PAN are masked
   before phone detection.

7. Combined detection tests verify detect_pii().

8. Assertions check detected values and returned dictionary keys.

9. pytest reports the final test results.


FLOWCHART:

                 START
                   |
                   v
                Input Text
                   |
                   v
             Validate Input
                   |
                   v
              detect_pii()
                   |
          +--------+---------+
          |        |         |
          v        v         v
        Email    Aadhaar    PAN
          |        |         |
          |        +----+----+
          |             |
          |             v
          |        Mask IDs
          |             |
          |             v
          |       Detect Phones
          |
          +----------------------+
                                 |
                                 v
                         Detect Addresses
                                 |
                                 v
                       Combine PII Results
                                 |
                                 v
                        Return Dictionary
                                 |
                                 v
                                END
"""
