"""
Module: data_ingestion.py

Purpose:
    Handles document ingestion for the multi-document RAG application.
    Converts uploaded files into searchable FAISS vector indexes by
    loading, splitting, embedding, and indexing document chunks.

Workflow:
    Uploaded Files
        -> Save Files (file_io.py)
        -> Load Documents (document_ops.py)
        -> Split Documents into Chunks
        -> Generate Chunk Fingerprints
        -> Generate Embeddings (ModelLoader)
        -> Create or Update FAISS Index
        -> Prevent Duplicate Chunks
        -> Configure Retriever (Similarity / MMR)
        -> Return Retriever to the RAG Pipeline

Main Classes:

    ChatIngestor:
        Coordinates the complete ingestion process, including file
        handling, document loading, chunking, FAISS indexing, and
        retriever creation.

    FaissManager:
        Manages FAISS index creation, loading, document updates,
        and duplicate detection using chunk fingerprints.

    ModelLoader:
        Loads the configured embedding model used to convert document
        chunks into numerical vectors.

Function Reference:

    generate_session_id():
        Generates a unique session ID using the current timestamp and UUID.

    ChatIngestor.__init__():
        Initializes ModelLoader and creates temporary and FAISS directories.

    ChatIngestor._resolve_dir():
        Creates and returns a session-specific or shared directory.

    ChatIngestor._split():
        Splits loaded documents into overlapping chunks using
        RecursiveCharacterTextSplitter.

    ChatIngestor.built_retriver():
        Saves uploaded files, loads documents, splits them into chunks,
        creates or updates the FAISS index, prevents duplicate insertion,
        configures retrieval parameters, and returns a retriever.

    FaissManager.__init__():
        Initializes the FAISS directory, loads ingestion metadata,
        and initializes the embedding model.

    FaissManager._exists():
        Checks whether the FAISS index files already exist.

    FaissManager._fingerprint():
        Generates a chunk fingerprint using the normalized source name,
        page/row location, and SHA-256 content hash.

    FaissManager._save_meta():
        Saves indexed chunk fingerprints in ingested_meta.json.

    FaissManager.register_existing_documents():
        Registers chunks already inserted during initial FAISS creation.

    FaissManager.add_documents():
        Identifies and inserts only new chunks into the existing index.

    FaissManager.load_or_create():
        Loads an existing FAISS index or creates a new one from supplied
        document chunks.

Duplicate Prevention:
    Each chunk is identified using its source name, page/row location,
    and content hash. This helps prevent repeated uploads from inserting
    the same chunks again when the generated filename suffix changes.

Dependencies:
    - LangChain Documents and Text Splitters
    - FAISS
    - ModelLoader
    - file_io.save_uploaded_files
    - document_ops.load_documents
    - Custom Logger
    - DocumentPortalException

Pipeline Position:
    This module belongs to the Data Ingestion stage. Its output is a
    configured LangChain retriever, which is consumed by retrieval.py
    during the conversational RAG pipeline.

Important Notes:
    - New indexes already contain their initial document chunks.
    - Existing indexes receive only chunks with unseen fingerprints.
    - FAISS stores vectors and documents; ingested_meta.json tracks
      the fingerprints of indexed chunks.
    - Session-specific directories keep uploaded files and indexes
      separated between sessions.
    - Indexes created using older fingerprint logic may need rebuilding
      in a fresh session directory.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional, Dict, Any
from datetime import datetime

import hashlib
import json
import sys
import uuid
import re

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS

from multi_doc_chat.utils.model_loader import ModelLoader
from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.exception.custom_exception import DocumentPortalException
from multi_doc_chat.utils.file_io import save_uploaded_files
from multi_doc_chat.utils.document_ops import load_documents


def generate_session_id() -> str:
    """Generate a unique session ID using the current timestamp and UUID."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    return f"session_{timestamp}_{unique_id}"


class ChatIngestor:
    """Handle document ingestion, chunking, FAISS indexing and retriever creation."""

    def __init__(self, temp_base: str = "data", faiss_base: str = "faiss_index", use_session_dirs: bool = True, session_id: Optional[str] = None):
        """Initialize the model loader and create temporary and FAISS directories."""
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
        """Create and return a session-specific directory or the shared base directory."""
        if self.use_session:
            directory = base / self.session_id
            directory.mkdir(parents=True, exist_ok=True)
            return directory
        return base

    def _split(self, docs: List[Document], chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Document]:
        """Split documents into overlapping chunks to improve retrieval."""
        splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        chunks = splitter.split_documents(docs)
        log.info("Documents split", chunks=len(chunks), chunk_size=chunk_size, overlap=chunk_overlap)
        return chunks

    def built_retriver(self, uploaded_files: Iterable, *, chunk_size: int = 1000, chunk_overlap: int = 200, k: int = 5, search_type: str = "mmr", fetch_k: int = 20, lambda_mult: float = 0.5):
        """Process uploaded files, update FAISS and return a configured retriever."""
        try:
            paths = save_uploaded_files(uploaded_files, self.temp_dir)
            docs = load_documents(paths)

            if not docs:
                raise ValueError("No valid documents loaded")

            chunks = self._split(docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
            fm = FaissManager(self.faiss_dir, self.model_loader)

            texts = [chunk.page_content for chunk in chunks]
            metadatas = [chunk.metadata for chunk in chunks]

            # New indexes already contain the initial chunks. Existing indexes need only new chunks.
            if fm._exists():
                vector_store = fm.load_or_create()
                added = fm.add_documents(chunks)
            else:
                vector_store = fm.load_or_create(texts=texts, metadatas=metadatas)
                fm.register_existing_documents(chunks)
                added = len(chunks)

            log.info("FAISS index updated", added=added, index=str(self.faiss_dir))

        
            # Configure retrieval parameters.
            search_kwargs = {"k": k}

            if search_type == "mmr":
                search_kwargs.update({
                    "fetch_k": fetch_k,
                    "lambda_mult": lambda_mult
                })
                log.info(
                    "Using MMR search",
                    k=k,
                    fetch_k=fetch_k,
                    lambda_mult=lambda_mult
                )
            else:
                log.info("Using similarity search", k=k)

            return vector_store.as_retriever(
                search_type=search_type,
                search_kwargs=search_kwargs
            )

        except Exception as e:
            log.error("Failed to build retriever", error=str(e))
            raise DocumentPortalException("Failed to build retriever", e) from e


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class FaissManager:
    """Create, load and update FAISS indexes while tracking ingested chunks."""

    def __init__(self, index_dir: Path, model_loader: Optional[ModelLoader] = None):
        """Initialize the index directory, metadata and embedding model."""
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        self.meta_path = self.index_dir / "ingested_meta.json"
        self._meta: Dict[str, Any] = {"rows": {}}

        if self.meta_path.exists():
            try:
                self._meta = json.loads(self.meta_path.read_text(encoding="utf-8")) or {"rows": {}}
            except Exception as e:
                log.warning("Could not read FAISS metadata; starting fresh", error=str(e))
                self._meta = {"rows": {}}

        self._meta.setdefault("rows", {})
        self.model_loader = model_loader or ModelLoader()
        self.emb = self.model_loader.load_embeddings()
        self.vs: Optional[FAISS] = None

    def _exists(self) -> bool:
        """Check whether the FAISS index files already exist."""
        return (self.index_dir / "index.faiss").exists() and (self.index_dir / "index.pkl").exists()


    @staticmethod
    def _fingerprint(text: str, md: Dict[str, Any]) -> str:
        """Generate a unique fingerprint for each document chunk."""
        source = Path(md.get("source") or md.get("file_path") or "unknown").stem
        source = re.sub(r"_([a-f0-9]{6})$", "", source)
        location = md.get("page", md.get("row", md.get("row_id", "unknown")))
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

        return f"{source}::{location}::{content_hash}"


    def _save_meta(self) -> None:
        """Save ingested chunk fingerprints to the metadata JSON file."""
        self.meta_path.write_text(json.dumps(self._meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def register_existing_documents(self, docs: List[Document]) -> None:
        """Register chunks that were already inserted during initial index creation."""
        for doc in docs:
            key = self._fingerprint(doc.page_content, doc.metadata or {})
            self._meta["rows"][key] = True

        self._save_meta()

    def add_documents(self, docs: List[Document]) -> int:
        """Add unique new chunks to FAISS and save their fingerprints."""
        if self.vs is None:
            raise RuntimeError("Call load_or_create() before add_documents().")

        new_docs = []
        new_keys = []
        seen_keys = set(self._meta["rows"])

        for doc in docs:
            key = self._fingerprint(doc.page_content, doc.metadata or {})

            if key in seen_keys:
                continue

            new_docs.append(doc)
            new_keys.append(key)
            seen_keys.add(key)

        if new_docs:
            self.vs.add_documents(new_docs)
            self.vs.save_local(str(self.index_dir))

            for key in new_keys:
                self._meta["rows"][key] = True

            self._save_meta()

        return len(new_docs)        

    
    def load_or_create(self, texts: Optional[List[str]] = None, metadatas: Optional[List[dict]] = None) -> FAISS:
        """Load an existing FAISS index or create a new one from document chunks."""
        if self._exists():
            self.vs = FAISS.load_local(str(self.index_dir), embeddings=self.emb, allow_dangerous_deserialization=True)
            return self.vs

        if not texts:
            raise DocumentPortalException("No existing FAISS index and no data to create one", sys)

        # FAISS.from_texts inserts all supplied chunks during initial creation.
        self.vs = FAISS.from_texts(texts=texts, embedding=self.emb, metadatas=metadatas or [])
        self.vs.save_local(str(self.index_dir))
        return self.vs



# =============================================================================
# DATA INGESTION - PURPOSE & WORKFLOW
# =============================================================================
#
# Purpose:
# Converts uploaded documents into a searchable FAISS retriever for the
# multi-document RAG pipeline. It handles file processing, text chunking,
# embedding generation, vector indexing, and duplicate prevention.
#
# Main Components:
#
#   ChatIngestor:
#       Manages document ingestion, chunking, and retriever creation.
#
#   FaissManager:
#       Creates, loads, and updates FAISS indexes and tracks indexed chunks.
#
#   ModelLoader:
#       Loads the embedding model used to convert text chunks into vectors.
#
# Workflow:
#
#   Uploaded Files (PDF / DOCX / TXT)
#        |
#        v
#   file_io.py
#   save_uploaded_files()
#        |
#        v
#   document_ops.py
#   load_documents()
#        |
#        v
#   RecursiveCharacterTextSplitter
#   Split documents into overlapping chunks
#        |
#        v
#   Generate Chunk Fingerprints
#   Source + Page/Row + SHA-256 Content Hash
#        |
#        v
#   model_loader.py
#   load_embeddings()
#        |
#        v
#   FaissManager
#        |
#        +---------------------------+
#        |                           |
#        v                           v
#   Existing Index                New Index
#        |                           |
#        v                           v
#   Load FAISS                  Create FAISS
#        |                           |
#        v                           v
#   Check Fingerprints          Register Existing Chunks
#        |                           |
#        v                           v
#   Add Only New Chunks         Save Metadata
#        |                           |
#        +-------------+-------------+
#                      |
#                      v
#               FAISS Vector Store
#                      |
#                      v
#               ingested_meta.json
#               Stores Chunk Fingerprints
#                      |
#                      v
#               Configure Retriever
#               Similarity / MMR Search
#                      |
#                      v
#               Return LangChain Retriever
#                      |
#                      v
#               RAG / Question-Answering Pipeline
#
# Important:
#   1. New indexes contain all initial chunks only once.
#   2. Existing indexes receive only chunks with unseen fingerprints.
#   3. Chunk fingerprints prevent repeated ingestion of identical chunks.
#   4. FAISS stores vectors and documents; metadata JSON tracks indexed chunks.
#   5. Each session can maintain its own temporary files and FAISS index.
#
# =============================================================================