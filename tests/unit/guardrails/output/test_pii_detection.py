
"""
MODULE: test_pii_detection.py

PURPOSE:
    Test the rule-based PII detection module used by Output Guardrails.

SOURCE MODULE:
    multi_doc_chat.guardrails.output.pii_detection

FUNCTION DEFINITIONS:
    _validate_text():
        Validates that input is a string.

    detect_emails():
        Detects email addresses.

    detect_aadhaar():
        Detects 12-digit Aadhaar-like numbers.

    detect_pan():
        Detects PAN-like identity numbers.

    detect_identity_numbers():
        Combines Aadhaar and PAN detection.

    detect_phone_numbers():
        Detects phone-like numbers after masking Aadhaar and PAN.

    detect_addresses():
        Detects explicitly labelled addresses.

    detect_pii():
        Combines all PII detection results into a dictionary.

FIXTURES:
    sample_email_text:
        Provides text containing multiple email addresses.

    sample_identity_text:
        Provides Aadhaar and PAN-like values.

    sample_phone_text:
        Provides multiple phone-number formats.

    sample_address_text:
        Provides explicitly labelled addresses.

    sample_complete_text:
        Provides text containing all supported PII categories.

NOTES:
    - Uses pytest and the actual regex implementation.
    - No LLM, ML model, or external API is required.
    - Aadhaar and PAN values are format-checked, not officially verified.
    - Address detection supports labelled addresses only.
    - False positives and missed detections are possible.
"""

import pytest

from multi_doc_chat.guardrails.output import pii_detection


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def sample_email_text():
    """Provide text containing multiple email addresses."""
    return "Contact john@gmail.com or support@example.com for help."


@pytest.fixture
def sample_identity_text():
    """Provide Aadhaar and PAN-like values."""
    return "Aadhaar: 1234 5678 9012. PAN: ABCDE1234F."


@pytest.fixture
def sample_phone_text():
    """Provide text containing different phone-number formats."""
    return "Contact: 9876543210, +91 98765 43210, and 98765-43210."


@pytest.fixture
def sample_address_text():
    """Provide multiple explicitly labelled addresses."""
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
# TESTS: _validate_text()
# ============================================================

# Objective: Verify that input validation accepts strings.

def test_validate_text_valid_string():
    """Accept a valid string input."""
    # 1. Pass a valid string.
    result = pii_detection._validate_text("Hello world")

    # 2. Verify validation completes without returning a value.
    assert result is None


def test_validate_text_empty_string():
    """Accept an empty string as a valid string input."""
    # 1. Pass an empty string.
    result = pii_detection._validate_text("")

    # 2. Verify no exception is raised.
    assert result is None


@pytest.mark.parametrize("invalid_input", [None, 123, 12.5, True, [], {}, set()])
def test_validate_text_invalid_input(invalid_input):
    """Raise TypeError when input is not a string."""
    # 1. Pass a non-string value.
    # 2. Verify the expected validation error.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection._validate_text(invalid_input)


# ============================================================
# TESTS: detect_emails()
# ============================================================

# Objective: Verify email detection using regular expressions.

def test_detect_single_email():
    """Detect one email address."""
    # 1. Prepare text containing one email.
    text = "Contact john@gmail.com."

    # 2. Run email detection.
    result = pii_detection.detect_emails(text)

    # 3. Verify the detected email.
    assert result == ["john@gmail.com"]


def test_detect_multiple_emails(sample_email_text):
    """Detect multiple email addresses."""
    # 1. Use the email fixture.
    # 2. Run email detection.
    result = pii_detection.detect_emails(sample_email_text)

    # 3. Verify both emails are detected.
    assert result == ["john@gmail.com", "support@example.com"]


def test_detect_email_with_special_characters():
    """Detect emails containing dots and plus signs."""
    # 1. Prepare an email with supported special characters.
    text = "Contact john.doe+test@example.co.in."

    # 2. Detect the email.
    result = pii_detection.detect_emails(text)

    # 3. Verify the original email is returned.
    assert result == ["john.doe+test@example.co.in"]


def test_detect_email_case_preserved():
    """Preserve the original case of detected email text."""
    # 1. Prepare an uppercase email.
    text = "Contact JOHN@EXAMPLE.COM."

    # 2. Detect the email.
    result = pii_detection.detect_emails(text)

    # 3. Verify its original case is preserved.
    assert result == ["JOHN@EXAMPLE.COM"]


def test_detect_emails_no_match():
    """Return an empty list when no email exists."""
    # 1. Pass text without an email.
    # 2. Run detection and verify no match.
    assert pii_detection.detect_emails("No email here.") == []


def test_detect_emails_invalid_input():
    """Reject non-string input."""
    # 1. Pass None to the email detector.
    # 2. Verify input validation raises TypeError.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_emails(None)


# ============================================================
# TESTS: detect_aadhaar()
# ============================================================

# Objective: Verify detection of 12-digit Aadhaar-like values.

def test_detect_aadhaar_continuous_digits():
    """Detect a continuous 12-digit number."""
    # 1. Prepare a continuous number.
    text = "Aadhaar: 123456789012"

    # 2. Detect the number.
    result = pii_detection.detect_aadhaar(text)

    # 3. Verify the result.
    assert result == ["123456789012"]


def test_detect_aadhaar_space_separated():
    """Detect an Aadhaar-like number separated by spaces."""
    # 1. Prepare a space-separated number.
    text = "Aadhaar: 1234 5678 9012"

    # 2. Detect the number.
    result = pii_detection.detect_aadhaar(text)

    # 3. Verify the original format is preserved.
    assert result == ["1234 5678 9012"]


def test_detect_aadhaar_hyphen_separated():
    """Detect an Aadhaar-like number separated by hyphens."""
    # 1. Prepare a hyphen-separated number.
    text = "Aadhaar: 1234-5678-9012"

    # 2. Detect the number.
    result = pii_detection.detect_aadhaar(text)

    # 3. Verify the result.
    assert result == ["1234-5678-9012"]


def test_detect_multiple_aadhaar_numbers():
    """Detect multiple Aadhaar-like numbers."""
    # 1. Prepare text containing two numbers.
    text = "First: 123456789012. Second: 9876 5432 1098."

    # 2. Run Aadhaar detection.
    result = pii_detection.detect_aadhaar(text)

    # 3. Verify both numbers are returned.
    assert result == ["123456789012", "9876 5432 1098"]


def test_detect_aadhaar_invalid_length():
    """Reject numbers containing fewer or more than 12 digits."""
    # 1. Prepare numbers with invalid lengths.
    text = "12345678901 and 1234567890123"

    # 2. Run detection.
    result = pii_detection.detect_aadhaar(text)

    # 3. Verify no Aadhaar-like match is returned.
    assert result == []


def test_detect_aadhaar_no_match():
    """Return an empty list when no Aadhaar-like value exists."""
    # 1. Pass ordinary text.
    # 2. Verify no match is returned.
    assert pii_detection.detect_aadhaar("No identity number here.") == []


def test_detect_aadhaar_invalid_input():
    """Reject non-string Aadhaar detection input."""
    # 1. Pass a number instead of a string.
    # 2. Verify TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_aadhaar(123)


# ============================================================
# TESTS: detect_pan()
# ============================================================

# Objective: Verify PAN-like pattern detection.

def test_detect_pan_valid_format():
    """Detect a PAN-like identity number."""
    # 1. Prepare a PAN-like value.
    text = "PAN: ABCDE1234F"

    # 2. Run PAN detection.
    result = pii_detection.detect_pan(text)

    # 3. Verify the detected value.
    assert result == ["ABCDE1234F"]


def test_detect_pan_lowercase():
    """Detect lowercase PAN-like values."""
    # 1. Prepare a lowercase value.
    text = "PAN: abcde1234f"

    # 2. Run detection.
    result = pii_detection.detect_pan(text)

    # 3. Verify the original case is preserved.
    assert result == ["abcde1234f"]


def test_detect_pan_mixed_case():
    """Detect mixed-case PAN-like values."""
    # 1. Prepare a mixed-case value.
    text = "PAN: AbCdE1234f"

    # 2. Run detection.
    result = pii_detection.detect_pan(text)

    # 3. Verify the detected value.
    assert result == ["AbCdE1234f"]


def test_detect_multiple_pan_numbers():
    """Detect multiple PAN-like values."""
    # 1. Prepare text containing two PAN-like values.
    text = "ABCDE1234F and PQRST5678G"

    # 2. Run detection.
    result = pii_detection.detect_pan(text)

    # 3. Verify both values are returned.
    assert result == ["ABCDE1234F", "PQRST5678G"]


@pytest.mark.parametrize(
    "invalid_pan",
    ["ABCD1234F", "ABCDEF1234F", "ABCDE123F", "ABCDE12345F", "12345ABCDE"]
)
def test_detect_pan_invalid_formats(invalid_pan):
    """Reject values that do not match the configured PAN pattern."""
    # 1. Pass a value with an invalid format.
    # 2. Verify no PAN-like value is detected.
    assert pii_detection.detect_pan(invalid_pan) == []


def test_detect_pan_no_match():
    """Return an empty list when no PAN-like value exists."""
    # 1. Pass text without a PAN-like value.
    # 2. Verify no match is returned.
    assert pii_detection.detect_pan("No PAN number is available.") == []


def test_detect_pan_invalid_input():
    """Reject non-string PAN detection input."""
    # 1. Pass None to the detector.
    # 2. Verify TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_pan(None)


# ============================================================
# TESTS: detect_identity_numbers()
# ============================================================

# Objective: Verify combined Aadhaar and PAN detection.

def test_detect_identity_numbers_aadhaar_and_pan(sample_identity_text):
    """Detect Aadhaar and PAN values together."""
    # 1. Use the identity fixture.
    # 2. Run combined identity detection.
    result = pii_detection.detect_identity_numbers(sample_identity_text)

    # 3. Verify Aadhaar and PAN are returned.
    assert result == ["1234 5678 9012", "ABCDE1234F"]


def test_detect_identity_numbers_only_aadhaar():
    """Detect Aadhaar when PAN is absent."""
    # 1. Prepare text containing only Aadhaar.
    # 2. Run combined detection.
    result = pii_detection.detect_identity_numbers("Aadhaar: 123456789012")

    # 3. Verify Aadhaar is returned.
    assert result == ["123456789012"]


def test_detect_identity_numbers_only_pan():
    """Detect PAN when Aadhaar is absent."""
    # 1. Prepare text containing only PAN.
    # 2. Run combined detection.
    result = pii_detection.detect_identity_numbers("PAN: ABCDE1234F")

    # 3. Verify PAN is returned.
    assert result == ["ABCDE1234F"]


def test_detect_identity_numbers_no_match():
    """Return an empty list when no identity number is found."""
    # 1. Pass text without identity numbers.
    # 2. Verify no match is returned.
    assert pii_detection.detect_identity_numbers("No identity numbers.") == []


def test_detect_identity_numbers_invalid_input():
    """Reject non-string identity detection input."""
    # 1. Pass None to the function.
    # 2. Verify TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_identity_numbers(None)


# ============================================================
# TESTS: detect_phone_numbers()
# ============================================================

# Objective: Verify phone detection and identity-number masking.

def test_detect_phone_ten_digits():
    """Detect a 10-digit phone-number-like sequence."""
    # 1. Prepare a 10-digit number.
    # 2. Run phone detection.
    result = pii_detection.detect_phone_numbers("Call 9876543210.")

    # 3. Verify the number is detected.
    assert result == ["9876543210"]


def test_detect_phone_with_country_code():
    """Detect a phone number with a country code."""
    # 1. Prepare a number with +91.
    # 2. Run phone detection.
    result = pii_detection.detect_phone_numbers("Call +91 98765 43210.")

    # 3. Verify the complete number is detected.
    assert result == ["+91 98765 43210"]


def test_detect_phone_with_hyphens():
    """Detect a phone number containing hyphens."""
    # 1. Prepare a hyphen-separated number.
    # 2. Run phone detection.
    result = pii_detection.detect_phone_numbers("Call 98765-43210.")

    # 3. Verify the number is detected.
    assert result == ["98765-43210"]


def test_detect_phone_with_parentheses():
    """Verify the configured regex behavior for parentheses."""
    # 1. Prepare a number containing parentheses.
    # 2. Run phone detection.
    result = pii_detection.detect_phone_numbers("Call (987) 654-3210.")

    # 3. Verify the substring returned by the current regex.
    assert result == ["987) 654-3210"]


def test_detect_phone_multiple_numbers(sample_phone_text):
    """Detect multiple phone-number-like values."""
    # 1. Use the phone fixture.
    # 2. Run phone detection.
    result = pii_detection.detect_phone_numbers(sample_phone_text)

    # 3. Verify all three formats are detected.
    assert result == ["9876543210", "+91 98765 43210", "98765-43210"]


def test_detect_phone_masks_aadhaar():
    """Ensure Aadhaar-like values are not also detected as phones."""
    # 1. Prepare text containing Aadhaar.
    # 2. Run phone detection.
    result = pii_detection.detect_phone_numbers("Aadhaar: 1234 5678 9012")

    # 3. Verify Aadhaar is excluded from phone results.
    assert result == []


def test_detect_phone_masks_pan():
    """Ensure PAN-like values are not detected as phone numbers."""
    # 1. Prepare text containing PAN.
    # 2. Run phone detection.
    result = pii_detection.detect_phone_numbers("PAN: ABCDE1234F")

    # 3. Verify PAN is excluded from phone results.
    assert result == []


def test_detect_phone_no_match():
    """Return an empty list when no phone-like value exists."""
    # 1. Pass text without a phone number.
    # 2. Verify no match is returned.
    assert pii_detection.detect_phone_numbers("No phone number here.") == []


def test_detect_phone_invalid_input():
    """Reject non-string phone detection input."""
    # 1. Pass None to the detector.
    # 2. Verify TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_phone_numbers(None)


# ============================================================
# TESTS: detect_addresses()
# ============================================================

# Objective: Verify detection of explicitly labelled addresses.

def test_detect_address_label():
    """Detect an address introduced by the Address label."""
    # 1. Prepare a labelled address.
    text = "Address: 24 Park Street, Lucknow, Uttar Pradesh"

    # 2. Run address detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify the address is returned.
    assert result == ["24 Park Street, Lucknow, Uttar Pradesh"]


def test_detect_home_address_label():
    """Detect an address introduced by Home Address."""
    # 1. Prepare a Home Address field.
    text = "Home Address: Flat 12, Gomti Nagar, Lucknow"

    # 2. Run detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify the extracted address.
    assert result == ["Flat 12, Gomti Nagar, Lucknow"]


def test_detect_residential_address_label():
    """Detect an address introduced by Residential Address."""
    # 1. Prepare a Residential Address field.
    text = "Residential Address: 24 Park Street, Lucknow"

    # 2. Run detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify the extracted address.
    assert result == ["24 Park Street, Lucknow"]


def test_detect_address_hyphen_separator():
    """Detect an address when the label uses a hyphen."""
    # 1. Prepare an address using a hyphen separator.
    text = "Address - 24 Park Street, Lucknow"

    # 2. Run detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify the extracted address.
    assert result == ["24 Park Street, Lucknow"]


def test_detect_multiple_addresses(sample_address_text):
    """Detect multiple labelled addresses."""
    # 1. Use the address fixture.
    # 2. Run address detection.
    result = pii_detection.detect_addresses(sample_address_text)

    # 3. Verify both addresses are returned.
    assert result == [
        "24 Park Street, Lucknow, Uttar Pradesh",
        "Flat 12, Gomti Nagar, Lucknow"
    ]


def test_detect_address_case_insensitive():
    """Detect address labels regardless of letter case."""
    # 1. Prepare a lowercase label.
    text = "home address: Flat 12, Gomti Nagar"

    # 2. Run detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify the address is detected.
    assert result == ["Flat 12, Gomti Nagar"]


def test_detect_address_stops_at_newline():
    """Ensure address detection does not cross into another line."""
    # 1. Prepare an address followed by another line.
    text = "Address: 24 Park Street, Lucknow\nPhone: 9876543210"

    # 2. Run detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify only the address is returned.
    assert result == ["24 Park Street, Lucknow"]


def test_detect_address_stops_at_semicolon():
    """Ensure address detection stops at a semicolon."""
    # 1. Prepare an address followed by a semicolon.
    text = "Address: 24 Park Street, Lucknow; Other details"

    # 2. Run detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify text after the semicolon is excluded.
    assert result == ["24 Park Street, Lucknow"]


def test_detect_address_requires_label():
    """Do not detect an address without a supported label."""
    # 1. Prepare an unlabelled address.
    text = "24 Park Street, Lucknow, Uttar Pradesh"

    # 2. Run detection.
    result = pii_detection.detect_addresses(text)

    # 3. Verify no address is returned.
    assert result == []


def test_detect_address_no_match():
    """Return an empty list when no labelled address exists."""
    # 1. Pass ordinary text.
    # 2. Verify no address is detected.
    assert pii_detection.detect_addresses("No address information.") == []


def test_detect_address_invalid_input():
    """Reject non-string address detection input."""
    # 1. Pass None to the detector.
    # 2. Verify TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_addresses(None)


# ============================================================
# TESTS: detect_pii()
# ============================================================

# Objective: Verify combined detection and result dictionary.

def test_detect_pii_all_categories(sample_complete_text):
    """Detect all supported PII categories together."""
    # 1. Use text containing all supported PII categories.
    # 2. Run the combined detector.
    result = pii_detection.detect_pii(sample_complete_text)

    # 3. Verify each category separately.
    assert result["emails"] == ["john@gmail.com"]
    assert result["phone_numbers"] == ["9876543210"]
    assert result["aadhaar_numbers"] == ["1234 5678 9012"]
    assert result["pan_numbers"] == ["ABCDE1234F"]
    assert result["identity_numbers"] == ["1234 5678 9012", "ABCDE1234F"]
    assert result["addresses"] == ["24 Park Street, Lucknow"]


def test_detect_pii_dictionary_keys():
    """Verify all documented result categories are returned."""
    # 1. Run detection on text without PII.
    result = pii_detection.detect_pii("No PII is present.")

    # 2. Verify the dictionary contains all expected keys.
    assert set(result.keys()) == {
        "emails", "phone_numbers", "aadhaar_numbers",
        "pan_numbers", "identity_numbers", "addresses"
    }


def test_detect_pii_empty_text():
    """Return empty lists for every category when input is empty."""
    # 1. Pass an empty string.
    result = pii_detection.detect_pii("")

    # 2. Verify all result categories are empty.
    assert result == {
        "emails": [],
        "phone_numbers": [],
        "aadhaar_numbers": [],
        "pan_numbers": [],
        "identity_numbers": [],
        "addresses": []
    }


def test_detect_pii_no_pii():
    """Return empty detection results for ordinary text."""
    # 1. Pass ordinary text without supported PII.
    result = pii_detection.detect_pii(
        "Machine learning helps computers learn from data."
    )

    # 2. Verify every category has an empty list.
    assert all(values == [] for values in result.values())


def test_detect_pii_identity_numbers_consistency(sample_identity_text):
    """Verify identity_numbers combines Aadhaar and PAN results."""
    # 1. Run combined PII detection.
    result = pii_detection.detect_pii(sample_identity_text)

    # 2. Combine the individual identity results.
    expected = result["aadhaar_numbers"] + result["pan_numbers"]

    # 3. Verify the combined category.
    assert result["identity_numbers"] == expected


def test_detect_pii_does_not_duplicate_aadhaar_as_phone():
    """Verify Aadhaar is not duplicated in phone results."""
    # 1. Prepare text containing Aadhaar.
    result = pii_detection.detect_pii("Aadhaar: 1234 5678 9012")

    # 2. Verify Aadhaar detection.
    assert result["aadhaar_numbers"] == ["1234 5678 9012"]

    # 3. Verify phone detection excludes Aadhaar.
    assert result["phone_numbers"] == []


def test_detect_pii_does_not_duplicate_pan_as_phone():
    """Verify PAN is not duplicated in phone results."""
    # 1. Prepare text containing PAN.
    result = pii_detection.detect_pii("PAN: ABCDE1234F")

    # 2. Verify PAN detection.
    assert result["pan_numbers"] == ["ABCDE1234F"]

    # 3. Verify phone detection excludes PAN.
    assert result["phone_numbers"] == []


def test_detect_pii_invalid_input():
    """Reject non-string input in the combined detector."""
    # 1. Pass None to the combined detector.
    # 2. Verify TypeError is raised.
    with pytest.raises(TypeError, match="text must be a string"):
        pii_detection.detect_pii(None)


@pytest.mark.parametrize("invalid_input", [123, 12.5, True, [], {}, set()])
def test_all_public_functions_reject_invalid_types(invalid_input):
    """Verify consistent validation across all public functions."""
    # 1. Collect all public detection functions.
    functions = [
        pii_detection.detect_emails,
        pii_detection.detect_aadhaar,
        pii_detection.detect_pan,
        pii_detection.detect_identity_numbers,
        pii_detection.detect_phone_numbers,
        pii_detection.detect_addresses,
        pii_detection.detect_pii
    ]

    # 2. Pass the invalid value to each function.
    # 3. Verify every function raises the expected TypeError.
    for function in functions:
        with pytest.raises(TypeError, match="text must be a string"):
            function(invalid_input)


# ============================================================
# TESTING WORKFLOW
# ============================================================

"""
WORKFLOW:

1. pytest discovers and executes the PII detection tests.

2. Fixtures provide sample text containing different PII categories.

3. _validate_text() tests verify input validation.

4. Individual detector tests verify:
   - Emails
   - Aadhaar-like numbers
   - PAN-like numbers
   - Phone-number-like values
   - Labelled addresses

5. detect_identity_numbers() verifies combined identity detection.

6. detect_phone_numbers() verifies Aadhaar and PAN masking.

7. detect_pii() combines all detector results into a dictionary.

8. Assertions verify detected values, dictionary keys, and errors.

9. pytest displays the final test results.

SOURCE WORKFLOW:

   test_pii_detection.py
            |
            v
   pii_detection.py
            |
            v
       detect_pii()
            |
            v
    Individual Detectors
            |
            v
    PII Result Dictionary
            |
            v
    output_safety.py
            |
            v
       PII Redaction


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
       +-------+--------+
       |       |        |
       v       v        v
     Email  Aadhaar    PAN
       |       |        |
       |       +----+---+
       |            |
       |            v
       |        Mask IDs
       |            |
       |            v
       |       Detect Phones
       |            |
       +------------+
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
