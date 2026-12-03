
"""
===============================================================================
PROJECT: End-to-End LLMOps Project
MODULE: main.py
APPLICATION: Multi-Document RAG Chat Application
FRAMEWORK: FastAPI
===============================================================================

1. MODULE DESCRIPTION
---------------------
This module implements the FastAPI backend for the Multi-Document RAG
(Retrieval-Augmented Generation) application.

It provides REST API endpoints for:

    1. Checking application health.
    2. Serving the frontend application.
    3. Uploading multiple documents.
    4. Processing and indexing uploaded documents.
    5. Creating session-specific FAISS indexes.
    6. Answering questions using Conversational RAG.
    7. Maintaining conversation history for each session.

The actual document ingestion and RAG logic are implemented in separate
modules. This file is responsible for API request handling and orchestration.

2. MAIN COMPONENTS
------------------

FastAPI:
    Handles HTTP requests, routing, validation, and API responses.

Pydantic Models:
    Imported from multi_doc_chat/model/models.py.
    Define the request and response structures.

FastAPIFileAdapter:
    Adapts FastAPI UploadFile objects to the interface expected by ChatIngestor.

ChatIngestor:
    Loads documents, splits them into chunks, generates embeddings,
    and creates the FAISS index.

ConversationalRAG:
    Loads the FAISS retriever, retrieves relevant document chunks,
    uses conversation history, and generates answers.

SESSIONS:
    Maintains temporary in-memory conversation history for each upload session.

3. FUNCTION DEFINITIONS
-----------------------

FastAPIFileAdapter.__init__(uf):
    Initializes the file adapter and preserves the uploaded filename.

FastAPIFileAdapter.getbuffer():
    Reads and returns uploaded file contents as bytes.

health():
    Returns the application health status.

home(request):
    Serves the frontend index.html page.

upload(files):
    Accepts uploaded documents, initializes ChatIngestor, processes documents,
    creates a FAISS index, initializes session history, and returns the
    generated session ID.

chat(req):
    Validates the session and user message, loads the corresponding FAISS
    retriever, converts conversation history into LangChain messages,
    invokes the Conversational RAG pipeline, updates conversation history,
    and returns the generated answer.

Application entrypoint:
    Starts the FastAPI application using Uvicorn.

4. API ENDPOINTS
----------------

GET /health:
    Checks whether the application is running.

GET /:
    Serves the frontend HTML page.

POST /upload:
    Uploads and indexes documents and returns a session ID.

POST /chat:
    Accepts a user question and returns an answer based on uploaded documents.

5. RETRIEVAL CONFIGURATION
--------------------------

Search type: MMR (Maximum Marginal Relevance)
fetch_k: 20
lambda_mult: 0.5

6. IMPORTANT DESIGN NOTES
-------------------------

- Each document upload creates a separate session.
- FAISS indexes are persisted separately for each session.
- Conversation history is stored in application memory.
- Conversation history is lost when the application restarts.
- Request and response schemas are maintained centrally in models.py.
- Document ingestion and RAG logic are separated from the API layer.
- Exceptions are converted into appropriate HTTP responses.

===============================================================================
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

from fastapi import (
    FastAPI,
    File,
    HTTPException,
    Request,
    UploadFile,
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from langchain_core.messages import HumanMessage, AIMessage

from multi_doc_chat.src.document_ingestion.data_ingestion import ChatIngestor
from multi_doc_chat.src.document_chat.retrieval import ConversationalRAG
from multi_doc_chat.exception.custom_exception import DocumentPortalException
from multi_doc_chat.logger import GLOBAL_LOGGER as log

# Centralized Pydantic request and response models
from multi_doc_chat.model.models import (
    UploadResponse,
    ChatRequest,
    ChatResponse,
)


# =============================================================================
# 1. FASTAPI APPLICATION INITIALIZATION
# =============================================================================

app = FastAPI(
    title="MultiDocChat",
    version="0.1.0",
    description="Multi-Document Retrieval-Augmented Generation API",
)


# =============================================================================
# 2. CORS CONFIGURATION
# =============================================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# 3. STATIC FILES AND HTML TEMPLATES
# =============================================================================

BASE_DIR = Path(__file__).resolve().parent

static_dir = BASE_DIR / "static"
templates_dir = BASE_DIR / "templates"

app.mount(
    "/static",
    StaticFiles(directory=str(static_dir)),
    name="static",
)

templates = Jinja2Templates(directory=str(templates_dir))


# =============================================================================
# 4. SESSION MANAGEMENT
# =============================================================================

# Stores conversation history separately for each document upload session.
#
# Example:
#
# {
#     "session_123": [
#         {"role": "user", "content": "What is machine learning?"},
#         {"role": "assistant", "content": "Machine learning is..."}
#     ]
# }
#
# NOTE:
# This is an in-memory dictionary. Conversation history is lost
# when the application restarts.

SESSIONS: Dict[str, List[dict]] = {}


# =============================================================================
# 5. FASTAPI FILE ADAPTER
# =============================================================================

class FastAPIFileAdapter:
    """
    Adapts FastAPI UploadFile objects to the interface expected by ChatIngestor.

    ChatIngestor expects uploaded files to expose:
        - name
        - getbuffer()

    This adapter provides those attributes without changing the
    document ingestion component.
    """

    def __init__(self, uf: UploadFile):
        """
        Initialize the adapter.

        Args:
            uf: Uploaded file received through FastAPI.
        """

        self._uf = uf
        self.name = uf.filename or "file"

    def getbuffer(self) -> bytes:
        """
        Read the uploaded file and return its contents as bytes.

        Returns:
            Uploaded file contents in bytes.
        """

        self._uf.file.seek(0)
        return self._uf.file.read()


# =============================================================================
# 6. API ROUTES
# =============================================================================


# -----------------------------------------------------------------------------
# 6.1 HEALTH CHECK ENDPOINT
# -----------------------------------------------------------------------------

@app.get("/health")
def health() -> Dict[str, str]:
    """
    Check whether the FastAPI application is running.

    Returns:
        Dictionary containing application status.
    """

    return {"status": "ok"}


# -----------------------------------------------------------------------------
# 6.2 HOME PAGE ENDPOINT
# -----------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    """
    Serve the frontend HTML page.

    Args:
        request: Incoming FastAPI request.

    Returns:
        Rendered index.html page.
    """

    return templates.TemplateResponse(
        request=request,
        name="index.html",
    )


# -----------------------------------------------------------------------------
# 6.3 DOCUMENT UPLOAD AND INGESTION ENDPOINT
# -----------------------------------------------------------------------------

@app.post("/upload", response_model=UploadResponse)
async def upload(
    files: List[UploadFile] = File(...),
) -> UploadResponse:
    """
    Upload and process multiple documents.

    Workflow:
        1. Validate uploaded files.
        2. Adapt FastAPI UploadFile objects.
        3. Initialize ChatIngestor.
        4. Generate a unique session ID.
        5. Load and process uploaded documents.
        6. Split documents into chunks.
        7. Generate embeddings.
        8. Create and persist the FAISS index.
        9. Initialize conversation history.
        10. Return the session ID.

    Args:
        files: List of uploaded documents.

    Returns:
        UploadResponse containing session ID and indexing status.

    Raises:
        HTTPException: If upload or document processing fails.
    """

    # Step 1: Validate uploaded files.
    if not files:
        raise HTTPException(
            status_code=400,
            detail="No files uploaded",
        )

    try:
        # Step 2: Adapt FastAPI files to the ingestion interface.
        wrapped_files = [
            FastAPIFileAdapter(file)
            for file in files
        ]

        # Step 3: Initialize document ingestion.
        ingestor = ChatIngestor(use_session_dirs=True)

        # Step 4: Retrieve the generated session ID.
        session_id = ingestor.session_id

        # Step 5: Process documents and create the FAISS retriever.
        #
        # Retrieval configuration:
        # search_type = MMR
        # fetch_k = 20
        # lambda_mult = 0.5

        ingestor.built_retriver(
            uploaded_files=wrapped_files,
            search_type="similarity",
        )   

        # Step 6: Initialize empty conversation history.
        SESSIONS[session_id] = []

        # Step 7: Return successful indexing response.
        return UploadResponse(
            session_id=session_id,
            indexed=True,
            message="Indexing complete with similarity search",
        )

    except DocumentPortalException as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {e}",
        )


# -----------------------------------------------------------------------------
# 6.4 CONVERSATIONAL RAG CHAT ENDPOINT
# -----------------------------------------------------------------------------

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    """
    Answer user questions using uploaded documents and conversation history.

    Workflow:
        1. Extract session ID and user message.
        2. Validate session ID.
        3. Validate that the message is not empty.
        4. Initialize ConversationalRAG.
        5. Load the session-specific FAISS retriever.
        6. Convert stored history into LangChain messages.
        7. Invoke the RAG pipeline.
        8. Update conversation history.
        9. Return the generated answer.

    Args:
        req: ChatRequest containing session ID and user message.

    Returns:
        ChatResponse containing the generated answer.

    Raises:
        HTTPException: If session validation or RAG execution fails.
    """

    # Step 1: Extract request information.
    session_id = req.session_id
    message = req.message.strip()

    # Step 2: Validate session.
    if not session_id or session_id not in SESSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired session_id. Re-upload documents.",
        )

    # Step 3: Validate user message.
    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty",
        )

    try:
        # Step 4: Initialize Conversational RAG.
        rag = ConversationalRAG(session_id=session_id)

        # Step 5: Load the persisted FAISS index for this session.
        index_path = f"faiss_index/{session_id}"

        rag.load_retriever_from_faiss(
            index_path=index_path,
            search_type="similarity")

        # Step 6: Retrieve stored conversation history.
        simple = SESSIONS.get(session_id, [])

        # Step 7: Convert history dictionaries into LangChain messages.
        lc_history = []

        for item in simple:
            role = item.get("role")
            content = item.get("content", "")

            if role == "user":
                lc_history.append(
                    HumanMessage(content=content)
                )

            elif role == "assistant":
                lc_history.append(
                    AIMessage(content=content)
                )

        # Step 8: Invoke the Conversational RAG pipeline.
        answer = rag.invoke(
            message,
            chat_history=lc_history,
        )

        # Step 9: Update conversation history.
        simple.append(
            {
                "role": "user",
                "content": message,
            }
        )

        simple.append(
            {
                "role": "assistant",
                "content": answer,
            }
        )

        SESSIONS[session_id] = simple

        # Step 10: Return generated response.
        return ChatResponse(answer=answer)

    except DocumentPortalException as e:
        log.error("RAG pipeline failed", error=str(e),session_id=session_id,)
        raise HTTPException(status_code=500,
            detail="Something went wrong while processing your question. Please try again.",)

    except Exception:
        log.exception("Unexpected chat endpoint error",session_id=session_id)
        raise HTTPException(status_code=500,
                detail="Something went wrong while processing your question. Please try again.")


# =============================================================================
# 7. APPLICATION ENTRYPOINT
# =============================================================================

if __name__ == "__main__":
    """
    Start the FastAPI application using Uvicorn.

    Run directly:
        python main.py

    Alternatively:
        uvicorn main:app --host 0.0.0.0 --port 8000 --reload
    """

    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )


# =============================================================================
# 8. APPLICATION WORKFLOW
# =============================================================================
#
# A. DOCUMENT UPLOAD WORKFLOW
#
# User
#   |
#   v
# Frontend
#   |
#   v
# POST /upload
#   |
#   v
# FastAPI receives uploaded files
#   |
#   v
# FastAPIFileAdapter
#   |
#   v
# ChatIngestor
#   |
#   +--> Load documents
#   |
#   +--> Split documents into chunks
#   |
#   +--> Generate embeddings
#   |
#   +--> Create FAISS index
#   |
#   +--> Persist index using session ID
#   |
#   v
# Initialize SESSIONS[session_id]
#   |
#   v
# Return session_id to frontend
#
#
# B. CHAT WORKFLOW
#
# User asks a question
#   |
#   v
# Frontend
#   |
#   v
# POST /chat
#   |
#   v
# Validate session ID and message
#   |
#   v
# ConversationalRAG
#   |
#   v
# Load session-specific FAISS index
#   |
#   v
# Retrieve relevant chunks using MMR
#   |
#   v
# Convert conversation history into LangChain messages
#   |
#   v
# Invoke RAG pipeline
#   |
#   v
# Generate answer using retrieved context and conversation history
#   |
#   v
# Update SESSIONS[session_id]
#   |
#   v
# Return ChatResponse
#
#
# C. ERROR HANDLING
#
# API Request
#    |
#    v
# Endpoint execution
#    |
#    +---- DocumentPortalException
#    |           |
#    |           v
#    |      HTTP 500 response
#    |
#    +---- Other Exception
#                |
#                v
#           HTTP 500 response
#
#
# =============================================================================
# 9. APPLICATION FLOWCHART
# =============================================================================
#
# ```mermaid
# flowchart TD
#     A[User opens application] --> B[FastAPI]
#     B --> C{Select operation}
#
#     C -->|Health check| D[GET /health]
#     D --> E[Return status OK]
#
#     C -->|Open frontend| F[GET /]
#     F --> G[Render index.html]
#
#     C -->|Upload documents| H[POST /upload]
#     H --> I[Validate uploaded files]
#     I --> J[FastAPIFileAdapter]
#     J --> K[ChatIngestor]
#     K --> L[Load and split documents]
#     L --> M[Generate embeddings]
#     M --> N[Create and persist FAISS index]
#     N --> O[Initialize session history]
#     O --> P[Return session ID]
#
#     C -->|Ask question| Q[POST /chat]
#     Q --> R{Valid session and message?}
#     R -->|No| S[Return HTTP 400]
#     R -->|Yes| T[Initialize ConversationalRAG]
#     T --> U[Load session FAISS index]
#     U --> V[Retrieve relevant chunks using MMR]
#     V --> W[Convert chat history]
#     W --> X[Invoke RAG pipeline]
#     X --> Y[Generate answer]
#     Y --> Z[Update session history]
#     Z --> AA[Return ChatResponse]
# ```
#
# =============================================================================
