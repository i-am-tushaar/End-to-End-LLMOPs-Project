
"""
MODULE: test_pii_filtering.py

PURPOSE:
    Test PII detection, redaction, and document filtering.

FUNCTION / FIXTURE DEFINITIONS:
    sample_text()                  - Provides text containing multiple PII types.
    safe_text()                    - Provides text without PII.
    sample_document()              - Provides a LangChain Document.
    mock_ner_entities()            - Creates mock PERSON, LOCATION, and ORG entities.
    clear_ner_cache()              - Clears the cached spaCy model between tests.

    test_load_ner_model_success()  - Tests successful spaCy model loading.
    test_load_ner_model_unavailable() - Tests fallback when spaCy is unavailable.
    test_detect_pii_with_ner()     - Tests NER detection.
    test_detect_pii_regex_patterns() - Tests supported regex patterns.
    test_detect_pii_invalid_input() - Tests invalid and empty inputs.
    test_detect_pii_overlap_priority() - Tests overlap handling.
    test_redact_pii()              - Tests PII replacement.
    test_filter_document_pii()     - Tests single-document filtering.
    test_filter_documents_pii()    - Tests batch filtering.

NOTES:
    - spaCy is mocked. No model download is required.
    - Tests use the actual pii_filtering implementation.
    - Original LangChain Documents must remain unchanged.
"""

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from langchain_core.documents import Document

from multi_doc_chat.guardrails.intermediate import pii_filtering


# ============================================================
# 1. FIXTURES
# ============================================================

@pytest.fixture(autouse=True)
def clear_ner_cache():
    """Clear the cached NER model before and after each test."""
    # 1. Clear any model cached by a previous test.
    pii_filtering._load_ner_model.cache_clear()

    yield

    # 2. Clear the cache after the test.
    pii_filtering._load_ner_model.cache_clear()


@pytest.fixture
def sample_text():
    """Provide text containing different PII categories."""
    return (
        "Contact tushar@example.com or call 9876543210. "
        "Aadhaar: 1234 5678 9012. PAN: ABCDE1234F."
    )


@pytest.fixture
def safe_text():
    """Provide text without detectable PII."""
    return "Machine learning helps computers learn from data."


@pytest.fixture
def sample_document():
    """Provide a LangChain Document containing PII and metadata."""
    return Document(
        page_content="Contact tushar@example.com for assistance.",
        metadata={"source": "customer.pdf", "page": 1},
    )


@pytest.fixture
def mock_ner_entities():
    """Create mock spaCy entities for PERSON, LOCATION, and ORG."""
    # 1. Create a person entity.
    person = SimpleNamespace(
        text="Tushar", label_="PERSON", start_char=0, end_char=6
    )

    # 2. Create a location entity.
    location = SimpleNamespace(
        text="Lucknow", label_="GPE", start_char=16, end_char=23
    )

    # 3. Create an unsupported organization entity.
    organization = SimpleNamespace(
        text="OpenAI", label_="ORG", start_char=28, end_char=34
    )

    # 4. Return all entities in a mock spaCy document.
    return SimpleNamespace(ents=[person, location, organization])


# ============================================================
# 2. NER MODEL LOADING TESTS
# ============================================================

# Test 1: Verify successful spaCy model loading.
def test_load_ner_model_success(monkeypatch):
    """Verify that the spaCy model is loaded successfully."""

    # 1. Create a mock spaCy model and module.
    expected_model = MagicMock()
    mock_spacy = MagicMock()
    mock_spacy.load.return_value = expected_model

    # 2. Replace the spaCy module with the mock.
    monkeypatch.setitem(sys.modules, "spacy", mock_spacy)

    # 3. Load the model through the actual function.
    result = pii_filtering._load_ner_model()

    # 4. Verify the model and loading call.
    assert result is expected_model
    mock_spacy.load.assert_called_once_with("en_core_web_sm")


# Test 2: Verify fallback when spaCy cannot be imported.
def test_load_ner_model_unavailable(monkeypatch):
    """Verify that unavailable spaCy returns None."""

    # 1. Simulate spaCy import failure.
    def mock_import_error(name, *args, **kwargs):
        if name == "spacy":
            raise ImportError("spaCy not installed")
        return original_import(name, *args, **kwargs)

    original_import = __import__
    monkeypatch.setattr("builtins.__import__", mock_import_error)

    # 2. Attempt to load the model.
    result = pii_filtering._load_ner_model()

    # 3. Verify the regex-only fallback.
    assert result is None


# Test 3: Verify fallback when the spaCy model is missing.
def test_load_ner_model_missing_model(monkeypatch):
    """Verify that a missing spaCy model returns None."""

    # 1. Create a mock spaCy module that raises OSError.
    mock_spacy = MagicMock()
    mock_spacy.load.side_effect = OSError("Model not found")
    monkeypatch.setitem(sys.modules, "spacy", mock_spacy)

    # 2. Attempt to load the model.
    result = pii_filtering._load_ner_model()

    # 3. Verify the fallback result.
    assert result is None


# ============================================================
# 3. NER DETECTION TESTS
# ============================================================

# Test 4: Verify PERSON and LOCATION detection.
def test_detect_pii_with_ner(monkeypatch, mock_ner_entities):
    """Verify that NER detects people and locations."""

    # 1. Create a mock NER model.
    mock_model = MagicMock(return_value=mock_ner_entities)

    # 2. Replace the model loader.
    monkeypatch.setattr(pii_filtering, "_load_ner_model", lambda: mock_model)

    # 3. Run NER detection.
    result = pii_filtering._detect_pii_with_ner("Tushar lives in Lucknow.")

    # 4. Verify supported entities.
    assert len(result) == 2
    assert result[0]["type"] == "PERSON"
    assert result[1]["type"] == "LOCATION"
    assert all(item["detected_by"] == "NER" for item in result)


# Test 5: Verify unsupported entity types are ignored.
def test_detect_pii_with_ner_ignores_organization(monkeypatch):
    """Verify that unsupported ORG entities are ignored."""

    # 1. Create a mock containing only an ORG entity.
    entity = SimpleNamespace(
        text="OpenAI", label_="ORG", start_char=0, end_char=6
    )
    mock_model = MagicMock(return_value=SimpleNamespace(ents=[entity]))

    # 2. Replace the model loader.
    monkeypatch.setattr(pii_filtering, "_load_ner_model", lambda: mock_model)

    # 3. Run NER detection.
    result = pii_filtering._detect_pii_with_ner("OpenAI")

    # 4. Verify that no supported PII was detected.
    assert result == []


# Test 6: Verify descriptive prefixes are excluded from person names.
def test_detect_pii_with_ner_removes_person_prefix(monkeypatch):
    """Verify that prefixes such as Customer are excluded."""

    # 1. Create an entity containing a descriptive prefix.
    entity = SimpleNamespace(
        text="Customer: Tushar", label_="PERSON",
        start_char=0, end_char=16,
    )
    mock_model = MagicMock(return_value=SimpleNamespace(ents=[entity]))

    # 2. Replace the model loader.
    monkeypatch.setattr(pii_filtering, "_load_ner_model", lambda: mock_model)

    # 3. Detect the person entity.
    result = pii_filtering._detect_pii_with_ner("Customer: Tushar")

    # 4. Verify the extracted name and original text positions.
    assert result[0]["value"] == "Tushar"
    assert result[0]["start"] == 10
    assert result[0]["end"] == 16


# Test 7: Verify unavailable NER returns an empty list.
def test_detect_pii_with_ner_model_unavailable(monkeypatch):
    """Verify that unavailable NER produces no detections."""

    # 1. Simulate an unavailable model.
    monkeypatch.setattr(pii_filtering, "_load_ner_model", lambda: None)

    # 2. Run NER detection.
    result = pii_filtering._detect_pii_with_ner("Tushar lives in Lucknow.")

    # 3. Verify the result.
    assert result == []


# ============================================================
# 4. REGEX PII DETECTION TESTS
# ============================================================

# Test 8: Verify all supported regex categories.
@pytest.mark.parametrize(
    "text,expected_type",
    [
        ("Email: tushar@example.com", "EMAIL"),
        ("Phone: 9876543210", "PHONE"),
        ("Phone: +91 9876543210", "PHONE"),
        ("Aadhaar: 123456789012", "AADHAAR"),
        ("Aadhaar: 1234 5678 9012", "AADHAAR"),
        ("PAN: ABCDE1234F", "PAN"),
        ("Card: 1234567890123", "CREDIT_CARD"),
    ],
)
def test_detect_pii_regex_patterns(text, expected_type):
    """Verify detection of each supported regex PII category."""

    # 1. Detect PII without enabling NER.
    result = pii_filtering.detect_pii(text, use_ner=False)

    # 2. Collect detected categories.
    detected_types = [item["type"] for item in result]

    # 3. Verify the expected category was detected.
    assert expected_type in detected_types


# Test 9: Verify detected positions match the original text.
def test_detect_pii_returns_correct_positions():
    """Verify the start and end positions of detected PII."""

    # 1. Prepare text containing an email.
    text = "Email: tushar@example.com"

    # 2. Detect the email.
    result = pii_filtering.detect_pii(text, use_ner=False)
    email = result[0]

    # 3. Verify its position and detection method.
    assert text[email["start"]:email["end"]] == email["value"]
    assert email["detected_by"] == "REGEX"


# Test 10: Verify safe text produces no detections.
def test_detect_pii_safe_text(safe_text):
    """Verify that text without PII returns an empty list."""

    # 1. Run regex detection.
    result = pii_filtering.detect_pii(safe_text, use_ner=False)

    # 2. Verify no PII was found.
    assert result == []


# Test 11: Verify invalid and empty inputs are handled.
@pytest.mark.parametrize("text", ["", "   ", None, 12345, [], {}])
def test_detect_pii_invalid_input(text):
    """Verify that invalid or empty input returns no detections."""

    # 1. Run detection with the supplied input.
    result = pii_filtering.detect_pii(text, use_ner=False)

    # 2. Verify the function safely returns an empty list.
    assert result == []


# Test 12: Verify NER is skipped when disabled.
def test_detect_pii_ner_disabled(monkeypatch):
    """Verify that use_ner=False skips NER detection."""

    # 1. Create a mock NER detector.
    mock_ner = MagicMock()
    monkeypatch.setattr(pii_filtering, "_detect_pii_with_ner", mock_ner)

    # 2. Run detection with NER disabled.
    result = pii_filtering.detect_pii("tushar@example.com", use_ner=False)

    # 3. Verify regex works and NER was not called.
    mock_ner.assert_not_called()
    assert len(result) == 1


# Test 13: Verify NER is called when enabled.
def test_detect_pii_ner_enabled(monkeypatch):
    """Verify that use_ner=True invokes NER detection."""

    # 1. Prepare a mock NER result.
    mock_ner = MagicMock(return_value=[{
        "type": "PERSON", "value": "Tushar",
        "start": 0, "end": 6, "detected_by": "NER",
    }])
    monkeypatch.setattr(pii_filtering, "_detect_pii_with_ner", mock_ner)

    # 2. Run detection with NER enabled.
    result = pii_filtering.detect_pii("Tushar", use_ner=True)

    # 3. Verify NER was called and its result was included.
    mock_ner.assert_called_once_with("Tushar")
    assert result[0]["type"] == "PERSON"


# ============================================================
# 5. OVERLAPPING DETECTION TESTS
# ============================================================

# Test 14: Verify regex detection has priority over overlapping NER.
def test_detect_pii_regex_has_priority_over_ner(monkeypatch):
    """Verify regex detections take priority over NER detections."""

    # 1. Prepare text that matches an email pattern.
    text = "tushar@example.com"

    # 2. Simulate NER detecting the same text.
    ner_result = [{
        "type": "PERSON", "value": text,
        "start": 0, "end": len(text), "detected_by": "NER",
    }]
    monkeypatch.setattr(
        pii_filtering, "_detect_pii_with_ner", lambda value: ner_result
    )

    # 3. Run combined detection.
    result = pii_filtering.detect_pii(text, use_ner=True)

    # 4. Verify regex detection is retained.
    assert len(result) == 1
    assert result[0]["type"] == "EMAIL"
    assert result[0]["detected_by"] == "REGEX"


# Test 15: Verify overlapping NER detections are removed.
def test_detect_pii_removes_overlapping_entities(monkeypatch):
    """Verify that overlapping entities are not returned twice."""

    # 1. Prepare overlapping entity positions.
    ner_result = [
        {"type": "PERSON", "value": "Tushar", "start": 0,
         "end": 6, "detected_by": "NER"},
        {"type": "LOCATION", "value": "Tush", "start": 0,
         "end": 4, "detected_by": "NER"},
    ]

    # 2. Replace the NER detector.
    monkeypatch.setattr(
        pii_filtering, "_detect_pii_with_ner", lambda value: ner_result
    )

    # 3. Run detection.
    result = pii_filtering.detect_pii("Tushar", use_ner=True)

    # 4. Verify only the longer first entity remains.
    assert len(result) == 1
    assert result[0]["value"] == "Tushar"


# ============================================================
# 6. PII REDACTION TESTS
# ============================================================

# Test 16: Verify email redaction.
def test_redact_pii_email():
    """Verify that email addresses are replaced with placeholders."""

    # 1. Redact an email address.
    result = pii_filtering.redact_pii(
        "Contact tushar@example.com", use_ner=False
    )

    # 2. Verify the redacted output and detection summary.
    assert result["redacted_text"] == "Contact [EMAIL]"
    assert result["pii_count"] == 1
    assert result["pii_found"] is True


# Test 17: Verify multiple PII categories are redacted.
def test_redact_pii_multiple_categories(sample_text):
    """Verify that multiple PII categories are replaced."""

    # 1. Redact the sample text.
    result = pii_filtering.redact_pii(sample_text, use_ner=False)

    # 2. Verify all expected placeholders.
    for category in ["EMAIL", "PHONE", "AADHAAR", "PAN"]:
        assert f"[{category}]" in result["redacted_text"]

    # 3. Verify the detection summary.
    assert result["pii_count"] == 4
    assert result["pii_found"] is True


# Test 18: Verify ordinary text is preserved.
def test_redact_pii_preserves_non_pii_text():
    """Verify that non-PII text remains unchanged."""

    # 1. Prepare text containing an email.
    text = "Contact tushar@example.com for support."

    # 2. Redact detected PII.
    result = pii_filtering.redact_pii(text, use_ner=False)

    # 3. Verify the remaining text is preserved.
    assert result["redacted_text"] == "Contact [EMAIL] for support."


# Test 19: Verify safe text remains unchanged.
def test_redact_pii_safe_text(safe_text):
    """Verify that safe text is returned without modification."""

    # 1. Run redaction.
    result = pii_filtering.redact_pii(safe_text, use_ner=False)

    # 2. Verify no replacement occurred.
    assert result["redacted_text"] == safe_text
    assert result["pii_count"] == 0
    assert result["pii_found"] is False


# Test 20: Verify non-string input raises TypeError.
def test_redact_pii_invalid_type():
    """Verify that redact_pii rejects non-string input."""

    # 1. Pass an integer instead of text.
    # 2. Verify the expected exception.
    with pytest.raises(TypeError, match="Text must be a string"):
        pii_filtering.redact_pii(12345)


# Test 21: Verify right-to-left replacement preserves positions.
def test_redact_pii_replaces_from_right_to_left():
    """Verify that multiple replacements preserve text positions."""

    # 1. Prepare text containing two email addresses.
    text = "tushar@example.com and admin@example.com"

    # 2. Redact both emails.
    result = pii_filtering.redact_pii(text, use_ner=False)

    # 3. Verify both replacements are correct.
    assert result["redacted_text"] == "[EMAIL] and [EMAIL]"
    assert result["pii_count"] == 2


# ============================================================
# 7. SINGLE DOCUMENT FILTERING TESTS
# ============================================================

# Test 22: Verify filtering a normal string.
def test_filter_document_pii_string():
    """Verify PII filtering for a string document."""

    # 1. Filter a string containing an email.
    result = pii_filtering.filter_document_pii(
        "Contact tushar@example.com", use_ner=False
    )

    # 2. Verify the filtered text and summary.
    assert result["document"] == "Contact [EMAIL]"
    assert result["pii_count"] == 1
    assert result["pii_found"] is True


# Test 23: Verify filtering a LangChain Document.
def test_filter_document_pii_langchain_document(sample_document):
    """Verify filtering and copying of a LangChain Document."""

    # 1. Preserve the original content.
    original_content = sample_document.page_content

    # 2. Filter the document.
    result = pii_filtering.filter_document_pii(
        sample_document, use_ner=False
    )
    filtered_document = result["document"]

    # 3. Verify the returned document.
    assert isinstance(filtered_document, Document)
    assert filtered_document.page_content == "Contact [EMAIL] for assistance."
    assert filtered_document.metadata == sample_document.metadata

    # 4. Verify the original document was not changed.
    assert sample_document.page_content == original_content


# Test 24: Verify unsupported document input raises TypeError.
def test_filter_document_pii_invalid_input():
    """Verify that unsupported document types are rejected."""

    # 1. Pass an unsupported integer input.
    # 2. Verify the expected exception.
    with pytest.raises(TypeError, match="Document must be a string"):
        pii_filtering.filter_document_pii(12345, use_ner=False)


# ============================================================
# 8. MULTIPLE DOCUMENT FILTERING TESTS
# ============================================================

# Test 25: Verify filtering multiple string documents.
def test_filter_documents_pii_multiple_strings():
    """Verify PII filtering across multiple string documents."""

    # 1. Prepare documents with and without PII.
    documents = [
        "Contact tushar@example.com",
        "Call 9876543210",
        "Machine learning is useful.",
    ]

    # 2. Filter all documents.
    result = pii_filtering.filter_documents_pii(documents, use_ner=False)

    # 3. Verify document counts and redacted content.
    assert result["total_documents"] == 3
    assert result["total_pii_detected"] == 2
    assert result["documents"] == [
        "Contact [EMAIL]", "Call [PHONE]", "Machine learning is useful."
    ]


# Test 26: Verify filtering multiple LangChain Documents.
def test_filter_documents_pii_langchain_documents():
    """Verify batch filtering preserves Document objects and metadata."""

    # 1. Prepare two LangChain Documents.
    documents = [
        Document(page_content="Email: tushar@example.com",
                 metadata={"source": "doc1.pdf"}),
        Document(page_content="Phone: 9876543210",
                 metadata={"source": "doc2.pdf"}),
    ]

    # 2. Filter the documents.
    result = pii_filtering.filter_documents_pii(documents, use_ner=False)

    # 3. Verify counts and document types.
    assert result["total_documents"] == 2
    assert result["total_pii_detected"] == 2
    assert all(isinstance(doc, Document) for doc in result["documents"])

    # 4. Verify redaction and metadata preservation.
    assert result["documents"][0].page_content == "Email: [EMAIL]"
    assert result["documents"][1].page_content == "Phone: [PHONE]"
    assert result["documents"][0].metadata["source"] == "doc1.pdf"
    assert result["documents"][1].metadata["source"] == "doc2.pdf"


# Test 27: Verify empty document lists.
def test_filter_documents_pii_empty_list():
    """Verify batch filtering handles an empty list."""

    # 1. Filter an empty document list.
    result = pii_filtering.filter_documents_pii([], use_ner=False)

    # 2. Verify all returned collections and counts are empty.
    assert result["documents"] == []
    assert result["document_results"] == []
    assert result["total_documents"] == 0
    assert result["total_pii_detected"] == 0


# Test 28: Verify individual document results are returned.
def test_filter_documents_pii_returns_individual_results():
    """Verify that batch results include per-document details."""

    # 1. Prepare one document with PII and one safe document.
    documents = ["Email: tushar@example.com", "Safe document."]

    # 2. Filter both documents.
    result = pii_filtering.filter_documents_pii(documents, use_ner=False)

    # 3. Verify individual detection results.
    assert len(result["document_results"]) == 2
    assert result["document_results"][0]["pii_count"] == 1
    assert result["document_results"][1]["pii_count"] == 0


# ============================================================
# 9. TEST WORKFLOW
# ============================================================

r"""
WORKFLOW:

1. Clear the cached NER model before and after each test.
2. Test optional spaCy model loading and fallback behavior.
3. Test PERSON and LOCATION detection using mocked NER.
4. Test regex detection for EMAIL, PHONE, AADHAAR, PAN, and CREDIT_CARD.
5. Test invalid inputs, NER enable/disable behavior, and overlapping detections.
6. Test PII redaction and category-based placeholder replacement.
7. Test single-document filtering and original-document preservation.
8. Test multiple-document filtering and aggregate PII counts.
9. Verify all test cases pass before proceeding to the next module.

FLOWCHART:

              Test Input
                  |
                  v
              detect_pii()
               /       \
              v         v
            Regex    Mock NER
              \         /
               v       v
           Remove Overlaps
                  |
                  v
              redact_pii()
                  |
                  v
          Replace PII with Tags
                  |
           +------+------+
           |             |
           v             v
     Single Document  Multiple Documents
           |             |
           v             v
 filter_document_pii  filter_documents_pii
           |             |
           +------+------+
                  |
                  v
             Assert Results
"""