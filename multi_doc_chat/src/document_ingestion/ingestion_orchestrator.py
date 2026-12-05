
"""
===============================================================================
Module: ingestion_orchestrator.py

Purpose:
    Coordinates document ingestion and creates a configured retriever
    for the multi-document RAG application.

Main Class:
    ChatIngestor:
        Handles file saving, document loading, chunking, FAISS indexing,
        and retriever creation.

Main Function:
    generate_session_id():
        Generates a unique ID for each ingestion session.

Dependencies:
    - ModelLoader
    - file_io.save_uploaded_files
    - document_ops.load_documents
    - chunking.split_documents
    - faiss_manager.FaissManager
    - Custom Logger
    - DocumentPortalException

Pipeline Position:
    Document Ingestion stage. Returns a configured retriever to retrieval.py.

Important Notes:
    - step_01_document_chunker.py handles document splitting.
    - step_02_faiss_index_manager.py handles FAISS indexing and duplicate prevention.
    - FaissManager is re-exported to preserve existing imports.
===============================================================================
"""

from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Optional
import uuid

from langchain_core.documents import Document

from multi_doc_chat.utils.model_loader import ModelLoader
from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.exception.custom_exception import DocumentPortalException
from multi_doc_chat.utils.file_io import save_uploaded_files
from multi_doc_chat.utils.document_ops import load_documents

from multi_doc_chat.src.document_ingestion.step_01_document_chunker import split_documents
from multi_doc_chat.src.document_ingestion.step_02_faiss_index_manager import FaissManager

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def generate_session_id() -> str:
    """Generate a unique session ID using timestamp and UUID."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    return f"session_{timestamp}_{unique_id}"


class ChatIngestor:
    """Coordinate document ingestion and retriever creation."""

    def __init__(self, temp_base: str = "data", faiss_base: str = "faiss_index", use_session_dirs: bool = True, session_id: Optional[str] = None):
        """Initialize ModelLoader and create ingestion directories."""
        try:
            self.model_loader = ModelLoader()
            self.use_session = use_session_dirs
            self.session_id = session_id or generate_session_id()

            self.temp_base = Path(temp_base)
            self.temp_base.mkdir(parents=True, exist_ok=True)

            self.faiss_base = Path(faiss_base)
            self.faiss_base.mkdir(parents=True, exist_ok=True)

            self.temp_dir = self._resolve_dir(self.temp_base)
            self.faiss_dir = self._resolve_dir(self.faiss_base)

            log.info("ChatIngestor initialized", session_id=self.session_id, temp_dir=str(self.temp_dir), faiss_dir=str(self.faiss_dir), sessionized=self.use_session)

        except Exception as e:
            log.error("Failed to initialize ChatIngestor", error=str(e))
            raise DocumentPortalException("Initialization error in ChatIngestor", e) from e

    def _resolve_dir(self, base: Path) -> Path:
        """Create a session-specific directory or return the shared directory."""
        if self.use_session:
            directory = base / self.session_id
            directory.mkdir(parents=True, exist_ok=True)
            return directory
        return base

    def _split(self, docs: List[Document], chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Document]:
        """Delegate document splitting to chunking.py."""
        return split_documents(docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)


    def build_retriever(self, uploaded_files: Iterable, *, chunk_size: int = 1000,
                        chunk_overlap: int = 200, k: int = 5, search_type: str = "mmr",
                        fetch_k: int = 20, lambda_mult: float = 0.5):
        """Save, load, chunk, index documents, and return a configured retriever."""
        try:
            if search_type not in {"similarity", "mmr"}:
                raise ValueError("search_type must be 'similarity' or 'mmr'")

            paths = save_uploaded_files(uploaded_files, self.temp_dir)
            if not paths:
                raise ValueError("No files were saved")

            docs = load_documents(paths)
            if not docs:
                raise ValueError("No valid documents were loaded")

            chunks = self._split(docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
            if not chunks:
                raise ValueError("Document chunking produced no chunks")

            fm = FaissManager(self.faiss_dir, self.model_loader)

            if fm._exists():
                vector_store = fm.load_or_create()
                added = fm.add_documents(chunks)
            else:
                texts = [chunk.page_content for chunk in chunks]
                metadatas = [chunk.metadata for chunk in chunks]
                vector_store = fm.load_or_create(texts=texts, metadatas=metadatas)
                fm.register_existing_documents(chunks)
                added = len(chunks)

            log.info("FAISS index updated", added=added, index=str(self.faiss_dir))

            search_kwargs = {"k": k}
            if search_type == "mmr":
                search_kwargs.update({"fetch_k": fetch_k, "lambda_mult": lambda_mult})

            log.info("Retriever configured", search_type=search_type, **search_kwargs)
            return vector_store.as_retriever(search_type=search_type, search_kwargs=search_kwargs)

        except Exception as e:
            log.error("Failed to build retriever", error=str(e))
            raise DocumentPortalException("Failed to build retriever", e) from e

    def built_retriver(self, *args, **kwargs):
        """Backward-compatible alias for the previous misspelled method."""
        return self.build_retriever(*args, **kwargs)


# =============================================================================
# DATA INGESTION - WORKFLOW & FLOWCHART
# =============================================================================

# NUMBERED WORKFLOW:
#
# 1. ChatIngestor receives uploaded files.
# 2. save_uploaded_files() saves files in the session directory.
# 3. load_documents() loads the uploaded documents.
# 4. split_documents() creates overlapping document chunks.
# 5. FaissManager initializes the embedding model and FAISS directory.
# 6. Existing indexes are loaded, or a new index is created.
# 7. Duplicate chunks are skipped using fingerprints.
# 8. New chunks are added to the FAISS index.
# 9. Similarity or MMR retrieval parameters are configured.
# 10. The retriever is returned to the RAG pipeline.


# IMPORTANT NOTES:
#
# - data_ingestion.py coordinates the ingestion process.
# - chunking.py handles document splitting.
# - faiss_manager.py handles vector indexing and duplicate prevention.
# - ModelLoader provides the embedding model.
# - Existing FaissManager imports remain compatible.


# ASCII FLOWCHART:
#
#          Uploaded Files
#                |
#                v
#           ChatIngestor
#                |
#                v
#        Save and Load Files
#                |
#                v
#         split_documents()
#                |
#                v
#          Document Chunks
#                |
#                v
#          FaissManager
#                |
#                v
#         Check FAISS Index
#           /         \
#       Exists         New
#         |             |
#         v             v
#     Load Index     Create Index
#         |             |
#         v             v
#    Add New Chunks  Register Chunks
#         \             /
#          \           /
#           v         v
#          FAISS Vector Store
#                  |
#                  v
#         Configure Retriever
#                  |
#                  v
#          Return Retriever
#                  |
#                  v
#         Conversational RAG
#
# =============================================================================
