
"""
PROJECT: End-to-End LLMOps Project
MODULE: main.py
APPLICATION: Multi-Document RAG Chat Application
FRAMEWORK: FastAPI

PURPOSE:
    Provides REST APIs for document upload, FAISS indexing,
    conversational RAG, session management, and frontend serving.

FUNCTION DEFINITIONS:
    health(): Returns application health status.
    home(): Serves the frontend HTML page.
    upload(): Uploads documents and creates a session-specific FAISS index.
    chat(): Processes questions using ConversationalRAG and chat history.

MAIN COMPONENTS:
    FastAPI: Handles HTTP requests and API responses.
    ChatIngestor: Loads, chunks, embeds, and indexes documents.
    ConversationalRAG: Handles retrieval, generation, and Guardrails.
    FastAPIFileAdapter: Adapts uploaded files for document ingestion.
    SESSIONS: Stores temporary conversation history.

API ENDPOINTS:
    GET  /health  -> Application health check.
    GET  /        -> Frontend page.
    POST /upload  -> Document upload and indexing.
    POST /chat    -> Conversational RAG.

IMPORTANT NOTES:
    - Each upload creates a separate session and FAISS index.
    - Conversation history is stored in memory.
    - History is lost when the application restarts.
    - Guardrails are managed inside the RAG pipeline.
    - Similarity search is used by the API.
    - Request and response schemas are maintained in models.py.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from langchain_core.messages import HumanMessage, AIMessage

from multi_doc_chat.src.document_ingestion.ingestion_orchestrator import ChatIngestor
from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG
from multi_doc_chat.utils.document_ops import FastAPIFileAdapter
from multi_doc_chat.exception.custom_exception import DocumentPortalException
from multi_doc_chat.logger import GLOBAL_LOGGER as log

from multi_doc_chat.model.models import UploadResponse, ChatRequest, ChatResponse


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

# Configure allowed frontend origins through the environment variable.
# Example: CORS_ORIGINS=http://localhost:8000,http://127.0.0.1:8000

origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:8000,http://127.0.0.1:8000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins],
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

# Stores conversation history separately for each upload session.
# History is temporary and is lost when the application restarts.

SESSIONS: Dict[str, List[dict]] = {}


# =============================================================================
# 5. API ROUTES
# =============================================================================


# -----------------------------------------------------------------------------
# 5.1 HEALTH CHECK
# -----------------------------------------------------------------------------

@app.get("/health")
def health() -> Dict[str, str]:
    """Return the application health status."""
    return {"status": "ok"}


# -----------------------------------------------------------------------------
# 5.2 HOME PAGE
# -----------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    """Serve the frontend index.html page."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
    )


# -----------------------------------------------------------------------------
# 5.3 DOCUMENT UPLOAD AND INGESTION
# -----------------------------------------------------------------------------

@app.post("/upload", response_model=UploadResponse)
async def upload(files: List[UploadFile] = File(...)) -> UploadResponse:
    """
    Upload documents, create a session, and build a FAISS index.

    Workflow:
        1. Validate uploaded files.
        2. Adapt FastAPI files.
        3. Initialize ChatIngestor.
        4. Generate a session ID.
        5. Process documents and create the FAISS retriever.
        6. Initialize conversation history.
        7. Return the session ID.
    """

    # Step 1: Validate uploaded files.
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    try:
        # Step 2: Adapt uploaded files for document ingestion.
        wrapped_files = [FastAPIFileAdapter(file) for file in files]

        # Step 3: Initialize document ingestion.
        ingestor = ChatIngestor(use_session_dirs=True)

        # Step 4: Get the generated session ID.
        session_id = ingestor.session_id

        # Step 5: Process documents and create the FAISS index.
        ingestor.build_retriever(
            uploaded_files=wrapped_files,
            search_type="similarity",
        )

        # Step 6: Initialize empty conversation history.
        SESSIONS[session_id] = []

        # Step 7: Return upload status.
        return UploadResponse(
            session_id=session_id,
            indexed=True,
            message="Indexing complete with similarity search",
        )

    except DocumentPortalException as exc:
        log.exception("Document ingestion failed")
        raise HTTPException(status_code=500, detail="Document processing failed") from exc

    except Exception as exc:
        log.exception("Unexpected upload error")
        raise HTTPException(status_code=500, detail="Upload failed") from exc


# -----------------------------------------------------------------------------
# 5.4 CONVERSATIONAL RAG CHAT
# -----------------------------------------------------------------------------

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    """
    Answer questions using session-specific documents and chat history.

    Workflow:
        1. Extract and validate session and message.
        2. Initialize ConversationalRAG.
        3. Load the session-specific FAISS index.
        4. Convert stored history into LangChain messages.
        5. Invoke the RAG pipeline with chat history.
        6. Update conversation history.
        7. Return the generated answer.
    """

    # Step 1: Extract and validate request information.
    session_id = req.session_id
    message = req.message.strip()

    if not session_id or session_id not in SESSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired session_id. Re-upload documents.",
        )

    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    try:
        # Step 2: Initialize Conversational RAG.
        rag = ConversationalRAG(session_id=session_id)

        # Step 3: Load the session-specific FAISS index.
        index_path = str(Path("faiss_index") / session_id)

        rag.load_retriever_from_faiss(
            index_path=index_path,
            search_type="similarity",
        )

        # Step 4: Retrieve stored conversation history.
        history = SESSIONS[session_id]
        lc_history = []

        # Step 5: Convert history dictionaries into LangChain messages.
        for item in history:
            if item["role"] == "user":
                lc_history.append(HumanMessage(content=item["content"]))
            elif item["role"] == "assistant":
                lc_history.append(AIMessage(content=item["content"]))

        # Step 6: Invoke RAG with the user query and conversation history.
        answer = rag.invoke(message, chat_history=lc_history)

        # Step 7: Update conversation history.
        history.extend([
            {"role": "user", "content": message},
            {"role": "assistant", "content": answer},
        ])

        # Step 8: Return the generated answer.
        return ChatResponse(answer=answer)

    except DocumentPortalException as exc:
        log.exception("RAG pipeline failed", session_id=session_id)
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing your question.",
        ) from exc

    except Exception as exc:
        log.exception("Unexpected chat endpoint error", session_id=session_id)
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing your question.",
        ) from exc


# =============================================================================
# 6. APPLICATION ENTRYPOINT
# =============================================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )


# =============================================================================
# 7. APPLICATION WORKFLOW
# =============================================================================
#
# DOCUMENT UPLOAD:
#
# User -> Frontend -> POST /upload
#      -> FastAPIFileAdapter
#      -> ChatIngestor
#      -> Document Loading
#      -> Chunking
#      -> Embedding Generation
#      -> FAISS Index Creation
#      -> Session Initialization
#      -> Return Session ID
#
# CHAT:
#
# User -> POST /chat
#      -> Validate Session and Message
#      -> ConversationalRAG
#      -> Load FAISS Retriever
#      -> Input Guardrails
#      -> Query Rewriting and Retrieval
#      -> Intermediate Guardrails
#      -> Safe Context
#      -> Answer Generation
#      -> Output Guardrails
#      -> Update Conversation History
#      -> Return ChatResponse
#
# =============================================================================
# 8. APPLICATION FLOWCHART
# =============================================================================
#
# ```mermaid
# flowchart TD
#     A[User] --> B[FastAPI Application]
#     B --> C{Select Operation}
#
#     C -->|Health| D[GET /health]
#     D --> E[Return Status]
#
#     C -->|Frontend| F[GET /]
#     F --> G[Render index.html]
#
#     C -->|Upload| H[POST /upload]
#     H --> I[FastAPIFileAdapter]
#     I --> J[ChatIngestor]
#     J --> K[Load and Chunk Documents]
#     K --> L[Generate Embeddings]
#     L --> M[Create FAISS Index]
#     M --> N[Initialize Session]
#     N --> O[Return Session ID]
#
#     C -->|Chat| P[POST /chat]
#     P --> Q[Validate Session and Message]
#     Q --> R[ConversationalRAG]
#     R --> S[Input Guardrails]
#     S --> T[Query Rewriting and Retrieval]
#     T --> U[Intermediate Guardrails]
#     U --> V[Generate Answer]
#     V --> W[Output Guardrails]
#     W --> X[Update Chat History]
#     X --> Y[Return ChatResponse]
# ```
#
# =============================================================================
