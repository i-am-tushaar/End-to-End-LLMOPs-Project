
"""
MODULE: test_prompt_builder.py

PURPOSE:
    Test QA prompt construction using context, user input,
    chat history, and scope instructions.

FUNCTION / FIXTURE DEFINITIONS:
    test_build_qa_prompt: Tests prompt construction and return value.
    test_build_qa_prompt_empty_history: Tests empty chat history.
    test_build_qa_prompt_none_history: Tests None history handling.
    test_build_qa_prompt_default_scope: Tests default scope instruction.
    test_build_qa_prompt_invocation_error: Tests error propagation.

NOTES:
    - Uses a mocked ChatPromptTemplate.
    - Does not load or invoke an LLM.
    - Verifies the exact input variables passed to invoke().
"""

from unittest.mock import MagicMock

import pytest

from multi_doc_chat.src.document_chat import step_05_prompt_builder as prompt_builder


# =============================================================================
# TEST 1: BUILD QA PROMPT
# =============================================================================

def test_build_qa_prompt():
    """Verify that all prompt variables are passed and the result is returned."""

    # 1. Create a mocked prompt template and its expected return value.
    qa_prompt = MagicMock()
    expected_prompt = MagicMock()
    qa_prompt.invoke.return_value = expected_prompt

    # 2. Prepare prompt inputs.
    safe_context = "Retrieved document context"
    user_input = "What is RAG?"
    chat_history = [MagicMock()]
    scope_instruction = "Answer only about RAG."

    # 3. Build the QA prompt.
    result = prompt_builder.build_qa_prompt(
        qa_prompt, safe_context, user_input, chat_history, scope_instruction
    )

    # 4. Verify that the correct variables were passed to invoke().
    qa_prompt.invoke.assert_called_once_with({
        "context": safe_context,
        "input": user_input,
        "chat_history": chat_history,
        "scope_instruction": scope_instruction
    })

    # 5. Verify that the prepared prompt is returned.
    assert result is expected_prompt


# =============================================================================
# TEST 2: EMPTY CHAT HISTORY
# =============================================================================

def test_build_qa_prompt_empty_history():
    """Verify that an empty chat history is passed as an empty list."""

    # 1. Create a mocked prompt template.
    qa_prompt = MagicMock()

    # 2. Build the prompt with an empty history.
    prompt_builder.build_qa_prompt(
        qa_prompt, "Context", "Question", [], "Scope"
    )

    # 3. Verify that an empty list is passed to the template.
    actual_inputs = qa_prompt.invoke.call_args.args[0]
    assert actual_inputs["chat_history"] == []


# =============================================================================
# TEST 3: NONE CHAT HISTORY
# =============================================================================

def test_build_qa_prompt_none_history():
    """Verify that None chat history is converted into an empty list."""

    # 1. Create a mocked prompt template.
    qa_prompt = MagicMock()

    # 2. Build the prompt with None history.
    prompt_builder.build_qa_prompt(
        qa_prompt, "Context", "Question", None
    )

    # 3. Verify that None was replaced with an empty list.
    actual_inputs = qa_prompt.invoke.call_args.args[0]
    assert actual_inputs["chat_history"] == []


# =============================================================================
# TEST 4: DEFAULT SCOPE INSTRUCTION
# =============================================================================

def test_build_qa_prompt_default_scope():
    """Verify that the default empty scope instruction is passed."""

    # 1. Create a mocked prompt template.
    qa_prompt = MagicMock()

    # 2. Build the prompt without providing a scope instruction.
    prompt_builder.build_qa_prompt(
        qa_prompt, "Context", "Question", []
    )

    # 3. Verify that the default scope instruction is empty.
    actual_inputs = qa_prompt.invoke.call_args.args[0]
    assert actual_inputs["scope_instruction"] == ""


# =============================================================================
# TEST 5: PROMPT INVOCATION ERROR
# =============================================================================

def test_build_qa_prompt_invocation_error():
    """Verify that errors from the prompt template are propagated."""

    # 1. Create a mocked prompt template that raises an error.
    qa_prompt = MagicMock()
    qa_prompt.invoke.side_effect = ValueError("Prompt invocation failed")

    # 2. Verify that the error is not silently swallowed.
    with pytest.raises(ValueError, match="Prompt invocation failed"):

        # 3. Attempt to build the prompt.
        prompt_builder.build_qa_prompt(
            qa_prompt, "Context", "Question", []
        )


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. rag_pipeline.py provides the existing QA prompt template.
# 2. Calls build_qa_prompt() from this module.
# 3. Passes safe context, user question, chat history, and scope.
# 4. build_qa_prompt() prepares the input dictionary.
# 5. Calls qa_prompt.invoke() to prepare the prompt.
# 6. Logs successful prompt preparation.
# 7. Returns the prepared prompt to the caller.
#
# FLOWCHART:
#
#       rag_pipeline.py
#              |
#              v
#       build_qa_prompt()
#              |
#              v
#       Prepare Input Dictionary
#              |
#              v
#       qa_prompt.invoke()
#              |
#              v
#        Prepared Prompt
#              |
#              v
#          Return Result
#
# =============================================================================
