"""
Module: models.py

Purpose:
    Defines Pydantic models and enums for API requests, responses,
    and prompt selection.

Models:
    ChatAnswer     : Validates generated answer (1-4096 characters).
    PromptType     : Defines supported prompt identifiers.
    UploadResponse : Structures document upload results.
    ChatRequest    : Validates incoming chat requests.
    ChatResponse   : Structures outgoing chat responses.

Important Notes:
    - Pydantic validates data when model instances are created.
    - ChatAnswer enforces answer-length limits.
    - UploadResponse.message is optional.
    - These models define data structures, not RAG operations.
"""

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field


class ChatAnswer(BaseModel):
    """Validate generated answer length."""

    answer: Annotated[str, Field(min_length=1, max_length=4096)]


class PromptType(str, Enum):
    """Define supported prompt identifiers."""

    CONTEXTUALIZE_QUESTION = "contextualize_question"
    CONTEXT_QA = "context_qa"


class UploadResponse(BaseModel):
    """Structure document upload results."""

    session_id: str
    indexed: bool
    message: str | None = None


class ChatRequest(BaseModel):
    """Validate incoming chat requests."""

    session_id: str
    message: str


class ChatResponse(BaseModel):
    """Structure outgoing chat responses."""

    answer: str


# WORKFLOW:
# 1. API receives a chat or upload request.
# 2. ChatRequest validates incoming chat data.
# 3. PromptType identifies the required prompt.
# 4. ChatAnswer validates generated answer length when used.
# 5. ChatResponse structures the final answer.
# 6. UploadResponse structures upload results.
#
# FLOWCHART:
#
# Client
#   |
#   ├── Chat Request -> ChatRequest -> RAG Pipeline
#   |                                  |
#   |                              ChatAnswer
#   |                                  |
#   |                              ChatResponse
#   |
#   └── Upload Request -> Upload Processing -> UploadResponse