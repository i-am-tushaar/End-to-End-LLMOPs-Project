"""
Module: models.py

Purpose:
    Defines the Pydantic data models and enumeration used to validate and
    structure requests and responses exchanged by the application's API.

Responsibilities:
    1. Validate the answer returned by the chat pipeline.
    2. Define supported prompt types.
    3. Structure document-upload responses.
    4. Validate incoming chat requests.
    5. Structure outgoing chat responses.

Main Components:

    ChatAnswer:
        Pydantic model that validates an answer string. The answer must
        contain at least one character and no more than 4096 characters.

    PromptType:
        String-based enumeration containing the supported prompt names:
            - CONTEXTUALIZE_QUESTION
            - CONTEXT_QA

    UploadResponse:
        Represents the response returned after a document-upload or
        indexing operation. Includes the session ID, indexing status,
        and an optional message.

    ChatRequest:
        Represents an incoming chat request containing the session ID
        and the user's message.

    ChatResponse:
        Represents an outgoing chat response containing the generated
        answer.

Validation Details:

    ChatAnswer:
        - answer: string
        - Minimum length: 1
        - Maximum length: 4096

    UploadResponse:
        - session_id: string
        - indexed: boolean
        - message: optional string

    ChatRequest:
        - session_id: string
        - message: string

    ChatResponse:
        - answer: string

Dependencies:
    - pydantic.BaseModel: Defines structured validation models.
    - pydantic.Field: Applies field constraints.
    - typing.Annotated: Attaches validation metadata to the answer field.
    - enum.Enum: Defines the supported prompt-type values.

Pipeline Position:
    These models define the data contracts used by the API and application
    components. ChatRequest and UploadResponse support incoming requests
    and upload results. ChatAnswer can validate generated answer content,
    while ChatResponse structures the answer returned to the client.
    PromptType provides named values for selecting registered prompt
    templates.

Important Notes:
    - These classes define schemas; they do not perform document ingestion,
      retrieval, prompt execution, or LLM inference.
    - Pydantic validates values when model instances are created.
    - ChatAnswer has an explicit answer-length constraint.
    - ChatResponse.answer and ChatRequest fields do not define additional
      minimum or maximum length constraints in this module.
    - UploadResponse.message is optional and defaults to None.
"""

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field


class ChatAnswer(BaseModel):
    """Validate the generated chat answer and enforce its length limits."""

    answer: Annotated[str, Field(min_length=1, max_length=4096)]


class PromptType(str, Enum):
    """Identify the supported prompt templates by their registry keys."""

    CONTEXTUALIZE_QUESTION = "contextualize_question"
    CONTEXT_QA = "context_qa"


class UploadResponse(BaseModel):
    """Represent the result of a document upload and indexing operation."""

    session_id: str
    indexed: bool
    message: str | None = None


class ChatRequest(BaseModel):
    """Represent an incoming chat request from a client."""

    session_id: str
    message: str


class ChatResponse(BaseModel):
    """Represent the chat answer returned to a client."""

    answer: str


# =============================================================================
# MODELS - PURPOSE, WORKFLOW & FLOWCHART
# =============================================================================
#
# Purpose:
# Defines the structured data models and validation rules used to exchange
# upload and chat information between the API, application pipeline, and client.
#
# WORKFLOW DESCRIPTION:
#
# 1. A client sends a document-upload request or a chat request to the API.
#
# 2. For a chat request, the API uses ChatRequest to validate and structure
#    the incoming session_id and message fields.
#
# 3. The application processes the chat request through the RAG pipeline.
#
# 4. PromptType provides the supported prompt identifiers:
#       a. CONTEXTUALIZE_QUESTION
#       b. CONTEXT_QA
#
# 5. After answer generation, ChatAnswer can validate the answer string and
#    enforce its minimum and maximum length constraints.
#
# 6. ChatResponse structures the answer returned by the API to the client.
#
# 7. For document uploads, the API uses UploadResponse to return the session
#    ID, indexing status, and an optional status message.
#
# 8. Pydantic performs field validation when instances of these models are
#    created. Invalid values cause a validation error.
#
# FLOWCHART:
#
#                     Client
#                       |
#             ┌─────────┴─────────┐
#             ▼                   ▼
#       Chat Request         Document Upload
#             |                   |
#             ▼                   ▼
#        ChatRequest         Upload Processing
#             |                   |
#             ▼                   ▼
#        RAG Pipeline        UploadResponse
#             |
#             ├──────────────► PromptType
#             |                Prompt Selection
#             |
#             ▼
#        Answer Generation
#             |
#             ▼
#          ChatAnswer
#        Answer Validation
#             |
#             ▼
#        ChatResponse
#             |
#             ▼
#           Client
#
# =============================================================================
