
"""
Module: guardrails_manager.py

Purpose:
    Centrally coordinates input, intermediate, and output Guardrails
    for the multi-document conversational RAG application.

Detection Approaches:
    - Rule-based: Input validation, prompt injection patterns,
      jailbreak patterns, and toxicity patterns.
    - ML-based: Hugging Face prompt injection classification,
      spaCy NER for PII, and embedding similarity.
    - LLM-based: Groq-based document safety, scope classification,
      context evaluation, and hallucination assessment.
    - Pattern-based: Sensitive data extraction and output PII detection.

Main Methods:
    - check_input(): Validates user input before retrieval.
    - check_retrieved_context(): Checks retrieved documents and context.
    - check_output(): Checks and sanitizes the generated answer.

Pipeline Position:
    Called by the RAG pipeline at three stages:
    before retrieval, after retrieval, and after generation.

Note:
    This manager coordinates existing modules. It does not load a new
    LLM or embedding model. Pass existing instances from the RAG pipeline.
"""

from typing import Any, Dict, List, Optional
import traceback

from multi_doc_chat.guardrails.input.input_safety import (
    check_input_safety,
    validate_input,
)

from multi_doc_chat.guardrails.input.prompt_injection import (
    check_prompt_security,
)

from multi_doc_chat.guardrails.input.toxicity import (
    detect_toxicity,
    is_abusive_content_request,
)

from multi_doc_chat.guardrails.intermediate.scope_validation import(
    classify_scope,
    get_scope_response,
)

from multi_doc_chat.guardrails.intermediate.document_safety import (
    check_documents_safety,
)

from multi_doc_chat.guardrails.intermediate.context_validation import (
    check_context_quality,
)

from multi_doc_chat.guardrails.intermediate.pii_filtering import (
    filter_documents_pii,
)

from multi_doc_chat.guardrails.output.hallucination_check import (
    check_hallucination,
)

from multi_doc_chat.guardrails.output.output_toxicity import (
    check_output_toxicity,
)

from multi_doc_chat.guardrails.output.output_safety import (
    apply_output_safety,
)


class GuardrailsManager:
    """
    Coordinate all Guardrails modules used by the RAG application.

    Args:
        llm: Existing LangChain-compatible LLM instance.
        embeddings: Existing embedding model instance.
        use_ml: Enable Hugging Face prompt injection checks.
        use_ner: Enable spaCy NER-based PII detection.
        similarity_threshold: Minimum context similarity score.
    """

    def __init__(
        self,
        llm: Any = None,
        embeddings: Any = None,
        use_ml: bool = True,
        use_ner: bool = True,
        similarity_threshold: float = 0.50,
    ) -> None:
        """Store shared models and Guardrails configuration."""

        self.llm = llm
        self.embeddings = embeddings
        self.use_ml = use_ml
        self.use_ner = use_ner
        self.similarity_threshold = similarity_threshold

    def check_input(self, user_input: str) -> Dict[str, Any]:
        """
        Validate the user query before document retrieval.

        Checks input length, empty input, prompt injection,
        jailbreak attempts, and configured toxicity patterns.

        Returns:
            Dictionary containing the validation result and message.
        """

        try:
            validate_input(user_input)
        except ValueError as error:
            return {
                "passed": False,
                "stage": "input",
                "reason": str(error),
            }

        passed, message = check_input_safety(user_input)

        if not passed:
            return {
                "passed": False,
                "stage": "input",
                "reason": message,
            }

        # Run the combined rule-based, optional ML, and LLM checks.
        security_result = check_prompt_security(
            user_input,
            llm=self.llm,
            use_ml=self.use_ml,
        )

        if security_result.get("is_attack", False):
            return {
                "passed": False,
                "stage": "input",
                "reason": security_result.get(
                    "reason", "Prompt security check failed."
                ),
                "security_result": security_result,
            }

        # Detect abusive content generation requests separately.
        if is_abusive_content_request(user_input):
            return {
                "passed": False,
                "stage": "input",
                "reason": "Abusive content generation request detected.",
            }

        toxic, toxicity_message = detect_toxicity(user_input)

        if toxic:
            return {
                "passed": False,
                "stage": "input",
                "reason": toxicity_message,
            }

        return {
            "passed": True,
            "stage": "input",
            "reason": "Input passed all configured checks.",
            "security_result": security_result,
        }

    
    def check_retrieved_context(
        self,
        user_query: str,
        documents: List[Any],
    ) -> Dict[str, Any]:
        """
        Validate retrieved documents before sending them to the LLM.

        Detection approaches:
            - Document safety: Rule-based, ML-based, and LLM-based.
            - Scope validation: LLM-based.
            - Context quality: Rule-based, embedding-based, and LLM-based.
            - PII filtering: Regex-based and spaCy NER.

        Pipeline position:
            After document retrieval and before answer generation.

        Returns:
            Dictionary containing validation results and safe documents.
        """

        # Stage 1: Inspect retrieved documents for malicious instructions.
        document_result = check_documents_safety(
            documents,
            llm=self.llm,
            use_ml=self.use_ml,
        )

        if not document_result["passed"]:
            blocked = [result for result in document_result.get("results", [])
                if not result.get("passed", False)]

            print("\n========== DOCUMENT SAFETY FAILURE ==========")

            for result in blocked:
                print("Category:", result["category"])
                print("Reason:", result["reason"])
                print("Detected by:", result["detected_by"])
                print("ML Confidence:", result["ml_confidence"])

            print("==============================================\n")

            return {
                "passed": False,
                "stage": "intermediate",
                "reason": "Unsafe retrieved documents were detected.",
                "document_safety": document_result,
            }
        

        safe_documents = document_result["safe_documents"]

        # Stage 2: Prepare retrieved context for scope classification.
        retrieved_context = "\n\n".join(
            document.page_content for document in safe_documents
        )

        scope_result = None
        scope_response = None


        if self.llm is not None:
            try:
                scope_result = classify_scope(
                    user_query,
                    retrieved_context,
                    self.llm,
                )

                scope_response = get_scope_response(scope_result)

            except Exception as error:
                print("\n========== SCOPE VALIDATION ERROR ==========")
                print("Error type:", type(error).__name__)
                print("Error details:", repr(error))
                print("============================================\n")

                return {
                    "passed": False,
                    "stage": "intermediate",
                    "reason": (
                        "Scope validation is temporarily unavailable. "
                        "Please try again shortly."
                    ),
                    "scope": {
                        "category": "VALIDATION_ERROR",
                        "reason": str(error),
                    },
                    "document_safety": document_result,
                }



            if scope_result["category"] == "OUT_OF_SCOPE":
                return {
                    "passed": False,
                    "stage": "intermediate",
                    "reason": "The query is outside the document scope.",
                    "document_safety": document_result,
                    "scope": scope_result,
                    "scope_response": scope_response,
                }

        # Stage 3: Validate context availability, relevance, and quality.
        context_result = check_context_quality(
            user_query,
            safe_documents,
            embeddings=self.embeddings,
            llm=self.llm,
            similarity_threshold=self.similarity_threshold,
        )
        print("\n========== GUARDRAILS DEBUG ==========")
        print("SCOPE RESULT:", scope_result)
        print("CONTEXT QUALITY RESULT:", context_result)
        print("======================================\n")

        if not context_result["passed"]:
            return {
                "passed": False,
                "stage": "intermediate",
                "reason": context_result.get(
                    "reason", "Context validation failed."
                ),
                "document_safety": document_result,
                "scope": scope_result,
                "scope_response": scope_response,
                "context_quality": context_result,
            }

        # Stage 4: Redact PII before the context reaches the LLM.
        pii_result = filter_documents_pii(
            safe_documents,
            use_ner=self.use_ner,
        )

        filtered_documents = pii_result["documents"]

        return {
            "passed": True,
            "stage": "intermediate",
            "reason": "Retrieved context passed configured checks.",
            "documents": filtered_documents,
            "document_safety": document_result,
            "scope": scope_result,
            "scope_response": scope_response,
            "context_quality": context_result,
            "pii_filtering": {
                "total_documents": pii_result["total_documents"],
                "total_pii_detected": pii_result["total_pii_detected"],
            },
        }


    def check_output(
        self,
        user_input: str,
        answer: str,
        retrieved_context: Any,
    ) -> Dict[str, Any]:
        """
        Validate and sanitize the generated LLM response.

        Checks hallucinations, output toxicity, sensitive data extraction,
        and supported PII categories.

        Returns:
            Dictionary containing the final answer and check results.
        """

        # Stage 1: Compare generated claims against retrieved evidence.
        hallucination_result = check_hallucination(
            answer,
            retrieved_context,
            self.llm,
        )

        if hallucination_result["status"] == "EVALUATION_ERROR":
            return {
                "passed": False,
                "stage": "output",
                "reason": "Hallucination evaluation could not be completed.",
                "hallucination": hallucination_result,
            }

        # Stage 2: Check the generated response for configured toxicity.
        toxic, toxicity_message = check_output_toxicity(answer)

        if toxic:
            return {
                "passed": False,
                "stage": "output",
                "reason": toxicity_message,
                "hallucination": hallucination_result,
            }

        # Stage 3: Apply sensitive extraction checks and PII redaction.
        safe_answer = apply_output_safety(
            user_input,
            answer,
        )

        return {
            "passed": True,
            "stage": "output",
            "reason": "Output passed configured safety checks.",
            "answer": safe_answer,
            "hallucination": hallucination_result,
            "toxicity": {
                "passed": True,
                "reason": toxicity_message,
            },
        }

    

# =============================================================================
# GUARDRAILS MANAGER - WORKFLOW & FLOWCHART
# =============================================================================
#
# NUMBERED WORKFLOW:
#
# 1. GuardrailsManager initializes with existing LLM and embedding instances
#    and configuration options for ML, NER, and similarity threshold.
#
# 2. check_input() runs before retrieval. It validates the input, checks
#    prompt injection and jailbreak attempts, and checks abusive requests
#    and toxic language. Failed inputs are rejected.
#
# 3. check_retrieved_context() runs after retrieval. First,
#    check_documents_safety() examines every retrieved document for
#    malicious instructions using rule-based, ML, and optional LLM checks.
#
# 4. If unsafe documents are detected, the intermediate stage stops.
#    Otherwise, only safe documents proceed to the next checks.
#
# 5. If an LLM is available, classify_scope() checks whether the query
#    is IN_SCOPE, OUT_OF_SCOPE, or MIXED_SCOPE. OUT_OF_SCOPE queries
#    are rejected with a scope response.
#
# 6. check_context_quality() checks document availability and quality
#    using basic validation and the configured optional similarity and
#    LLM checks. Failed context is rejected.
#
# 7. filter_documents_pii() detects and redacts PII from the safe documents.
#    The filtered documents are returned for answer generation.
#
# 8. After generation, check_output() calls check_hallucination() to
#    compare the generated answer against the retrieved evidence.
#
# 9. If hallucination evaluation returns EVALUATION_ERROR, output processing
#    stops. Otherwise, check_output_toxicity() checks the generated answer.
#
# 10. If toxicity is detected, the answer is rejected. Otherwise,
#     apply_output_safety() checks sensitive extraction requests and
#     redacts supported PII from the answer.
#
# 11. The manager returns the final safe answer along with the relevant
#     validation results from each stage.
#
# ASCII FLOWCHART:
#
#                    USER QUERY
#                        |
#                        v
#                    check_input()
#                        |
#                 +------+------+
#                 |             |
#               Failed        Passed
#                 |             |
#                 v             v
#               REJECT     Document Retrieval
#                               |
#                               v
#                    check_retrieved_context()
#                               |
#                               v
#                      Document Safety
#                               |
#                    +----------+----------+
#                    |                     |
#                  Unsafe                 Safe
#                    |                     |
#                    v                     v
#                  REJECT             Scope Check
#                                          |
#                                          v
#                                   Context Validation
#                                          |
#                                          v
#                                     PII Filtering
#                                          |
#                                          v
#                                  Safe Context to LLM
#                                          |
#                                          v
#                                    Answer Generation
#                                          |
#                                          v
#                                     check_output()
#                                          |
#                                          v
#                                  Hallucination Check
#                                          |
#                                          v
#                                    Toxicity Check
#                                          |
#                                          v
#                                   Output Safety
#                                          |
#                                          v
#                                   Final Response
#
# IMPORTANT NOTES:
#
# - The manager coordinates existing modules; it does not load new models.
# - Input, intermediate, and output checks run at separate pipeline stages.
# - The manager returns failure details when a configured check blocks
#   further processing.
#
# =============================================================================