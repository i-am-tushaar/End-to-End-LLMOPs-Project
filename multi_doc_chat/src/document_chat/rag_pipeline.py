
"""
Module: rag_pipeline.py

Purpose:
    Orchestrate the complete conversational Multi-Document RAG pipeline.

Metadata:
    Architecture: Conversational RAG
    Retriever: FAISS
    Reranker: Cross-Encoder
    LLM: Configured through ModelLoader
    Guardrails: Input, Intermediate, and Output
    Context Tracking: Enabled
    Evaluation Integration: DeepEval Generator Evaluation

Detection Approach:
    1. Rule-based: Input validation and configured safety patterns.
    2. ML-based: Document injection classification and PII detection.
    3. Embedding-based: Context relevance validation.
    4. LLM-based: Scope, document safety, and hallucination checks.

Function Definitions:
    - __init__(): Initializes LLM, prompts, and Guardrails.
    - load_retriever_from_faiss(): Loads FAISS retriever and embeddings.
    - invoke(): Executes the RAG pipeline.
    - _load_llm(): Loads the configured LLM.
    - _rewrite_question(): Rewrites follow-up questions.
    - _run_pipeline(): Coordinates all RAG stages.
    - _build_lcel_chain(): Creates the LangChain runnable.

Workflow:
    1. Initialize LLM, prompts, and Guardrails.
    2. Load FAISS retriever and embeddings.
    3. Validate user input.
    4. Rewrite the query using chat history.
    5. Retrieve and rerank documents.
    6. Validate document safety, scope, and context.
    7. Filter PII and prepare safe context.
    8. Capture retrieved context for evaluation.
    9. Build prompt and generate an answer.
    10. Validate and return the final answer.

Important Notes:
    - Reuses the configured LLM and embeddings.
    - Only approved, PII-filtered documents reach generation.
    - Retrieved context is captured for generator evaluation.
    - Detailed hallucination errors are logged.
    - Partially supported answers include a warning.
    - Unsupported answers are rejected.

Pipeline Position:
    User Input -> Input Guardrails -> Retrieval -> Reranking
    -> Intermediate Guardrails -> Context Builder
    -> LLM Generation -> Output Guardrails -> Final Answer
"""

import sys
from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import RunnableLambda
from pydantic import ValidationError

from multi_doc_chat.exception.custom_exception import DocumentPortalException
from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.utils.model_loader import ModelLoader
from multi_doc_chat.prompts.prompt_library import PROMPT_REGISTRY
from multi_doc_chat.model.models import PromptType, ChatAnswer
from multi_doc_chat.guardrails.guardrails_manager import GuardrailsManager

from multi_doc_chat.src.document_chat.step_01_query_rewriter import rewrite_question
from multi_doc_chat.src.document_chat.step_02_document_retriever import load_faiss_retriever
from multi_doc_chat.src.document_chat.step_03_document_reranker import rerank_documents
from multi_doc_chat.src.document_chat.step_04_context_builder import (
    format_documents,
    build_safe_context,
)
from multi_doc_chat.src.document_chat.step_05_prompt_builder import build_qa_prompt


class ConversationalRAG:
    """Manage the complete conversational RAG pipeline."""

    def __init__(self, session_id: Optional[str], retriever=None):
        """Initialize LLM, prompts, Guardrails, and pipeline state."""
        try:
            self.session_id = session_id
            self.llm = self._load_llm()

            self.guardrails = GuardrailsManager(
                llm=self.llm,
                use_ml=True,
                use_ner=True,
            )

            self.contextualize_prompt = PROMPT_REGISTRY[
                PromptType.CONTEXTUALIZE_QUESTION.value
            ]
            self.qa_prompt = PROMPT_REGISTRY[
                PromptType.CONTEXT_QA.value
            ]

            self.retriever = retriever
            self.embeddings = None
            self.chain = None

            self.last_ai_message: Optional[AIMessage] = None
            self.last_usage: Dict[str, Any] = {}
            self.last_scope_result: Dict[str, Any] = {}
            self.last_retrieved_guardrails: Dict[str, Any] = {}
            self.last_retrieved_context: str = ""

            if self.retriever is not None:
                self._build_lcel_chain()

            log.info(
                "ConversationalRAG initialized",
                session_id=session_id,
            )

        except DocumentPortalException:
            raise
        except Exception:
            log.exception("Failed to initialize ConversationalRAG")
            raise DocumentPortalException(
                "Initialization error in ConversationalRAG",
                sys,
            )

    # ---------------------------------------------------------
    # PUBLIC METHODS
    # ---------------------------------------------------------

    def load_retriever_from_faiss(
        self,
        index_path: str,
        k: int = 5,
        index_name: str = "index",
        search_type: str = "similarity",
        fetch_k: int = 20,
        lambda_mult: float = 0.5,
        search_kwargs: Optional[Dict[str, Any]] = None,
    ):
        """Load FAISS index and configure the retriever."""
        try:
            self.retriever, self.embeddings = load_faiss_retriever(
                index_path=index_path,
                k=k,
                index_name=index_name,
                search_type=search_type,
                fetch_k=fetch_k,
                lambda_mult=lambda_mult,
                search_kwargs=search_kwargs,
            )

            # Share the same embeddings with Guardrails.
            self.guardrails.embeddings = self.embeddings

            self._build_lcel_chain()

            log.info(
                "FAISS retriever loaded successfully",
                index_path=index_path,
                index_name=index_name,
                search_type=search_type,
                k=k,
                session_id=self.session_id,
            )

            return self.retriever

        except DocumentPortalException:
            raise
        except Exception:
            log.exception("Failed to load retriever from FAISS")
            raise DocumentPortalException(
                "Loading error in ConversationalRAG",
                sys,
            )

    def invoke(
        self,
        user_input: str,
        chat_history: Optional[List[BaseMessage]] = None,
    ) -> str:
        """Execute the RAG pipeline and return a validated answer."""
        try:
            if self.chain is None:
                raise DocumentPortalException(
                    "RAG chain not initialized. Call load_retriever_from_faiss() first.",
                    sys,
                )

            payload = {
                "input": user_input,
                "chat_history": chat_history or [],
            }

            answer = self.chain.invoke(payload)

            if not answer:
                log.warning(
                    "No answer generated",
                    session_id=self.session_id,
                )
                return "No answer generated."

            try:
                answer = ChatAnswer(answer=str(answer)).answer
            except ValidationError:
                log.exception("Invalid chat answer")
                raise DocumentPortalException(
                    "Invalid chat answer",
                    sys,
                )

            log.info(
                "Chain invoked successfully",
                session_id=self.session_id,
                answer_preview=str(answer)[:150],
            )

            return answer

        except DocumentPortalException:
            raise
        except Exception:
            log.exception("Failed to invoke ConversationalRAG")
            raise DocumentPortalException(
                "Invocation error in ConversationalRAG",
                sys,
            )

    # ---------------------------------------------------------
    # INTERNAL METHODS
    # ---------------------------------------------------------

    def _load_llm(self):
        """Load the configured language model."""
        try:
            llm = ModelLoader().load_llm()

            if llm is None:
                raise ValueError("LLM could not be loaded")

            log.info(
                "LLM loaded successfully",
                session_id=self.session_id,
            )

            return llm

        except Exception:
            log.exception("Failed to load LLM")
            raise DocumentPortalException(
                "LLM loading error in ConversationalRAG",
                sys,
            )

    def _rewrite_question(
        self,
        user_input: str,
        chat_history: List[BaseMessage],
    ) -> str:
        """Convert follow-up questions into standalone queries."""
        return rewrite_question(
            llm=self.llm,
            contextualize_prompt=self.contextualize_prompt,
            user_input=user_input,
            chat_history=chat_history,
            on_response=lambda response: setattr(
                self,
                "last_ai_message",
                response,
            ),
        )

    def _run_pipeline(self, payload: Dict[str, Any]) -> str:
        """Coordinate retrieval, Guardrails, and answer generation."""

        user_input = payload.get("input", "")
        chat_history = payload.get("chat_history", [])

        # Step 1: Reset per-request tracking
        self.last_retrieved_context = ""
        self.last_retrieved_guardrails = {}
        self.last_scope_result = {}

        # Step 2: Input validation
        input_result = self.guardrails.check_input(user_input)

        if not input_result["passed"]:
            log.warning(
                "Input blocked by Guardrails",
                reason=input_result["reason"],
                session_id=self.session_id,
            )
            return input_result["reason"]

        # Step 3: Query rewriting
        standalone_question = self._rewrite_question(
            user_input,
            chat_history,
        )

        # Step 4: FAISS retrieval
        candidate_documents = self.retriever.invoke(
            standalone_question
        )

        # Step 5: Document reranking
        documents = rerank_documents(
            standalone_question,
            candidate_documents,
        )

        log.info(
            "Documents retrieved and reranked",
            candidates=len(candidate_documents),
            selected=len(documents),
            session_id=self.session_id,
        )

        # Step 6: Intermediate Guardrails
        retrieved_result = self.guardrails.check_retrieved_context(
            user_query=standalone_question,
            documents=documents,
        )

        self.last_retrieved_guardrails = retrieved_result
        self.last_scope_result = retrieved_result.get("scope", {})

        if not retrieved_result["passed"]:
            log.warning(
                "Retrieved context blocked by Guardrails",
                reason=retrieved_result["reason"],
                session_id=self.session_id,
            )

            scope_response = retrieved_result.get(
                "scope_response",
                {},
            )

            return (
                scope_response.get("response")
                or retrieved_result["reason"]
            )

        # Step 7: Approved, PII-filtered documents
        safe_documents = retrieved_result["documents"]

        scope_response = retrieved_result.get(
            "scope_response",
            {},
        )

        scope_instruction = scope_response.get(
            "instruction",
            "",
        )

        # Step 8: Prepare and capture context
        retrieved_context = format_documents(safe_documents)
        self.last_retrieved_context = retrieved_context

        # Step 9: Build security-protected context
        safe_context = build_safe_context(
            documents=safe_documents,
            scope_instruction=scope_instruction,
        )

        # Step 10: Build QA prompt
        prompt_value = build_qa_prompt(
            qa_prompt=self.qa_prompt,
            safe_context=safe_context,
            user_input=user_input,
            chat_history=chat_history,
            scope_instruction=scope_instruction,
        )

        log.info(
            "Retrieved context passed Guardrails",
            session_id=self.session_id,
        )

        # Step 11: Generate answer
        response = self.llm.invoke(prompt_value)

        if isinstance(response, AIMessage):
            self.last_ai_message = response
            self.last_usage = (
                getattr(response, "usage_metadata", {}) or {}
            )
            generated_answer = str(response.content)

        else:
            self.last_ai_message = None
            generated_answer = str(response)

        # Step 12: Output Guardrails
        output_result = self.guardrails.check_output(
            user_input=user_input,
            answer=generated_answer,
            retrieved_context=retrieved_context,
        )

        if not output_result["passed"]:
            hallucination_result = output_result.get(
                "hallucination",
                {},
            )

            log.warning(
                "Generated output blocked by Guardrails",
                reason=output_result["reason"],
                hallucination=hallucination_result,
                session_id=self.session_id,
            )

            return output_result["reason"]

        return output_result["answer"]

    def _build_lcel_chain(self):
        """Build the LangChain runnable for the guarded RAG pipeline."""
        try:
            if self.retriever is None:
                raise DocumentPortalException(
                    "No retriever set before building chain",
                    sys,
                )

            self.chain = RunnableLambda(self._run_pipeline)

            log.info(
                "Guarded RAG pipeline built successfully",
                session_id=self.session_id,
            )

        except DocumentPortalException:
            raise
        except Exception:
            log.exception("Failed to build guarded RAG pipeline")
            raise DocumentPortalException(
                "Failed to build guarded RAG pipeline",
                sys,
            )


# WORKFLOW:
# 1. Initialize LLM, prompts, and Guardrails.
# 2. Load FAISS retriever and embeddings.
# 3. Receive query and chat history through invoke().
# 4. Reset per-request tracking.
# 5. Validate input and rewrite the question.
# 6. Retrieve and rerank document chunks.
# 7. Validate retrieved documents using Guardrails.
# 8. Filter PII and prepare safe context.
# 9. Capture retrieved context for evaluation.
# 10. Build prompt and generate the answer.
# 11. Validate output and return the final answer.

# FLOWCHART:
#
#       [User Input]
#             |
#             v
#      [Input Guardrails]
#             |
#             v
#       [Query Rewriter]
#             |
#             v
#       [FAISS Retriever]
#             |
#             v
#         [Reranker]
#             |
#             v
#   [Intermediate Guardrails]
#             |
#             v
#       [PII Filtering]
#             |
#             v
#     [Capture Context]
#             |
#             v
#      [Context Builder]
#             |
#             v
#       [Prompt Builder]
#             |
#             v
#       [LLM Generation]
#             |
#             v
#      [Output Guardrails]
#             |
#             v
#       [Final Answer]
