
"""
Purpose:
Centrally coordinate input, intermediate, and output Guardrails.

Detection Approach:
1. Rule-based: Input validation, injection, toxicity, and PII.
2. ML-based: Hugging Face injection classification and spaCy NER.
3. Embedding-based: Context semantic similarity.
4. LLM-based: Document safety, scope, context, and hallucination checks.

Function Definitions:
- __init__(): Stores shared models and configuration.
- check_input(): Validates user input.
- check_retrieved_context(): Validates retrieved documents.
- check_output(): Evaluates and sanitizes generated answers.

Workflow:
1. Validate user input.
2. Check retrieved document safety.
3. Validate query scope and context quality.
4. Filter PII from retrieved documents.
5. Evaluate generated answers.
6. Check toxicity and redact output PII.

Important Notes:
- Reuses existing LLM and embedding instances.
- Partial answers are allowed with a warning.
- Unsupported answers and evaluation errors are rejected.

Pipeline Position:
RAG Pipeline -> Input -> Intermediate -> Output -> Final Response

Flow:
User Query -> check_input()
           -> Retrieval
           -> check_retrieved_context()
           -> Safe Context -> Generation
           -> check_output()
           -> Final Response
"""

# =============================================================================
# 1. IMPORT DEPENDENCIES
# =============================================================================

import logging
from typing import Any, Dict, List

from multi_doc_chat.guardrails.input.input_safety import check_input_safety
from multi_doc_chat.guardrails.input.prompt_injection import check_prompt_security
from multi_doc_chat.guardrails.input.toxicity import detect_toxicity, is_abusive_content_request

from multi_doc_chat.guardrails.intermediate.scope_validation import classify_scope, get_scope_response
from multi_doc_chat.guardrails.intermediate.document_safety import check_documents_safety
from multi_doc_chat.guardrails.intermediate.context_validation import check_context_quality
from multi_doc_chat.guardrails.intermediate.pii_filtering import filter_documents_pii

from multi_doc_chat.guardrails.output.hallucination_check import check_hallucination
from multi_doc_chat.guardrails.output.output_toxicity import check_output_toxicity
from multi_doc_chat.guardrails.output.output_safety import apply_output_safety


logger = logging.getLogger(__name__)


# =============================================================================
# 2. GUARDRAILS MANAGER
# =============================================================================

class GuardrailsManager:
    """Coordinate all Guardrails stages in the RAG pipeline."""

    def __init__(self, llm=None, embeddings=None, use_ml=True, use_ner=True, similarity_threshold=0.50):
        self.llm = llm
        self.embeddings = embeddings
        self.use_ml = use_ml
        self.use_ner = use_ner
        self.similarity_threshold = similarity_threshold

    # =========================================================================
    # 3. INPUT GUARDRAILS
    # =========================================================================

    def check_input(self, user_input: str) -> Dict[str, Any]:
        """Validate user input before document retrieval."""

        try:
            passed, message = check_input_safety(user_input)

            if not passed:
                return {"passed": False, "status": "BLOCKED", "stage": "input", "reason": message}

            security_result = check_prompt_security(user_input, llm=self.llm, use_ml=self.use_ml)

            if not isinstance(security_result, dict):
                raise ValueError("Invalid prompt security result.")

            if not security_result.get("passed", False):
                status = security_result.get("status", "BLOCKED")
                return {
                    "passed": False,
                    "status": status,
                    "stage": "input",
                    "reason": security_result.get("reason", "Prompt security check failed."),
                    "security_result": security_result,
                }

            if is_abusive_content_request(user_input):
                return {
                    "passed": False,
                    "status": "BLOCKED",
                    "stage": "input",
                    "reason": "Abusive content generation request detected.",
                }

            toxic, message = detect_toxicity(user_input)

            if toxic:
                return {"passed": False, "status": "BLOCKED", "stage": "input", "reason": message}

            return {
                "passed": True,
                "status": "PASSED",
                "stage": "input",
                "reason": "Input passed all configured checks.",
                "security_result": security_result,
            }

        except Exception as exc:
            logger.exception("Input Guardrails failed.")
            return {
                "passed": False,
                "status": "ERROR",
                "stage": "input",
                "reason": f"Input validation failed: {type(exc).__name__}: {exc}",
            }

    # =========================================================================
    # 4. INTERMEDIATE GUARDRAILS
    # =========================================================================

    def check_retrieved_context(self, user_query: str, documents: List[Any]) -> Dict[str, Any]:
        """Validate retrieved documents before answer generation."""

        try:
            # Stage 1: Document safety.
            document_result = check_documents_safety(documents, llm=self.llm, use_ml=self.use_ml)
            document_status = document_result.get("status", "BLOCKED")

            if not document_result.get("passed", False):
                return {
                    "passed": False,
                    "status": document_status,
                    "stage": "intermediate",
                    "reason": (
                        "Document safety verification failed."
                        if document_status == "ERROR"
                        else "Unsafe or unverified retrieved documents were detected."
                    ),
                    "document_safety": document_result,
                    "total_documents": document_result.get("total_documents", len(documents)),
                    "safe_count": document_result.get("safe_count", 0),
                    "blocked_count": document_result.get("blocked_count", 0),
                    "error_count": document_result.get("error_count", 0),
                }

            safe_documents = document_result.get("safe_documents", [])
            scope_result = None
            scope_response = None

            # Stage 2: Scope validation.
            if self.llm is not None:
                retrieved_context = "\n\n".join(doc.page_content for doc in safe_documents)
                scope_result = classify_scope(user_query, retrieved_context, self.llm)

                if not isinstance(scope_result, dict) or "category" not in scope_result:
                    raise ValueError("Invalid scope classification result.")

                scope_response = get_scope_response(scope_result)

                if scope_result["category"] == "OUT_OF_SCOPE":
                    return {
                        "passed": False,
                        "status": "REJECTED",
                        "stage": "intermediate",
                        "reason": "The query is outside the document scope.",
                        "document_safety": document_result,
                        "scope": scope_result,
                        "scope_response": scope_response,
                    }

            # Stage 3: Context quality.
            context_result = check_context_quality(
                user_query, safe_documents,
                embeddings=self.embeddings, llm=self.llm,
                similarity_threshold=self.similarity_threshold,
            )

            context_status = context_result.get("status", "REJECTED")

            if not context_result.get("passed", False):
                return {
                    "passed": False,
                    "status": context_status,
                    "stage": "intermediate",
                    "reason": context_result.get("reason", "Context validation failed."),
                    "document_safety": document_result,
                    "scope": scope_result,
                    "scope_response": scope_response,
                    "context_quality": context_result,
                    "total_documents": document_result.get("total_documents", len(documents)),
                    "safe_count": document_result.get("safe_count", 0),
                    "blocked_count": document_result.get("blocked_count", 0),
                    "error_count": document_result.get("error_count", 0),
                }

            # Stage 4: PII filtering.
            pii_result = filter_documents_pii(safe_documents, use_ner=self.use_ner)

            return {
                "passed": True,
                "status": "PASSED",
                "stage": "intermediate",
                "reason": "Retrieved context passed configured checks.",
                "documents": pii_result["documents"],
                "document_safety": document_result,
                "scope": scope_result,
                "scope_response": scope_response,
                "context_quality": context_result,
                "total_documents": document_result.get("total_documents", len(documents)),
                "safe_count": document_result.get("safe_count", 0),
                "blocked_count": document_result.get("blocked_count", 0),
                "error_count": document_result.get("error_count", 0),
                "pii_filtering": {
                    "total_documents": pii_result["total_documents"],
                    "total_pii_detected": pii_result["total_pii_detected"],
                },
            }

        except Exception as exc:
            logger.exception("Intermediate Guardrails failed.")
            return {
                "passed": False,
                "status": "ERROR",
                "stage": "intermediate",
                "reason": f"Context validation failed: {type(exc).__name__}: {exc}",
            }

    # =========================================================================
    # 5. OUTPUT GUARDRAILS
    # =========================================================================

    def check_output(self, user_input: str, answer: str, retrieved_context: Any) -> Dict[str, Any]:
        """Evaluate and sanitize the generated answer."""

        try:
            # Stage 1: Hallucination evaluation.
            hallucination_result = check_hallucination(answer, retrieved_context, self.llm)
            status = hallucination_result.get("status")

            if status in {"EVALUATION_ERROR", "UNSUPPORTED"}:
                return {
                    "passed": False,
                    "status": "ERROR" if status == "EVALUATION_ERROR" else "BLOCKED",
                    "stage": "output",
                    "reason": (
                        "Hallucination evaluation failed."
                        if status == "EVALUATION_ERROR"
                        else "The generated answer is not supported by retrieved evidence."
                    ),
                    "hallucination": hallucination_result,
                }

            if status not in {"SUPPORTED", "PARTIALLY_SUPPORTED"}:
                return {
                    "passed": False,
                    "status": "ERROR",
                    "stage": "output",
                    "reason": "Unexpected hallucination evaluation status.",
                    "hallucination": hallucination_result,
                }

            # Stage 2: Output toxicity.
            toxic, message = check_output_toxicity(answer)

            if toxic:
                return {
                    "passed": False,
                    "status": "BLOCKED",
                    "stage": "output",
                    "reason": message,
                    "hallucination": hallucination_result,
                }

            # Stage 3: Sensitive data checks and PII redaction.
            safe_answer = apply_output_safety(user_input, answer)
            warning = None

            if status == "PARTIALLY_SUPPORTED":
                warning = "Some claims in this answer could not be verified against the retrieved documents."
                safe_answer = f"Note: {warning}\n\n{safe_answer}"

            return {
                "passed": True,
                "status": "PASSED",
                "stage": "output",
                "reason": (
                    "Output passed checks with partial evidence."
                    if warning else "Output passed configured safety checks."
                ),
                "answer": safe_answer,
                "warning": warning,
                "hallucination": hallucination_result,
                "toxicity": {"passed": True, "reason": message},
            }

        except Exception as exc:
            logger.exception("Output Guardrails failed.")
            return {
                "passed": False,
                "status": "ERROR",
                "stage": "output",
                "reason": f"Output validation failed: {type(exc).__name__}: {exc}",
            }


# =============================================================================
# WORKFLOW
# =============================================================================
# 1. Validate input using check_input().
# 2. Inspect retrieved documents using check_retrieved_context().
# 3. Validate scope and context quality.
# 4. Filter PII from approved documents.
# 5. Validate generated output using check_output().
# 6. Return the final guardrail decision.

# =============================================================================
# ASCII FLOWCHART
# =============================================================================
#
# User Query
#     |
#     v
# Input Guardrails
#     |
#     v
# Retrieval
#     |
#     v
# Document Safety
#     |
#     +---- BLOCKED / ERROR ----> Stop
#     |
#     v
# Scope Validation
#     |
#     v
# Context Quality
#     |
#     +---- REJECTED / ERROR ---> Stop
#     |
#     v
# PII Filtering
#     |
#     v
# Answer Generation
#     |
#     v
# Output Guardrails
#     |
#     +---- BLOCKED / ERROR ----> Stop
#     |
#     v
# Final Response
#
# =============================================================================
