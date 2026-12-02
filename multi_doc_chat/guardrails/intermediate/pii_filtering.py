
"""
Module: pii_filtering.py

Purpose:
    Detect and redact Personally Identifiable Information (PII) from
    retrieved documents before they are passed to the LLM.

Detection Approaches:
    1. Rule-based: Regular expressions detect emails, phone numbers,
       Aadhaar numbers, PAN numbers, and credit card numbers.
    2. ML-based: Optional spaCy NER detects personal names and locations.
    3. Redaction: Replaces detected PII with category-based placeholders.

Main Functions:
    detect_pii()          - Detects PII in text.
    redact_pii()          - Redacts detected PII.
    filter_document_pii() - Filters PII from one document.
    filter_documents_pii()- Filters PII from multiple documents.

Pipeline Position:
    Document Retrieval -> Document Safety -> Context Validation
    -> PII Filtering -> LLM Generation

Note:
    spaCy NER is optional. Regex-based detection works without spaCy.
    The spaCy model en_core_web_sm must be installed for NER detection.
    Presidio integration is not implemented in this module.
"""

import re
import logging
from functools import lru_cache
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# 1. PII PATTERNS
# ---------------------------------------------------------

PII_PATTERNS = {
    "EMAIL": re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    "PHONE": re.compile(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
    ),

    "AADHAAR": re.compile(
        r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"
    ),

    "PAN": re.compile(
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
        re.IGNORECASE
    ),

    "CREDIT_CARD": re.compile(
        r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"
    ),
}


# ---------------------------------------------------------
# 2. OPTIONAL SPACY NER MODEL
# ---------------------------------------------------------

@lru_cache(maxsize=1)
def _load_ner_model():
    """
    Load the spaCy English NER model once and reuse it.

    Returns:
        Loaded spaCy model, or None if spaCy/model is unavailable.
    """
    try:
        import spacy

        return spacy.load("en_core_web_sm")

    except (ImportError, OSError) as exc:
        logger.warning(
            "spaCy NER is unavailable. Using regex detection only: %s",
            type(exc).__name__
        )
        return None


def _detect_pii_with_ner(text: str) -> list[dict]:
    """
    Detect personal names and locations using spaCy NER.

    Detection Approach:
        ML-based Named Entity Recognition using spaCy.

    Args:
        text: Text to analyze.

    Returns:
        List of detected entities with their positions and categories.
    """
    nlp = _load_ner_model()

    if nlp is None:
        return []

    doc = nlp(text)
    detected_entities = []

    entity_mapping = {
        "PERSON": "PERSON",
        "GPE": "LOCATION",
        "LOC": "LOCATION",
    }

    for entity in doc.ents:
        category = entity_mapping.get(entity.label_)

        if category:
            value = entity.text
            start = entity.start_char
            end = entity.end_char

            # Remove descriptive prefixes from detected person names.
            if category == "PERSON":
                prefix_pattern = (
                    r"(?i)^(?:customer|client|user|employee|"
                    r"patient|name)\s*[:\-]?\s+"
                )

                prefix_match = re.match(prefix_pattern, value)

                if prefix_match:
                    prefix_length = prefix_match.end()
                    value = value[prefix_length:]
                    start += prefix_length

            if value.strip():
                detected_entities.append({
                    "type": category,
                    "value": value,
                    "start": start,
                    "end": end,
                    "detected_by": "NER",
                })

    return detected_entities



# ---------------------------------------------------------
# 3. DETECT PII
# ---------------------------------------------------------

def detect_pii(text: str, use_ner: bool = True) -> list[dict]:
    """
    Detect PII using regex patterns and optional spaCy NER.

    Args:
        text: Text in which PII should be detected.
        use_ner: Whether to enable optional spaCy NER detection.

    Returns:
        List of detected PII entities with positions and categories.
    """
    if not isinstance(text, str) or not text.strip():
        return []

    detected_entities = []

    # Rule-based detection
    for category, pattern in PII_PATTERNS.items():
        for match in pattern.finditer(text):
            detected_entities.append({
                "type": category,
                "value": match.group(),
                "start": match.start(),
                "end": match.end(),
                "detected_by": "REGEX",
            })

    # ML-based detection
    if use_ner:
        detected_entities.extend(_detect_pii_with_ner(text))

    # Remove overlapping detections.
    # Regex matches take priority over NER matches.
    detected_entities.sort(
        key=lambda item: (
            item["start"],
            0 if item["detected_by"] == "REGEX" else 1,
            -(item["end"] - item["start"]),
        )
    )

    filtered_entities = []
    last_end = -1

    for entity in detected_entities:
        if entity["start"] >= last_end:
            filtered_entities.append(entity)
            last_end = entity["end"]

    return filtered_entities


# ---------------------------------------------------------
# 4. REDACT PII
# ---------------------------------------------------------

def redact_pii(text: str, use_ner: bool = True) -> dict:
    """
    Replace detected PII with category-based placeholders.

    Args:
        text: Original text containing possible PII.
        use_ner: Whether to enable optional spaCy NER.

    Returns:
        Dictionary containing redacted text and detection details.
    """
    if not isinstance(text, str):
        raise TypeError("Text must be a string.")

    entities = detect_pii(text, use_ner=use_ner)

    redacted_text = text

    # Replace from right to left to preserve original positions.
    for entity in reversed(entities):
        start = entity["start"]
        end = entity["end"]
        placeholder = f"[{entity['type']}]"

        redacted_text = (
            redacted_text[:start]
            + placeholder
            + redacted_text[end:]
        )

    return {
        "redacted_text": redacted_text,
        "detected_pii": entities,
        "pii_count": len(entities),
        "pii_found": bool(entities),
    }


# ---------------------------------------------------------
# 5. FILTER ONE DOCUMENT
# ---------------------------------------------------------

def filter_document_pii(
    document: Any,
    use_ner: bool = True
) -> dict:
    """
    Detect and redact PII from a string or LangChain Document.

    Args:
        document: String or LangChain Document containing page_content.
        use_ner: Whether to enable optional spaCy NER.

    Returns:
        Dictionary containing the filtered document and PII details.
        Original document metadata is preserved when possible.
    """
    is_langchain_document = hasattr(document, "page_content")

    if is_langchain_document:
        original_content = document.page_content
    elif isinstance(document, str):
        original_content = document
    else:
        raise TypeError(
            "Document must be a string or have a page_content attribute."
        )

    result = redact_pii(original_content, use_ner=use_ner)

    if is_langchain_document:
        filtered_document = document.model_copy(deep=True)
        filtered_document.page_content = result["redacted_text"]
    else:
        filtered_document = result["redacted_text"]

    return {
        "document": filtered_document,
        "pii_detected": result["detected_pii"],
        "pii_count": result["pii_count"],
        "pii_found": result["pii_found"],
    }


# ---------------------------------------------------------
# 6. FILTER MULTIPLE DOCUMENTS
# ---------------------------------------------------------

def filter_documents_pii(
    documents: list,
    use_ner: bool = True
) -> dict:
    """
    Detect and redact PII from multiple retrieved documents.

    Args:
        documents: List of strings or LangChain Documents.
        use_ner: Whether to enable optional spaCy NER.

    Returns:
        Dictionary containing filtered documents and summary counts.
    """
    filtered_documents = []
    total_pii_detected = 0
    document_results = []

    for document in documents:
        result = filter_document_pii(
            document,
            use_ner=use_ner
        )

        filtered_documents.append(result["document"])
        document_results.append(result)

        total_pii_detected += result["pii_count"]

    return {
        "documents": filtered_documents,
        "document_results": document_results,
        "total_documents": len(documents),
        "total_pii_detected": total_pii_detected,
    }


# =============================================================================
# PII FILTERING - WORKFLOW & FLOWCHART
# =============================================================================
#
# NUMBERED WORKFLOW:
#
# 1. filter_documents_pii() receives the retrieved documents and processes
#    each document by calling filter_document_pii().
#
# 2. filter_document_pii() accepts either a string or a LangChain Document
#    and extracts its text content.
#
# 3. redact_pii() calls detect_pii() to identify sensitive information.
#
# 4. Rule-based regex patterns detect emails, phone numbers, Aadhaar,
#    PAN, and credit card numbers.
#
# 5. If use_ner=True, optional spaCy NER detects personal names and locations.
#
# 6. Overlapping detections are removed, with regex detections given priority
#    over NER detections.
#
# 7. Detected PII is replaced with category-based placeholders such as
#    [EMAIL], [PHONE], and [PERSON].
#
# 8. For LangChain Documents, the filtered text is stored in a copied
#    document, preserving the original document and its metadata.
#
# 9. filter_documents_pii() collects all filtered documents and returns
#    individual detection details and the total PII count.
#
# 10. The calling RAG pipeline should pass the filtered documents to the
#     LLM instead of exposing the original sensitive information.
#
# ASCII FLOWCHART:
#
#                  Retrieved Documents
#                          |
#                          v
#                 filter_documents_pii()
#                          |
#                          v
#                 filter_document_pii()
#                          |
#                          v
#                    redact_pii()
#                          |
#                          v
#                     detect_pii()
#                          |
#                 +--------+--------+
#                 |                 |
#             Regex Check       Optional spaCy
#                 |                 |
#                 +--------+--------+
#                          |
#                          v
#                Remove Overlapping Results
#                          |
#                          v
#                    Redact PII
#                          |
#                          v
#                 Replace with Placeholders
#                          |
#                          v
#                 Return Filtered Documents
#                          |
#                          v
#                  Pass to LLM Pipeline
#
# IMPORTANT NOTES:
#
# - Regex detection works without spaCy.
# - spaCy NER is optional and requires en_core_web_sm.
# - Presidio integration is not implemented.
#
# =============================================================================