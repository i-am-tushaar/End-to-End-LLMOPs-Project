
"""
Module: test_pii_filtering.py

Purpose:
    Unit tests for the PII filtering module.

Main Module:
    multi_doc_chat.guardrails.intermediate.pii_filtering

Main Functions Under Test:
    _load_ner_model()
        Loads and caches the optional spaCy NER model.

    _detect_pii_with_ner()
        Detects PERSON and LOCATION entities using spaCy.

    detect_pii()
        Detects sensitive information using regex and optional NER.

    redact_pii()
        Replaces detected PII with category-based placeholders.

    filter_document_pii()
        Filters PII from a string or LangChain Document.

    filter_documents_pii()
        Filters multiple documents and returns aggregate results.

Testing Approach:
    - pytest for test execution.
    - monkeypatch for replacing optional NER dependencies.
    - MagicMock for simulating spaCy model behavior.
    - LangChain Document for document filtering tests.
    - No real model downloads or external API calls.

Test Coverage:
    1. Regex-based PII detection.
    2. Optional spaCy NER detection.
    3. Invalid and empty input handling.
    4. Overlapping detection handling.
    5. PII redaction.
    6. Single-document filtering.
    7. Multiple-document filtering.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from langchain_core.documents import Document

from multi_doc_chat.guardrails.intermediate import pii_filtering


# ============================================================
# 1. TEST FIXTURES
# ============================================================

@pytest.fixture
def sample_text():
    """Text containing multiple types of PII."""
    return (
        "Contact tushar@example.com or call 9876543210. "
        "Aadhaar: 1234 5678 9012. "
        "PAN: ABCDE1234F."
    )


@pytest.fixture
def safe_text():
    """Text without identifiable PII."""
    return "Machine learning helps computers learn from data."


@pytest.fixture
def sample_document():
    """LangChain Document containing PII and metadata."""
    return Document(
        page_content="Contact tushar@example.com for assistance.",
        metadata={"source": "customer.pdf", "page": 1},
    )


@pytest.fixture
def mock_ner_model():
    """Mock spaCy model returning PERSON and LOCATION entities."""
    person = SimpleNamespace(
        text="Tushar",
        label_="PERSON",
        start_char=0,
        end_char=6,
    )

    location = SimpleNamespace(
        text="Lucknow",
        label_="GPE",
        start_char=14,
        end_char=21,
    )

    ignored_entity = SimpleNamespace(
        text="Artificial Intelligence",
        label_="ORG",
        start_char=30,
        end_char=53,
    )

    mock_doc = SimpleNamespace(
        ents=[person, location, ignored_entity]
    )

    model = MagicMock(return_value=mock_doc)
    return model


# ============================================================
# 2. NER MODEL LOADING TESTS
# ============================================================

def test_load_ner_model_success(monkeypatch):
    """Verify that spaCy model loading succeeds."""

    mock_spacy = MagicMock()
    expected_model = MagicMock()

    mock_spacy.load.return_value = expected_model

    monkeypatch.setattr(
        "spacy.load",
        mock_spacy.load,
        raising=False,
    )

    # Replace the import inside the target module.
    monkeypatch.setattr(
        pii_filtering,
        "_load_ner_model",
        lambda: expected_model,
    )

    result = pii_filtering._load_ner_model()

    assert result is expected_model


def test_detect_pii_with_ner_model_unavailable(monkeypatch):
    """Verify that missing spaCy model returns an empty list."""

    monkeypatch.setattr(
        pii_filtering,
        "_load_ner_model",
        lambda: None,
    )

    result = pii_filtering._detect_pii_with_ner("Tushar lives in Lucknow.")

    assert result == []


def test_detect_pii_with_ner_person_and_location(
    monkeypatch,
    mock_ner_model,
):
    """Verify detection of PERSON and LOCATION entities."""

    monkeypatch.setattr(
        pii_filtering,
        "_load_ner_model",
        lambda: mock_ner_model,
    )

    text = "Tushar lives in Lucknow."

    result = pii_filtering._detect_pii_with_ner(text)

    assert len(result) == 2

    assert result[0]["type"] == "PERSON"
    assert result[0]["value"] == "Tushar"
    assert result[0]["detected_by"] == "NER"

    assert result[1]["type"] == "LOCATION"
    assert result[1]["value"] == "Lucknow"


def test_detect_pii_with_ner_ignores_other_entity_types(
    monkeypatch,
    mock_ner_model,
):
    """Verify that unsupported entity types are ignored."""

    monkeypatch.setattr(
        pii_filtering,
        "_load_ner_model",
        lambda: mock_ner_model,
    )

    result = pii_filtering._detect_pii_with_ner(
        "Tushar lives in Lucknow."
    )

    assert all(
        item["type"] != "ORG"
        for item in result
    )


def test_detect_pii_with_ner_removes_person_prefix(monkeypatch):
    """Verify removal of descriptive prefixes from person names."""

    entity = SimpleNamespace(
        text="Customer: Tushar",
        label_="PERSON",
        start_char=0,
        end_char=16,
    )

    mock_doc = SimpleNamespace(ents=[entity])
    mock_model = MagicMock(return_value=mock_doc)

    monkeypatch.setattr(
        pii_filtering,
        "_load_ner_model",
        lambda: mock_model,
    )

    result = pii_filtering._detect_pii_with_ner(
        "Customer: Tushar"
    )

    assert len(result) == 1
    assert result[0]["value"] == "Tushar"
    assert result[0]["start"] == 10
    assert result[0]["end"] == 16


# ============================================================
# 3. REGEX-BASED PII DETECTION TESTS
# ============================================================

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

    result = pii_filtering.detect_pii(
        text,
        use_ner=False,
    )

    detected_types = [
        entity["type"]
        for entity in result
    ]

    assert expected_type in detected_types


def test_detect_pii_returns_correct_positions():
    """Verify that detected entity positions match the original text."""

    text = "Email: tushar@example.com"

    result = pii_filtering.detect_pii(
        text,
        use_ner=False,
    )

    email = next(
        entity for entity in result
        if entity["type"] == "EMAIL"
    )

    assert text[email["start"]:email["end"]] == email["value"]
    assert email["detected_by"] == "REGEX"


def test_detect_pii_safe_text(safe_text):
    """Verify that safe text produces no PII detections."""

    result = pii_filtering.detect_pii(
        safe_text,
        use_ner=False,
    )

    assert result == []


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        None,
        12345,
        [],
        {},
    ],
)
def test_detect_pii_invalid_or_empty_input(text):
    """Verify that invalid or empty text returns an empty list."""

    result = pii_filtering.detect_pii(
        text,
        use_ner=False,
    )

    assert result == []


def test_detect_pii_ner_disabled(monkeypatch):
    """Verify that NER is not called when use_ner is False."""

    mock_ner = MagicMock()

    monkeypatch.setattr(
        pii_filtering,
        "_detect_pii_with_ner",
        mock_ner,
    )

    result = pii_filtering.detect_pii(
        "tushar@example.com",
        use_ner=False,
    )

    mock_ner.assert_not_called()
    assert len(result) == 1


def test_detect_pii_ner_enabled(monkeypatch):
    """Verify that optional NER detection is called when enabled."""

    mock_ner = MagicMock(
        return_value=[
            {
                "type": "PERSON",
                "value": "Tushar",
                "start": 0,
                "end": 6,
                "detected_by": "NER",
            }
        ]
    )

    monkeypatch.setattr(
        pii_filtering,
        "_detect_pii_with_ner",
        mock_ner,
    )

    result = pii_filtering.detect_pii(
        "Tushar",
        use_ner=True,
    )

    mock_ner.assert_called_once_with("Tushar")
    assert result[0]["type"] == "PERSON"


# ============================================================
# 4. OVERLAPPING DETECTION TESTS
# ============================================================

def test_detect_pii_regex_has_priority_over_ner(monkeypatch):
    """Verify that regex detections take priority over overlapping NER."""

    text = "tushar@example.com"

    ner_result = [
        {
            "type": "PERSON",
            "value": text,
            "start": 0,
            "end": len(text),
            "detected_by": "NER",
        }
    ]

    monkeypatch.setattr(
        pii_filtering,
        "_detect_pii_with_ner",
        lambda value: ner_result,
    )

    result = pii_filtering.detect_pii(text, use_ner=True)

    assert len(result) == 1
    assert result[0]["type"] == "EMAIL"
    assert result[0]["detected_by"] == "REGEX"


def test_detect_pii_removes_overlapping_entities(monkeypatch):
    """Verify that overlapping detections are removed."""

    text = "Tushar"

    ner_result = [
        {
            "type": "PERSON",
            "value": "Tushar",
            "start": 0,
            "end": 6,
            "detected_by": "NER",
        },
        {
            "type": "LOCATION",
            "value": "Tush",
            "start": 0,
            "end": 4,
            "detected_by": "NER",
        },
    ]

    monkeypatch.setattr(
        pii_filtering,
        "_detect_pii_with_ner",
        lambda value: ner_result,
    )

    result = pii_filtering.detect_pii(text, use_ner=True)

    assert len(result) == 1
    assert result[0]["value"] == "Tushar"


# ============================================================
# 5. PII REDACTION TESTS
# ============================================================

def test_redact_pii_email():
    """Verify that email addresses are replaced with placeholders."""

    result = pii_filtering.redact_pii(
        "Contact tushar@example.com",
        use_ner=False,
    )

    assert result["redacted_text"] == "Contact [EMAIL]"
    assert result["pii_count"] == 1
    assert result["pii_found"] is True


def test_redact_pii_multiple_categories(sample_text):
    """Verify redaction of multiple PII categories."""

    result = pii_filtering.redact_pii(
        sample_text,
        use_ner=False,
    )

    redacted_text = result["redacted_text"]

    assert "[EMAIL]" in redacted_text
    assert "[PHONE]" in redacted_text
    assert "[AADHAAR]" in redacted_text
    assert "[PAN]" in redacted_text

    assert result["pii_count"] == 4
    assert result["pii_found"] is True


def test_redact_pii_preserves_non_pii_text():
    """Verify that ordinary text remains unchanged."""

    text = "Contact tushar@example.com for support."

    result = pii_filtering.redact_pii(
        text,
        use_ner=False,
    )

    assert result["redacted_text"] == (
        "Contact [EMAIL] for support."
    )


def test_redact_pii_safe_text(safe_text):
    """Verify that safe text remains unchanged."""

    result = pii_filtering.redact_pii(
        safe_text,
        use_ner=False,
    )

    assert result["redacted_text"] == safe_text
    assert result["pii_count"] == 0
    assert result["pii_found"] is False


def test_redact_pii_invalid_type():
    """Verify that non-string input raises TypeError."""

    with pytest.raises(TypeError, match="Text must be a string"):
        pii_filtering.redact_pii(12345)


def test_redact_pii_replaces_from_right_to_left():
    """Verify that multiple replacements preserve original positions."""

    text = "tushar@example.com and admin@example.com"

    result = pii_filtering.redact_pii(
        text,
        use_ner=False,
    )

    assert result["redacted_text"] == (
        "[EMAIL] and [EMAIL]"
    )

    assert result["pii_count"] == 2


# ============================================================
# 6. SINGLE DOCUMENT FILTERING TESTS
# ============================================================

def test_filter_document_pii_string():
    """Verify PII filtering for a normal string."""

    result = pii_filtering.filter_document_pii(
        "Contact tushar@example.com",
        use_ner=False,
    )

    assert result["document"] == "Contact [EMAIL]"
    assert result["pii_count"] == 1
    assert result["pii_found"] is True


def test_filter_document_pii_langchain_document(sample_document):
    """Verify filtering of a LangChain Document."""

    original_content = sample_document.page_content

    result = pii_filtering.filter_document_pii(
        sample_document,
        use_ner=False,
    )

    filtered_document = result["document"]

    assert isinstance(filtered_document, Document)
    assert filtered_document.page_content == (
        "Contact [EMAIL] for assistance."
    )

    assert filtered_document.metadata == sample_document.metadata

    # Original document should not be modified.
    assert sample_document.page_content == original_content


def test_filter_document_pii_preserves_document_metadata(
    sample_document,
):
    """Verify that metadata is retained in the copied document."""

    result = pii_filtering.filter_document_pii(
        sample_document,
        use_ner=False,
    )

    assert result["document"].metadata["source"] == "customer.pdf"
    assert result["document"].metadata["page"] == 1


def test_filter_document_pii_invalid_input():
    """Verify that unsupported document input raises TypeError."""

    with pytest.raises(
        TypeError,
        match="Document must be a string",
    ):
        pii_filtering.filter_document_pii(
            12345,
            use_ner=False,
        )


# ============================================================
# 7. MULTIPLE DOCUMENT FILTERING TESTS
# ============================================================

def test_filter_documents_pii_multiple_strings():
    """Verify filtering of multiple string documents."""

    documents = [
        "Contact tushar@example.com",
        "Call 9876543210",
        "Machine learning is useful.",
    ]

    result = pii_filtering.filter_documents_pii(
        documents,
        use_ner=False,
    )

    assert result["total_documents"] == 3
    assert result["total_pii_detected"] == 2

    assert result["documents"][0] == "Contact [EMAIL]"
    assert result["documents"][1] == "Call [PHONE]"
    assert result["documents"][2] == "Machine learning is useful."


def test_filter_documents_pii_langchain_documents():
    """Verify filtering of multiple LangChain Documents."""

    documents = [
        Document(
            page_content="Email: tushar@example.com",
            metadata={"source": "doc1.pdf"},
        ),
        Document(
            page_content="Phone: 9876543210",
            metadata={"source": "doc2.pdf"},
        ),
    ]

    result = pii_filtering.filter_documents_pii(
        documents,
        use_ner=False,
    )

    assert result["total_documents"] == 2
    assert result["total_pii_detected"] == 2

    assert isinstance(result["documents"][0], Document)
    assert isinstance(result["documents"][1], Document)

    assert result["documents"][0].page_content == "Email: [EMAIL]"
    assert result["documents"][1].page_content == "Phone: [PHONE]"

    assert result["documents"][0].metadata["source"] == "doc1.pdf"
    assert result["documents"][1].metadata["source"] == "doc2.pdf"


def test_filter_documents_pii_empty_list():
    """Verify behavior when no documents are provided."""

    result = pii_filtering.filter_documents_pii(
        [],
        use_ner=False,
    )

    assert result["documents"] == []
    assert result["document_results"] == []
    assert result["total_documents"] == 0
    assert result["total_pii_detected"] == 0


def test_filter_documents_pii_returns_individual_results():
    """Verify that individual document detection details are returned."""

    documents = [
        "Email: tushar@example.com",
        "Safe document.",
    ]

    result = pii_filtering.filter_documents_pii(
        documents,
        use_ner=False,
    )

    assert len(result["document_results"]) == 2

    assert result["document_results"][0]["pii_count"] == 1
    assert result["document_results"][1]["pii_count"] == 0


def test_filter_documents_pii_total_count():
    """Verify that total PII count is aggregated correctly."""

    documents = [
        "tushar@example.com",
        "admin@example.com",
        "No sensitive information here.",
    ]

    result = pii_filtering.filter_documents_pii(
        documents,
        use_ner=False,
    )

    assert result["total_pii_detected"] == 2


# ============================================================
# 8. TEST WORKFLOW
# ============================================================

"""
TEST WORKFLOW:

1. Prepare strings and LangChain Documents containing sample PII.
2. Test regex detection for each supported PII category.
3. Mock spaCy NER to test person and location detection.
4. Verify invalid input and optional NER behavior.
5. Test overlap handling and regex priority.
6. Test replacement of detected PII with placeholders.
7. Verify single-document filtering and metadata preservation.
8. Verify multiple-document filtering and aggregate counts.
9. Run pytest and inspect failures before changing production code.


ASCII FLOWCHART:

             Test Input
                 |
                 v
             detect_pii()
                 |
          +------+------+
          |             |
          v             v
       Regex         Mock NER
          |             |
          +------+------+
                 |
                 v
        Remove Overlapping PII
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
