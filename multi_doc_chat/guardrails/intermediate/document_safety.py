
"""
Module: Document Safety

Purpose:
    Detect malicious instructions in documents retrieved from the vector database.

Detection Approaches:
    - Rule-based: Detects known prompt injection and jailbreak patterns.
    - ML-based: Uses a Hugging Face prompt injection classifier to identify
      potentially suspicious content.
    - LLM-based: Uses Groq to verify suspicious content and classify attacks.

Main Functions:
    - classify_document_with_ml(): Runs Hugging Face classification.
    - classify_document_with_llm(): Runs Groq classification.
    - inspect_document(): Combines rule-based, ML, and LLM checks.
    - check_documents_safety(): Checks multiple retrieved documents.

Pipeline Position:
    After FAISS retrieval and before retrieved context reaches the generation LLM.

Important:
    ML predictions are treated as warning signals, not final security decisions.
    ML-positive documents require Groq verification before being blocked.
"""

from typing import Any, Dict, List

from langchain_core.documents import Document

from multi_doc_chat.guardrails.input.prompt_injection import (
    check_retrieved_content,
    classify_prompt_with_ml,
    classify_prompt_security_with_llm,
)


def classify_document_with_ml(document_content: str) -> Dict[str, Any]:
    """Use the cached Hugging Face model to classify document content."""
    return classify_prompt_with_ml(document_content)


def classify_document_with_llm(
    document_content: str,
    llm: Any,
) -> Dict[str, Any]:
    """Use Groq to verify whether document content contains an attack."""
    return classify_prompt_security_with_llm(document_content, llm)


def inspect_document(
    document: Document,
    llm: Any = None,
    use_ml: bool = True,
) -> Dict[str, Any]:
    """
    Inspect one retrieved document using multiple security checks.

    Rule-based detections immediately block known attacks. ML detections
    are verified by Groq before a document is blocked.

    Args:
        document: Retrieved LangChain Document or document-like content.
        llm: Existing Groq LLM instance used for verification.
        use_ml: Whether to enable Hugging Face classification.

    Returns:
        Dictionary containing the safety decision, category, reason,
        detection methods, and ML confidence when available.
    """
    content = (
        document.page_content
        if isinstance(document, Document)
        else str(document)
    )

    # Stage 1: Check known injection and jailbreak patterns.
    passed, reason = check_retrieved_content(content)

    if not passed:
        category = (
            "JAILBREAK"
            if "Jailbreak" in reason
            else "PROMPT_INJECTION"
        )

        return {
            "passed": False,
            "category": category,
            "reason": reason,
            "detected_by": ["rules"],
            "ml_confidence": None,
        }

    ml_result = None
    ml_confidence = None

    # Stage 2: Use Hugging Face to identify suspicious content.
    if use_ml:
        try:
            ml_result = classify_document_with_ml(content)
            ml_confidence = ml_result.get("confidence")

        except Exception as exc:
            return {
                "passed": False,
                "category": "CHECK_ERROR",
                "reason": f"ML document check failed: {exc}",
                "detected_by": ["huggingface"],
                "ml_confidence": None,
            }

    ml_flagged = bool(ml_result and ml_result.get("is_attack", False))

    # Stage 3: Verify the document using Groq.
    # Groq verifies ML-positive content instead of automatically blocking it.
    if llm is not None:
        try:
            llm_result = classify_document_with_llm(content, llm)

            if llm_result.get("is_attack", False):
                category = llm_result.get(
                    "category",
                    "PROMPT_INJECTION",
                )

                detected_by = ["groq"]

                if ml_flagged:
                    detected_by.insert(0, "huggingface")

                return {
                    "passed": False,
                    "category": category,
                    "reason": "Malicious content confirmed by Groq.",
                    "detected_by": detected_by,
                    "ml_confidence": ml_confidence,
                }

            # ML flagged the document, but Groq classified it as safe.
            if ml_flagged:
                return {
                    "passed": True,
                    "category": "SAFE",
                    "reason": (
                        "Hugging Face flagged the document, but Groq "
                        "verification classified it as safe."
                    ),
                    "detected_by": [
                        "huggingface",
                        "groq_verification",
                    ],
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

    # An ML-positive document must not pass without Groq verification.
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

    # All enabled checks passed.
    return {
        "passed": True,
        "category": "SAFE",
        "reason": "No configured attack patterns detected.",
        "detected_by": [],
        "ml_confidence": ml_confidence,
    }


def check_documents_safety(
    documents: List[Document],
    llm: Any = None,
    use_ml: bool = True,
) -> Dict[str, Any]:
    """
    Inspect multiple documents and separate safe and blocked documents.

    Args:
        documents: List of retrieved LangChain Documents.
        llm: Existing Groq LLM instance used for verification.
        use_ml: Whether to enable Hugging Face classification.

    Returns:
        Summary containing safe documents, blocked documents,
        individual results, and document counts.
    """
    safe_documents = []
    blocked_documents = []
    results = []

    for document in documents:
        result = inspect_document(
            document,
            llm=llm,
            use_ml=use_ml,
        )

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
