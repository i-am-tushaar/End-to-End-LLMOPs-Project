
"""
Module: step_01_query_rewriter.py

Purpose:
    Rewrites follow-up questions into standalone questions using chat history.

Function:
    rewrite_question(): Generates a standalone question using the LLM.

Pipeline:
    User Query -> Query Rewriter -> FAISS Retriever
"""

from typing import Any, List, Callable, Optional

from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate

from multi_doc_chat.logger import GLOBAL_LOGGER as log


def rewrite_question(llm: Any, contextualize_prompt: ChatPromptTemplate,
                     user_input: str, chat_history: List[BaseMessage],
                     on_response: Optional[Callable[[Any], None]] = None) -> str:
    """Rewrite the user question using conversation history."""

    if not user_input or not user_input.strip():
        raise ValueError("User input cannot be empty")

    try:
        # 1. Prepare the contextualization prompt.
        prompt_value = contextualize_prompt.invoke({
            "input": user_input,
            "chat_history": chat_history
        })

        # 2. Generate the rewritten question.
        response = llm.invoke(prompt_value)

        # 3. Preserve the raw response if a callback is provided.
        if on_response:
            on_response(response)

        # 4. Extract the response text.
        rewritten_question = getattr(response, "content", str(response))

        if not isinstance(rewritten_question, str) or not rewritten_question.strip():
            raise ValueError("LLM returned an empty rewritten question")

        log.info("Question rewritten successfully")
        return rewritten_question.strip()

    except Exception as e:
        log.error("Question rewriting failed", error=str(e))
        raise


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. rag_pipeline.py calls rewrite_question().
# 2. Receives the user query and conversation history.
# 3. contextualize_prompt prepares the prompt.
# 4. Existing LLM generates a standalone question.
# 5. Optional callback receives the raw LLM response.
# 6. Extracts and returns the rewritten question.
#
# FLOWCHART:
#
# User Query + Chat History
#           |
#           v
#  Contextualization Prompt
#           |
#           v
#       Existing LLM
#           |
#           v
#   Standalone Question
#           |
#           v
#    FAISS Retriever
#
# =============================================================================
