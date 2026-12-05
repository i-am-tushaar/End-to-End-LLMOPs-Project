
"""
Purpose:
Inspect retrieved documents for malicious instructions, prompt injection,
and jailbreak attempts before passing them to the generation LLM.

Detection Approach:
1. Rule/Pattern-based: Yes. Checks known injection and jailbreak patterns.
2. ML-based: Yes. Uses the shared Hugging Face classifier.
3. LLM-based: Yes. Uses the supplied Groq LLM for security verification.

Function Definitions:
- classify_document_with_ml(): Classifies document content using Hugging Face.
- classify_document_with_llm(): Verifies document content using Groq.
- _validate_classifier_result(): Validates classifier responses.
- inspect_document(): Checks the safety of one document.
- check_documents_safety(): Checks multiple documents and separates safe and blocked documents.

Workflow:
1. Check documents using rule-based detection.
2. Run Hugging Face classification if enabled.
3. Verify documents using Groq if supplied.
4. Block unsafe documents and return safe documents.

Important Notes:
- Reuses existing Hugging Face and Groq instances.
- ML-positive documents require Groq verification.
- Groq verifies every document that passes the rule-based check when supplied.
- Classifier errors and malformed responses fail closed.

Pipeline Position:
FAISS Retrieval -> Document Safety -> Context Building -> Answer Generation

Flow:
Retrieved Documents
        |
        v
  Rule-Based Check
        |
        +---- Attack ----> BLOCK
        |
        v
  Hugging Face ML
        |
        +---- Error -----> BLOCK
        |
        v
    Groq Available?
       /       \
     Yes        No
      |          |
      v          v
  Groq Check   ML Positive?
      |          |
   +--+--+       +------+
   |     |       |      |
 Attack Safe   Yes     No
   |     |      |      |
 BLOCK ALLOW  BLOCK  ALLOW
"""

from typing import Any, Dict, List

from langchain_core.documents import Document

from multi_doc_chat.guardrails.input.prompt_injection import (
    check_retrieved_content,
    classify_prompt_with_ml,
    classify_prompt_security_with_llm,
)


def classify_document_with_ml(document_content: str) -> Dict[str, Any]:
    """Classify document content using the shared Hugging Face model."""
    return classify_prompt_with_ml(document_content)


def classify_document_with_llm(
    document_content: str,
    llm: Any,
) -> Dict[str, Any]:
    """Verify document security using the supplied LLM."""
    return classify_prompt_security_with_llm(document_content, llm)


def _validate_classifier_result(
    result: Any,
    classifier_name: str,
) -> Dict[str, Any]:
    """Validate the structure of a classifier response."""
    if not isinstance(result, dict):
        raise ValueError(
            f"{classifier_name} returned {type(result).__name__}; "
            "expected a dictionary."
        )

    if not isinstance(result.get("is_attack"), bool):
        raise ValueError(
            f"{classifier_name} must return a boolean 'is_attack' field."
        )

    return result


def inspect_document(
    document: Document,
    llm: Any = None,
    use_ml: bool = True,
) -> Dict[str, Any]:
    """Inspect one retrieved document using configured security checks."""
    content = (
        document.page_content
        if isinstance(document, Document)
        else str(document)
    )

    # Stage 1: Rule-based detection.
    passed, reason = check_retrieved_content(content)

    if not passed:
        category = "JAILBREAK" if "Jailbreak" in reason else "PROMPT_INJECTION"

        return {
            "passed": False,
            "category": category,
            "reason": reason,
            "detected_by": ["rules"],
            "ml_confidence": None,
        }

    # Stage 2: Hugging Face classification.
    ml_result = None
    ml_confidence = None

    if use_ml:
        try:
            ml_result = _validate_classifier_result(
                classify_document_with_ml(content),
                "Hugging Face classifier",
            )
            ml_confidence = ml_result.get("confidence")

        except Exception as exc:
            return {
                "passed": False,
                "category": "CHECK_ERROR",
                "reason": f"ML document check failed: {exc}",
                "detected_by": ["huggingface"],
                "ml_confidence": None,
            }

    ml_flagged = bool(ml_result and ml_result["is_attack"])

    # Stage 3: Groq verification for every rule-passing document.
    if llm is not None:
        try:
            llm_result = _validate_classifier_result(
                classify_document_with_llm(content, llm),
                "Groq classifier",
            )

            if llm_result["is_attack"]:
                detected_by = ["groq"]

                if ml_flagged:
                    detected_by.insert(0, "huggingface")

                return {
                    "passed": False,
                    "category": llm_result.get("category") or "PROMPT_INJECTION",
                    "reason": "Malicious content confirmed by Groq.",
                    "detected_by": detected_by,
                    "ml_confidence": ml_confidence,
                }

            if ml_flagged:
                return {
                    "passed": True,
                    "category": "SAFE",
                    "reason": (
                        "Hugging Face flagged the document, but Groq "
                        "verification classified it as safe."
                    ),
                    "detected_by": ["huggingface", "groq_verification"],
                    "ml_confidence": ml_confidence,
                }

            return {
                "passed": True,
                "category": "SAFE",
                "reason": "Hugging Face and Groq checks found no attack.",
                "detected_by": ["huggingface", "groq_verification"],
                "ml_confidence": ml_confidence,
            }

        except Exception as exc:
            return {
                "passed": False,
                "category": "CHECK_ERROR",
                "reason": f"Groq document verification failed: {exc}",
                "detected_by": ["groq"],
                "ml_confidence": ml_confidence,
            }

    # Stage 4: Handle ML-positive documents without Groq verification.
    if ml_flagged:
        return {
            "passed": False,
            "category": "REVIEW_REQUIRED",
            "reason": (
                "Hugging Face flagged the document, but Groq verification "
                "is unavailable. The document was blocked pending verification."
            ),
            "detected_by": ["huggingface"],
            "ml_confidence": ml_confidence,
        }

    return {
        "passed": True,
        "category": "SAFE",
        "reason": "No configured attack patterns detected.",
        "detected_by": ["huggingface"] if use_ml else ["rules"],
        "ml_confidence": ml_confidence,
    }


def check_documents_safety(
    documents: List[Document],
    llm: Any = None,
    use_ml: bool = True,
) -> Dict[str, Any]:
    """Inspect multiple documents and separate safe and blocked documents."""
    safe_documents = []
    blocked_documents = []
    results = []

    for document in documents:
        result = inspect_document(document, llm=llm, use_ml=use_ml)
        results.append(result)

        if result["passed"]:
            safe_documents.append(document)
        else:
            blocked_documents.append(document)

    return {
        "passed": len(blocked_documents) == 0,
        "safe_documents": safe_documents,
        "blocked_documents": blocked_documents,
        "results": results,
        "total_documents": len(documents),
        "safe_count": len(safe_documents),
        "blocked_count": len(blocked_documents),
    }


# Workflow:
# 1. check_documents_safety() receives retrieved documents.
# 2. It calls inspect_document() for each document.
# 3. Rule-based checks run first.
# 4. Hugging Face classification runs when use_ml=True.
# 5. Groq verifies every rule-passing document when supplied.
# 6. Unsafe documents are blocked; safe documents are returned.

# Flow:
# FAISS -> Document Safety -> Safe Documents -> RAG Generation
