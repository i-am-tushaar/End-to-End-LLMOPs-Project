
r"""
Purpose:
Detect and redact PII from retrieved documents before LLM generation.

Detection Approach:
1. Rule-based: Regex detects emails, Indian phone numbers, Aadhaar, PAN, and credit cards.
2. ML-based: Optional spaCy NER detects personal names and locations.
3. Redaction: Replaces detected values with category-based placeholders.

Function Definitions:
- _load_ner_model(): Loads and caches the optional spaCy model.
- _detect_pii_with_ner(): Detects names and locations.
- detect_pii(): Combines regex and NER detection.
- redact_pii(): Replaces detected PII.
- filter_document_pii(): Filters one document.
- filter_documents_pii(): Filters multiple documents.

Workflow:
1. Receive retrieved documents.
2. Detect PII using regex and optional spaCy.
3. Remove overlapping detections.
4. Replace sensitive values with placeholders.
5. Return filtered documents and detection details.

Important Notes:
- Regex detection works without spaCy.
- spaCy requires the en_core_web_sm model.
- Presidio integration is not implemented.
- Original LangChain documents are copied before modification.

Pipeline Position:
Retrieval -> Document Safety -> Context Validation -> PII Filtering -> LLM

Flow:
Retrieved Documents
        |
        v
filter_documents_pii()
        |
        v
filter_document_pii()
        |
        v
    redact_pii()
        |
        v
    detect_pii()
      /     \
   Regex   spaCy
      \     /
        v
 Remove Overlaps
        |
        v
 Replace with Placeholders
        |
        v
 Return Filtered Documents
"""

import logging
import re
from functools import lru_cache
from typing import Any

logger = logging.getLogger(__name__)

PII_PATTERNS = {
    "EMAIL": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "PHONE": re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"),
    "AADHAAR": re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"),
    "PAN": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE),
    "CREDIT_CARD": re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
}


@lru_cache(maxsize=1)
def _load_ner_model():
    """Load and cache the optional spaCy NER model."""
    try:
        import spacy
        return spacy.load("en_core_web_sm")
    except (ImportError, OSError) as exc:
        logger.warning("spaCy unavailable; using regex only: %s", type(exc).__name__)
        return None


def _detect_pii_with_ner(text: str) -> list[dict]:
    """Detect personal names and locations using spaCy NER."""
    nlp = _load_ner_model()
    if nlp is None:
        return []

    entities = []
    mapping = {"PERSON": "PERSON", "GPE": "LOCATION", "LOC": "LOCATION"}

    for entity in nlp(text).ents:
        category = mapping.get(entity.label_)
        if not category:
            continue

        value, start, end = entity.text, entity.start_char, entity.end_char

        if category == "PERSON":
            prefix = re.match(
                r"(?i)^(?:customer|client|user|employee|patient|name)\s*[:\-]?\s+",
                value,
            )
            if prefix:
                start += prefix.end()
                value = value[prefix.end():]

        if value.strip():
            entities.append({
                "type": category,
                "value": value,
                "start": start,
                "end": end,
                "detected_by": "NER",
            })

    return entities


def detect_pii(text: str, use_ner: bool = True) -> list[dict]:
    """Detect PII using regex and optional spaCy NER."""
    if not isinstance(text, str) or not text.strip():
        return []

    entities = [
        {
            "type": category,
            "value": match.group(),
            "start": match.start(),
            "end": match.end(),
            "detected_by": "REGEX",
        }
        for category, pattern in PII_PATTERNS.items()
        for match in pattern.finditer(text)
    ]

    if use_ner:
        entities.extend(_detect_pii_with_ner(text))

    entities.sort(key=lambda item: (
        item["start"],
        0 if item["detected_by"] == "REGEX" else 1,
        -(item["end"] - item["start"]),
    ))

    filtered, last_end = [], -1
    for entity in entities:
        if entity["start"] >= last_end:
            filtered.append(entity)
            last_end = entity["end"]

    return filtered


def redact_pii(text: str, use_ner: bool = True) -> dict:
    """Replace detected PII with category-based placeholders."""
    if not isinstance(text, str):
        raise TypeError("Text must be a string.")

    entities = detect_pii(text, use_ner)
    redacted = text

    for entity in reversed(entities):
        start, end = entity["start"], entity["end"]
        redacted = redacted[:start] + f"[{entity['type']}]" + redacted[end:]

    return {
        "redacted_text": redacted,
        "detected_pii": entities,
        "pii_count": len(entities),
        "pii_found": bool(entities),
    }


def filter_document_pii(document: Any, use_ner: bool = True) -> dict:
    """Filter PII from a string or LangChain Document."""
    is_document = hasattr(document, "page_content")

    if is_document:
        content = document.page_content
    elif isinstance(document, str):
        content = document
    else:
        raise TypeError("Document must be a string or have a page_content attribute.")

    result = redact_pii(content, use_ner)

    if is_document:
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


def filter_documents_pii(documents: list, use_ner: bool = True) -> dict:
    """Filter PII from multiple documents and return summary counts."""
    results = [
        filter_document_pii(document, use_ner)
        for document in documents
    ]

    return {
        "documents": [result["document"] for result in results],
        "document_results": results,
        "total_documents": len(documents),
        "total_pii_detected": sum(result["pii_count"] for result in results),
    }
