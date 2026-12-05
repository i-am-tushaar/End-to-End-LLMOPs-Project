"""
Module: step_05_prompt_builder.py

Purpose:
    Prepares the QA prompt using context, question, chat history,
    and scope instructions.

Workflow:
    QA Prompt + Safe Context + User Input + History + Scope
    -> Invoke Prompt -> Return Prepared Prompt

Important Notes:
    - Reuses the existing QA prompt template.
    - Does not load or invoke an LLM.
    - Input variable names must match the prompt template.
"""

from typing import Any, List

from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate
from multi_doc_chat.logger import GLOBAL_LOGGER as log


def build_qa_prompt(qa_prompt: ChatPromptTemplate, safe_context: str, user_input: str,
                    chat_history: List[BaseMessage], scope_instruction: str = "") -> Any:
    """Build and return the QA prompt."""

    prompt_value = qa_prompt.invoke({
        "context": safe_context,
        "input": user_input,
        "chat_history": chat_history or [],
        "scope_instruction": scope_instruction
    })

    log.info("QA prompt prepared successfully")
    return prompt_value


# FLOWCHART:
#
# QA Prompt + Context + User Input + History + Scope
#                       |
#                       v
#                  qa_prompt.invoke()
#                       |
#                       v
#                 Prepared Prompt
#                       |
#                       v
#                  Existing LLM