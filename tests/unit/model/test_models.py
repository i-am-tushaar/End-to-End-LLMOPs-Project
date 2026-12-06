
"""
MODULE: test_models.py

PURPOSE:
    Test Pydantic models and the PromptType enum defined in models.py.

FUNCTION DEFINITIONS:
    1. test_chat_answer_accepts_valid_answer(): Accept a valid answer.
    2. test_chat_answer_rejects_empty_answer(): Reject an empty answer.
    3. test_chat_answer_accepts_maximum_length(): Accept 4096 characters.
    4. test_chat_answer_rejects_answer_over_maximum_length(): Reject over 4096 characters.
    5. test_chat_answer_requires_answer_field(): Require the answer field.
    6. test_prompt_type_contextualize_question_value(): Check enum value.
    7. test_prompt_type_context_qa_value(): Check enum value.
    8. test_prompt_type_accepts_valid_enum_member(): Convert a valid string to enum.
    9. test_prompt_type_rejects_invalid_value(): Reject an unknown enum value.
    10. test_upload_response_accepts_valid_data(): Accept valid upload data.
    11. test_upload_response_allows_optional_message_to_be_missing(): Allow missing message.
    12. test_upload_response_requires_session_id(): Require session_id.
    13. test_upload_response_requires_indexed(): Require indexed.
    14. test_upload_response_rejects_invalid_indexed_type(): Reject invalid boolean input.
    15. test_chat_request_accepts_valid_data(): Accept valid chat request.
    16. test_chat_request_requires_session_id(): Require session_id.
    17. test_chat_request_requires_message(): Require message.
    18. test_chat_request_rejects_non_string_message(): Reject integer message.
    19. test_chat_response_accepts_valid_answer(): Accept a valid answer.
    20. test_chat_response_requires_answer(): Require answer.
    21. test_chat_response_rejects_non_string_answer(): Reject integer answer.

NOTES:
    - Pydantic ValidationError is expected for invalid model data.
    - PromptType raises ValueError for an unsupported enum value.
    - These tests validate models, not RAG pipeline operations.
"""

import pytest
from pydantic import ValidationError

from multi_doc_chat.model.models import (
    ChatAnswer,
    PromptType,
    UploadResponse,
    ChatRequest,
    ChatResponse,
)


# ============================================================
# 1. ChatAnswer MODEL TESTS
# ============================================================

# Test 1: Accept a valid answer
# Objective: Verify that a normal non-empty answer is accepted.
def test_chat_answer_accepts_valid_answer():
    """Verify that ChatAnswer accepts and stores a valid answer."""

    # Step 1: Create a model with a valid answer.
    result = ChatAnswer(answer="Hello, how can I help?")

    # Step 2: Verify that the answer is stored unchanged.
    assert result.answer == "Hello, how can I help?"


# Test 2: Reject an empty answer
# Objective: Verify that an empty answer is rejected.
def test_chat_answer_rejects_empty_answer():
    """Verify that ChatAnswer rejects an empty answer."""

    # Step 1: Pass an empty string and expect validation failure.
    with pytest.raises(ValidationError):
        ChatAnswer(answer="")


# Test 3: Accept maximum allowed length
# Objective: Verify that exactly 4096 characters are accepted.
def test_chat_answer_accepts_maximum_length():
    """Verify that ChatAnswer accepts exactly 4096 characters."""

    # Step 1: Create an answer containing exactly 4096 characters.
    result = ChatAnswer(answer="a" * 4096)

    # Step 2: Verify the stored answer length.
    assert len(result.answer) == 4096


# Test 4: Reject answer over maximum length
# Objective: Verify that 4097 characters are rejected.
def test_chat_answer_rejects_answer_over_maximum_length():
    """Verify that ChatAnswer rejects answers longer than 4096 characters."""

    # Step 1: Pass an answer that exceeds the maximum length.
    with pytest.raises(ValidationError):
        ChatAnswer(answer="a" * 4097)


# Test 5: Require answer field
# Objective: Verify that the answer field is mandatory.
def test_chat_answer_requires_answer_field():
    """Verify that ChatAnswer requires the answer field."""

    # Step 1: Create the model without the required field.
    with pytest.raises(ValidationError):
        ChatAnswer()


# ============================================================
# 2. PromptType ENUM TESTS
# ============================================================

# Test 6: Check contextualize question value
# Objective: Verify the expected enum string.
def test_prompt_type_contextualize_question_value():
    """Verify the CONTEXTUALIZE_QUESTION enum value."""

    # Step 1: Compare the enum value with the expected string.
    assert PromptType.CONTEXTUALIZE_QUESTION.value == "contextualize_question"


# Test 7: Check context QA value
# Objective: Verify the expected enum string.
def test_prompt_type_context_qa_value():
    """Verify the CONTEXT_QA enum value."""

    # Step 1: Compare the enum value with the expected string.
    assert PromptType.CONTEXT_QA.value == "context_qa"


# Test 8: Accept a valid enum member
# Objective: Verify that a valid string converts to PromptType.
def test_prompt_type_accepts_valid_enum_member():
    """Verify that a valid string creates the matching PromptType member."""

    # Step 1: Convert a valid string into an enum member.
    result = PromptType("context_qa")

    # Step 2: Verify that the correct enum member was returned.
    assert result == PromptType.CONTEXT_QA


# Test 9: Reject an invalid enum value
# Objective: Verify that unsupported values raise ValueError.
def test_prompt_type_rejects_invalid_value():
    """Verify that PromptType rejects unsupported values."""

    # Step 1: Pass a value that does not exist in the enum.
    with pytest.raises(ValueError):
        PromptType("invalid_prompt_type")


# ============================================================
# 3. UploadResponse MODEL TESTS
# ============================================================

# Test 10: Accept valid upload response
# Objective: Verify that all supplied fields are stored correctly.
def test_upload_response_accepts_valid_data():
    """Verify that UploadResponse accepts valid response data."""

    # Step 1: Create the model with all fields.
    result = UploadResponse(
        session_id="session-123",
        indexed=True,
        message="Documents indexed successfully",
    )

    # Step 2: Verify that all fields contain the expected values.
    assert result.session_id == "session-123"
    assert result.indexed is True
    assert result.message == "Documents indexed successfully"


# Test 11: Allow optional message to be missing
# Objective: Verify that message defaults to None.
def test_upload_response_allows_optional_message_to_be_missing():
    """Verify that UploadResponse allows an omitted message."""

    # Step 1: Create the model without the optional message.
    result = UploadResponse(session_id="session-123", indexed=False)

    # Step 2: Verify the default value.
    assert result.message is None


# Test 12: Require session_id
# Objective: Verify that session_id cannot be omitted.
def test_upload_response_requires_session_id():
    """Verify that UploadResponse requires session_id."""

    # Step 1: Omit session_id and expect validation failure.
    with pytest.raises(ValidationError):
        UploadResponse(indexed=True)


# Test 13: Require indexed
# Objective: Verify that indexed cannot be omitted.
def test_upload_response_requires_indexed():
    """Verify that UploadResponse requires indexed."""

    # Step 1: Omit indexed and expect validation failure.
    with pytest.raises(ValidationError):
        UploadResponse(session_id="session-123")


# Test 14: Reject invalid indexed type
# Objective: Verify that an invalid boolean string is rejected.
def test_upload_response_rejects_invalid_indexed_type():
    """Verify that UploadResponse rejects an invalid indexed value."""

    # Step 1: Pass a string that cannot be converted into a boolean.
    with pytest.raises(ValidationError):
        UploadResponse(session_id="session-123", indexed="not-a-boolean")


# ============================================================
# 4. ChatRequest MODEL TESTS
# ============================================================

# Test 15: Accept valid chat request
# Objective: Verify that session_id and message are stored.
def test_chat_request_accepts_valid_data():
    """Verify that ChatRequest accepts valid request data."""

    # Step 1: Create a request with both required fields.
    result = ChatRequest(session_id="session-123", message="Explain RAG")

    # Step 2: Verify that both fields are stored correctly.
    assert result.session_id == "session-123"
    assert result.message == "Explain RAG"


# Test 16: Require session_id
# Objective: Verify that session_id cannot be omitted.
def test_chat_request_requires_session_id():
    """Verify that ChatRequest requires session_id."""

    # Step 1: Omit session_id and expect validation failure.
    with pytest.raises(ValidationError):
        ChatRequest(message="Explain RAG")


# Test 17: Require message
# Objective: Verify that message cannot be omitted.
def test_chat_request_requires_message():
    """Verify that ChatRequest requires message."""

    # Step 1: Omit message and expect validation failure.
    with pytest.raises(ValidationError):
        ChatRequest(session_id="session-123")


# Test 18: Reject non-string message
# Objective: Verify that an integer cannot be used as a message.
def test_chat_request_rejects_non_string_message():
    """Verify that ChatRequest rejects an integer message."""

    # Step 1: Pass an integer instead of a string.
    with pytest.raises(ValidationError):
        ChatRequest(session_id="session-123", message=123)


# ============================================================
# 5. ChatResponse MODEL TESTS
# ============================================================

# Test 19: Accept valid chat response
# Objective: Verify that a valid answer is stored.
def test_chat_response_accepts_valid_answer():
    """Verify that ChatResponse accepts a valid string answer."""

    # Step 1: Create a response with a valid answer.
    result = ChatResponse(answer="RAG combines retrieval and generation.")

    # Step 2: Verify that the answer is stored unchanged.
    assert result.answer == "RAG combines retrieval and generation."


# Test 20: Require answer
# Objective: Verify that answer cannot be omitted.
def test_chat_response_requires_answer():
    """Verify that ChatResponse requires the answer field."""

    # Step 1: Create the model without the required answer.
    with pytest.raises(ValidationError):
        ChatResponse()


# Test 21: Reject non-string answer
# Objective: Verify that an integer cannot be used as an answer.
def test_chat_response_rejects_non_string_answer():
    """Verify that ChatResponse rejects an integer answer."""

    # Step 1: Pass an integer instead of a string.
    with pytest.raises(ValidationError):
        ChatResponse(answer=123)


# ============================================================
# WORKFLOW
# ============================================================
# 1. Import application models and pytest dependencies.
# 2. Prepare valid or invalid input data.
# 3. Create the corresponding Pydantic model or enum.
# 4. Check returned values or expected validation errors.
# 5. Report each test as passed or failed.


# ============================================================
# FLOWCHART
# ============================================================
#
# Test Input
#     |
#     v
# Select Model / Enum
#     |
#     v
# Create Model or Enum
#     |
#     v
# Pydantic Validation
#     |
#     v
# Expected Result?
#     |
#   +---+---+
#   |       |
#  Yes      No
#   |       |
#   v       v
# PASS     FAIL
#
# ============================================================
