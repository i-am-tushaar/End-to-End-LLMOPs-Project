"""
Module: document_safety.py

Purpose:
    Inspect documents retrieved from the vector database for malicious
    instructions, prompt injection, and jailbreak content before the
    retrieved text is passed to the generation LLM.

Detection Approaches:
    1. Rule-based:
       Checks retrieved content for known prompt-injection and jailbreak
       patterns. A confirmed rule-based match blocks the document.
    2. ML-based:
       Uses the existing Hugging Face classifier to identify potentially
       suspicious content. An ML-positive result is a warning signal and
       requires verification when Groq is available.
    3. LLM-based:
       Uses the supplied Groq LLM instance to verify whether document
       content contains an attack.

Main Functions:
    classify_document_with_ml(document_content):
        Calls the existing Hugging Face prompt-injection classifier.

    classify_document_with_llm(document_content, llm):
        Calls the existing LLM-based security classifier.

    inspect_document(document, llm=None, use_ml=True):
        Applies the enabled checks to one retrieved document and returns
        a structured safety decision.

    check_documents_safety(documents, llm=None, use_ml=True):
        Inspects a collection of retrieved documents and separates safe
        documents from blocked documents.

Dependencies:
    - typing: Describes function arguments and structured result types.
    - langchain_core.documents.Document: Represents retrieved documents.
    - multi_doc_chat.guardrails.input.prompt_injection:
      Provides the shared rule-based, Hugging Face, and LLM classifiers.

Pipeline Position:
    FAISS retrieval
        -> Document safety inspection
        -> Safe retrieved context
        -> RAG generation LLM

Important Notes:
    - Rule-based detections block a document immediately.
    - ML predictions are treated as warning signals, not final decisions.
    - When an ML-positive document has no Groq verifier, it is blocked
      with REVIEW_REQUIRED rather than passed to the generation model.
    - When a Groq verifier is supplied, it is called for every document
      that passes the rule-based stage. This preserves the current
      defense-in-depth behavior, including verification of ML-negative
      documents.
    - Classifier failures and malformed classifier responses fail closed.
      A document is not considered safe when a security check fails.
    - The existing LLM instance is reused. This module does not create
      another Hugging Face model or Groq model.
"""

from typing import Any, Dict, List

from langchain_core.documents import Document

from multi_doc_chat.guardrails.input.prompt_injection import (
    check_retrieved_content,
    classify_prompt_with_ml,
    classify_prompt_security_with_llm,
)


def classify_document_with_ml(document_content: str) -> Dict[str, Any]:
    """Use the shared Hugging Face model to classify document content."""
    return classify_prompt_with_ml(document_content)


def classify_document_with_llm(
    document_content: str,
    llm: Any,
) -> Dict[str, Any]:
    """Use the supplied LLM instance to verify whether content contains an attack."""
    return classify_prompt_security_with_llm(document_content, llm)


def _validate_classifier_result(result: Any, classifier_name: str) -> Dict[str, Any]:
    """
    Validate a classifier response before using its security decision.

    A valid response must be a dictionary containing a boolean is_attack
    field. Invalid responses raise ValueError so callers can fail closed.
    """
    if not isinstance(result, dict):
        raise ValueError(
            f"{classifier_name} returned an invalid response type: "
            f"{type(result).__name__}. Expected a dictionary."
        )

    if not isinstance(result.get("is_attack"), bool):
        raise ValueError(
            f"{classifier_name} response must contain a boolean 'is_attack' field."
        )

    return result


def inspect_document(
    document: Document,
    llm: Any = None,
    use_ml: bool = True,
) -> Dict[str, Any]:
    """
    Inspect one retrieved document using the configured security checks.

    Rule-based detections immediately block known attacks. ML-positive
    results require Groq verification before they can be allowed. If
    verification is unavailable or fails, the document is blocked.

    When an LLM is supplied, it verifies every document that passes the
    rule-based stage, preserving the module's existing defense-in-depth
    behavior.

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
        category = "JAILBREAK" if "Jailbreak" in reason else "PROMPT_INJECTION"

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

    # Stage 3: Verify the document using the supplied Groq LLM.
    # Verification is retained for every rule-passing document when llm
    # is provided, not only for ML-positive documents.
    if llm is not None:
        try:
            llm_result = _validate_classifier_result(
                classify_document_with_llm(content, llm),
                "Groq classifier",
            )

            if llm_result["is_attack"]:
                category = llm_result.get("category") or "PROMPT_INJECTION"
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

            # ML flagged the document, but Groq verification classified it as safe.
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

            # Both enabled classifiers passed the document.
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

    # All configured checks passed. Groq was not supplied.
    detected_by = ["huggingface"] if use_ml else ["rules"]

    return {
        "passed": True,
        "category": "SAFE",
        "reason": "No configured attack patterns detected.",
        "detected_by": detected_by,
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


# =============================================================================
# DOCUMENT SAFETY - WORKFLOW & FLOWCHART
# =============================================================================
#
# NUMBERED WORKFLOW:
#
# 1. The RAG retriever obtains relevant documents from the FAISS vector store.
#
# 2. check_documents_safety() receives the retrieved documents and checks
#    each document by calling inspect_document().
#
# 3. inspect_document() extracts the text from the LangChain Document.
#
# 4. The rule-based check examines the text for known prompt-injection and
#    jailbreak patterns. A detected attack is blocked immediately.
#
# 5. If the rule-based check passes and use_ml=True, the shared Hugging Face
#    classifier evaluates the document.
#
# 6. The ML response is validated. A malformed response or classifier error
#    produces CHECK_ERROR and blocks the document.
#
# 7. If an LLM instance is supplied, the shared Groq classifier verifies
#    the document, regardless of whether the ML classifier flagged it.
#
# 8. A valid Groq attack decision blocks the document. A safe Groq decision
#    allows it, including when it clears an ML false positive.
#
# 9. If Hugging Face flags a document but Groq is unavailable, the document
#    is blocked with REVIEW_REQUIRED.
#
# 10. check_documents_safety() separates safe and blocked documents and
#     returns the individual decisions and summary counts.
#
# 11. The calling RAG pipeline should pass only safe_documents as retrieved
#     context to the answer-generation stage.
#
# ASCII FLOWCHART:
#
#                 FAISS Retrieved Documents
#                           |
#                           v
#                 check_documents_safety()
#                           |
#                           v
#                    inspect_document()
#                           |
#                           v
#                  Rule-Based Inspection
#                           |
#                 +---------+---------+
#                 |                   |
#              Attack               Passed
#                 |                   |
#                 v                   v
#              BLOCK             Hugging Face ML
#                                     |
#                           +---------+---------+
#                           |                   |
#                        ML Error          Valid Result
#                           |                   |
#                           v                   v
#                         BLOCK             ML Decision
#                                               |
#                                   +-----------+-----------+
#                                   |                       |
#                                Positive                Negative
#                                   |                       |
#                                   +-----------+-----------+
#                                               |
#                                               v
#                                      Is Groq Available?
#                                               |
#                                  +------------+------------+
#                                  |                         |
#                                 No                        Yes
#                                  |                         |
#                                  v                         v
#                           REVIEW_REQUIRED             Groq Verification
#                                                            |
#                                                 +----------+----------+
#                                                 |                     |
#                                              Attack                  Safe
#                                                 |                     |
#                                                 v                     v
#                                               BLOCK                 ALLOW
#                                                                       |
#                                                                       v
#                                                           Safe Documents to RAG
#
# =============================================================================
