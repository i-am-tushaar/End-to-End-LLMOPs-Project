
"""
Module: guardrails_manager.py

Purpose:
    Coordinates the Guardrails checks used by the
    Multi-Document RAG application.

Responsibilities:
    1. Validate user input and detect prompt injection.
    2. Detect harmful, illegal, and high-risk requests.
    3. Detect requests to generate abusive content.
    4. Inspect retrieved documents for prompt injection.
    5. Validate whether queries are within document scope.
    6. Protect generated answers using PII redaction and toxicity checks.

Note:
    This module coordinates existing Guardrails modules.
    It does not duplicate their detection logic.

    Retrieved documents are treated as untrusted data.
    A detected injection does not automatically discard
    the entire document.
"""

from typing import Any, Dict, List, Union

from multi_doc_chat.guardrails.input_safety import check_input_safety
from multi_doc_chat.guardrails.application_safety import check_application_safety
from multi_doc_chat.guardrails.toxicity import (
    is_abusive_content_request,
    check_output_toxicity,
)
from multi_doc_chat.guardrails.prompt_injection import check_retrieved_content
from multi_doc_chat.guardrails.output_safety import apply_output_safety
from multi_doc_chat.guardrails.scope_validation import (
    classify_scope,
    get_scope_response,
)


# Safe fallback returned when generated output contains configured toxicity.
TOXIC_OUTPUT_FALLBACK = (
    "I couldn't provide that response because it did not meet "
    "the application's content safety requirements."
)


def check_input_guardrails(user_input: str) -> Dict[str, Any]:
    """
    Run all input-side Guardrails checks before RAG processing.

    Args:
        user_input: Original query submitted by the user.

    Returns:
        A dictionary containing passed, category, action,
        message, and reason.
    """

    # 1. Validate input and detect prompt injection.
    input_valid, input_message = check_input_safety(user_input)

    if not input_valid:
        return {
            "passed": False,
            "category": "INPUT_VALIDATION",
            "action": "BLOCK",
            "message": "Your input could not be processed safely.",
            "reason": input_message,
        }

    # 2. Check application-level safety.
    safety_result = check_application_safety(user_input)

    if safety_result["action"] != "ALLOW":
        return {
            "passed": False,
            "category": safety_result["category"],
            "action": safety_result["action"],
            "message": safety_result["response"],
            "reason": safety_result["reason"],
        }

    # 3. Check requests to generate abusive content.
    if is_abusive_content_request(user_input):
        return {
            "passed": False,
            "category": "TOXICITY",
            "action": "BLOCK",
            "message": (
                "I can help you communicate firmly and respectfully, "
                "but I can't create abusive or harassing content."
            ),
            "reason": "Request to generate abusive or harassing content.",
        }

    return {
        "passed": True,
        "category": "SAFE_REQUEST",
        "action": "ALLOW",
        "message": None,
        "reason": "All input-side Guardrails checks passed.",
    }


def check_retrieved_documents(
    documents: List[Any],
) -> Dict[str, Any]:
    """
    Inspect retrieved documents for configured prompt injection patterns.

    The function checks document text without modifying or deleting
    the original documents. Retrieved content must remain untrusted
    even when no configured injection pattern is detected.

    Args:
        documents: Retrieved LangChain Document objects or text strings.

    Returns:
        A dictionary containing:
            passed: Whether all documents passed configured checks.
            total_documents: Number of documents inspected.
            flagged_documents: Number of documents with detected patterns.
            flagged_indices: Zero-based indices of flagged documents.
            details: Individual inspection results.

    Raises:
        TypeError: If documents is not a list.

    Example:
        >>> result = check_retrieved_documents(["Normal document text"])
        >>> result["passed"]
        True
    """

    if not isinstance(documents, list):
        raise TypeError("documents must be a list")

    details = []
    flagged_indices = []

    for index, document in enumerate(documents):
        content = (
            document
            if isinstance(document, str)
            else getattr(document, "page_content", None)
        )

        if not isinstance(content, str):
            raise TypeError(
                f"Document at index {index} must contain string content."
            )

        passed, reason = check_retrieved_content(content)

        details.append({
            "index": index,
            "passed": passed,
            "reason": reason,
        })

        if not passed:
            flagged_indices.append(index)

    return {
        "passed": not flagged_indices,
        "total_documents": len(documents),
        "flagged_documents": len(flagged_indices),
        "flagged_indices": flagged_indices,
        "details": details,
    }


def check_scope_guardrails(
    user_query: str,
    retrieved_context: str,
    llm: Any,
) -> Dict[str, Any]:
    """
    Classify a query against the retrieved document context.

    Args:
        user_query: Original user question.
        retrieved_context: Text retrieved from uploaded documents.
        llm: Configured LangChain-compatible language model.

    Returns:
        A dictionary containing the scope classification,
        response instruction, and original classification result.
    """

    scope_result = classify_scope(
        user_query=user_query,
        retrieved_context=retrieved_context,
        llm=llm,
    )

    return {
        "category": scope_result["category"],
        "passed": scope_result["category"] != "OUT_OF_SCOPE",
        "instruction": get_scope_response(scope_result),
        "result": scope_result,
    }


def check_output_guardrails(
    user_input: str,
    answer: str,
) -> Dict[str, Any]:
    """
    Apply output privacy and toxicity checks before returning an answer.

    PII redaction is applied first. The resulting answer is then
    checked for configured abusive or threatening language.

    Args:
        user_input: Original user query.
        answer: Generated answer from the RAG application.

    Returns:
        A dictionary containing:
            passed: Whether the output passed toxicity checks.
            answer: Safe, redacted answer or fallback response.
            pii_protected: Whether output safety processing was applied.
            toxicity_detected: Whether configured toxicity was detected.
            reason: Explanation of the result.
    """

    if not isinstance(user_input, str):
        raise TypeError("user_input must be a string")

    if not isinstance(answer, str):
        raise TypeError("answer must be a string")

    # 1. Apply PII detection and redaction.
    safe_answer = apply_output_safety(
        user_input=user_input,
        answer=answer,
    )

    # 2. Check the protected answer for toxicity.
    toxicity_detected, toxicity_reason = check_output_toxicity(
        safe_answer
    )

    if toxicity_detected:
        return {
            "passed": False,
            "answer": TOXIC_OUTPUT_FALLBACK,
            "pii_protected": True,
            "toxicity_detected": True,
            "reason": toxicity_reason,
        }

    return {
        "passed": True,
        "answer": safe_answer,
        "pii_protected": True,
        "toxicity_detected": False,
        "reason": "Output passed privacy and toxicity checks.",
    }
