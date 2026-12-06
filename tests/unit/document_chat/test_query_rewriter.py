"""
MODULE: test_query_rewriter.py

PURPOSE:
    Test follow-up question rewriting using mocked prompt and LLM objects.

FUNCTION / FIXTURE DEFINITIONS:
    mock_prompt: Creates a mocked contextualization prompt.
    mock_llm: Creates a mocked LLM response.
    test_rewrite_question_success: Tests successful rewriting and prompt arguments.
    test_rewrite_question_strips_whitespace: Tests whitespace removal.
    test_rewrite_question_callback: Tests the optional response callback.
    test_rewrite_question_empty_input: Tests empty and whitespace-only input.
    test_rewrite_question_empty_llm_response: Tests empty LLM output.
    test_rewrite_question_string_fallback: Tests responses without content.
    test_rewrite_question_prompt_error: Tests prompt invocation errors.
    test_rewrite_question_llm_error: Tests LLM invocation errors.

NOTES:
    - No actual LLM or API calls are made.
    - All external dependencies are mocked.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from multi_doc_chat.src.document_chat import step_01_query_rewriter as query_rewriter


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def mock_prompt():
    """Create a mocked contextualization prompt."""
    prompt = MagicMock()
    prompt.invoke.return_value = "formatted prompt"
    return prompt


@pytest.fixture
def mock_llm():
    """Create a mocked LLM with a valid response."""
    llm = MagicMock()
    llm.invoke.return_value = SimpleNamespace(content="What is RAG?")
    return llm


# =============================================================================
# TEST 1: SUCCESSFUL QUESTION REWRITING
# =============================================================================

def test_rewrite_question_success(mock_prompt, mock_llm):
    """Verify that the question is rewritten using the prompt and LLM."""

    # 1. Prepare the input question and chat history.
    history = [MagicMock()]
    user_input = "How does it work?"

    # 2. Call the question rewriting function.
    result = query_rewriter.rewrite_question(mock_llm, mock_prompt, user_input, history)

    # 3. Verify that the prompt receives the correct arguments.
    mock_prompt.invoke.assert_called_once_with({
        "input": user_input,
        "chat_history": history
    })

    # 4. Verify that the LLM receives the formatted prompt.
    mock_llm.invoke.assert_called_once_with("formatted prompt")

    # 5. Verify the rewritten question.
    assert result == "What is RAG?"


# =============================================================================
# TEST 2: WHITESPACE REMOVAL
# =============================================================================

def test_rewrite_question_strips_whitespace(mock_prompt, mock_llm):
    """Verify that extra whitespace is removed from the LLM response."""

    # 1. Configure the LLM response with extra spaces.
    mock_llm.invoke.return_value = SimpleNamespace(content="  What is RAG?  ")

    # 2. Rewrite the question.
    result = query_rewriter.rewrite_question(mock_llm, mock_prompt, "Explain it", [])

    # 3. Verify that the returned text is stripped.
    assert result == "What is RAG?"


# =============================================================================
# TEST 3: OPTIONAL RESPONSE CALLBACK
# =============================================================================

def test_rewrite_question_callback(mock_prompt, mock_llm):
    """Verify that the callback receives the original LLM response."""

    # 1. Prepare a callback and capture its received value.
    callback = MagicMock()
    response = SimpleNamespace(content="What is RAG?")
    mock_llm.invoke.return_value = response

    # 2. Rewrite the question with the callback.
    result = query_rewriter.rewrite_question(
        mock_llm, mock_prompt, "Explain it", [], callback
    )

    # 3. Verify that the callback receives the raw response.
    callback.assert_called_once_with(response)
    assert result == "What is RAG?"


# =============================================================================
# TEST 4: EMPTY OR WHITESPACE-ONLY INPUT
# =============================================================================

@pytest.mark.parametrize("user_input", ["", "   ", "\n\t"])
def test_rewrite_question_empty_input(user_input, mock_prompt, mock_llm):
    """Verify that empty input raises ValueError before calling dependencies."""

    # 1. Pass an empty or whitespace-only question.
    with pytest.raises(ValueError, match="User input cannot be empty"):
        query_rewriter.rewrite_question(mock_llm, mock_prompt, user_input, [])

    # 2. Verify that neither prompt nor LLM was called.
    mock_prompt.invoke.assert_not_called()
    mock_llm.invoke.assert_not_called()


# =============================================================================
# TEST 5: EMPTY LLM RESPONSE
# =============================================================================

@pytest.mark.parametrize("content", ["", "   ", None])
def test_rewrite_question_empty_llm_response(content, mock_prompt, mock_llm):
    """Verify that empty or invalid LLM content raises ValueError."""

    # 1. Configure the LLM to return invalid content.
    mock_llm.invoke.return_value = SimpleNamespace(content=content)

    # 2. Verify that the function rejects the response.
    with pytest.raises(ValueError, match="LLM returned an empty rewritten question"):
        query_rewriter.rewrite_question(mock_llm, mock_prompt, "Explain RAG", [])


# =============================================================================
# TEST 6: STRING FALLBACK RESPONSE
# =============================================================================

def test_rewrite_question_string_fallback(mock_prompt, mock_llm):
    """Verify that str(response) is used when content is unavailable."""

    # 1. Return an object without a content attribute.
    mock_llm.invoke.return_value = "Standalone question"

    # 2. Rewrite the question.
    result = query_rewriter.rewrite_question(mock_llm, mock_prompt, "Explain it", [])

    # 3. Verify that the string representation is returned.
    assert result == "Standalone question"


# =============================================================================
# TEST 7: PROMPT INVOCATION ERROR
# =============================================================================

def test_rewrite_question_prompt_error(mock_prompt, mock_llm, monkeypatch):
    """Verify that prompt errors are logged and re-raised."""

    # 1. Configure the prompt to raise an exception.
    mock_prompt.invoke.side_effect = RuntimeError("Prompt failed")
    error_logger = MagicMock()
    monkeypatch.setattr(query_rewriter.log, "error", error_logger)

    # 2. Verify that the original exception is raised.
    with pytest.raises(RuntimeError, match="Prompt failed"):
        query_rewriter.rewrite_question(mock_llm, mock_prompt, "Explain RAG", [])

    # 3. Verify that the error is logged and the LLM is not called.
    error_logger.assert_called_once()
    mock_llm.invoke.assert_not_called()


# =============================================================================
# TEST 8: LLM INVOCATION ERROR
# =============================================================================

def test_rewrite_question_llm_error(mock_prompt, mock_llm, monkeypatch):
    """Verify that LLM errors are logged and re-raised."""

    # 1. Configure the LLM to raise an exception.
    mock_llm.invoke.side_effect = RuntimeError("LLM failed")
    error_logger = MagicMock()
    monkeypatch.setattr(query_rewriter.log, "error", error_logger)

    # 2. Verify that the original exception is raised.
    with pytest.raises(RuntimeError, match="LLM failed"):
        query_rewriter.rewrite_question(mock_llm, mock_prompt, "Explain RAG", [])

    # 3. Verify that the error is logged.
    error_logger.assert_called_once()


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. Create mocked prompt and LLM objects.
# 2. Pass user input and chat history to rewrite_question().
# 3. Verify prompt preparation and LLM invocation.
# 4. Verify rewritten output and optional callback.
# 5. Test invalid inputs and error handling.
#
# FLOWCHART:
#
#       Test Input
#           |
#           v
#      Mock Prompt
#           |
#           v
#        Mock LLM
#           |
#           v
#    Check Rewritten Text
#           |
#           v
#    Verify Error Handling
#
# =============================================================================