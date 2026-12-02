"""
Module: document_ops.py

Purpose:
    Loads saved documents into LangChain Document objects using
    file-specific document loaders. Also adapts FastAPI uploaded
    files to the interface expected by file_io.py.

Workflow:
    Saved File Paths
        -> Identify File Extension
        -> Select Appropriate Document Loader
        -> Load Document Content and Metadata
        -> Create LangChain Document Objects
        -> Return Documents to data_ingestion.py

Main Components:

    load_documents():
        Identifies each file type and selects the appropriate
        LangChain loader to convert saved files into Document objects.

    FastAPIFileAdapter:
        Adapts FastAPI UploadFile objects by exposing the filename
        through .name and file content through .getbuffer().

Function Reference:

    load_documents(paths):
        Iterates through saved file paths, selects the appropriate
        loader, loads document content and metadata, and returns
        a combined list of LangChain Document objects.
        Supported formats: PDF, DOCX, and TXT.

    FastAPIFileAdapter.__init__(upload_file):
        Initializes the adapter using a FastAPI UploadFile object
        and exposes its filename through the .name attribute.

    FastAPIFileAdapter.getbuffer():
        Resets the uploaded file pointer and returns its content
        as bytes for processing by file_io.py.

Document Loaders:

    PDF:
        PyPDFLoader

    DOCX:
        Docx2txtLoader

    TXT:
        TextLoader with UTF-8 encoding

Error Handling:
    Logs document-loading errors and raises DocumentPortalException.
    Unsupported file extensions are skipped with a warning.

Dependencies:
    - FastAPI UploadFile
    - LangChain Document
    - PyPDFLoader
    - Docx2txtLoader
    - TextLoader
    - Custom Logger
    - DocumentPortalException

Pipeline Position:
    This module belongs to the Document Loading stage of Data Ingestion.
    It receives saved file paths from file_io.py and returns LangChain
    Document objects to data_ingestion.py for chunking, embedding,
    and FAISS indexing.

Important Notes:
    - Files must be saved before they are loaded.
    - Document metadata is retained for downstream processing.
    - Only PDF, DOCX, and TXT are currently loaded.
    - Other extensions are skipped rather than loaded.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from fastapi import UploadFile
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader

from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.exception.custom_exception import DocumentPortalException


def load_documents(paths: Iterable[Path]) -> List[Document]:
    """Load saved PDF, DOCX, and TXT files into LangChain Document objects."""
    docs: List[Document] = []

    try:
        for path in paths:
            ext = path.suffix.lower()

            if ext == ".pdf":
                loader = PyPDFLoader(str(path))
            elif ext == ".docx":
                loader = Docx2txtLoader(str(path))
            elif ext == ".txt":
                loader = TextLoader(str(path), encoding="utf-8")
            else:
                log.warning("Unsupported extension skipped", path=str(path))
                continue

            docs.extend(loader.load())

        log.info("Documents loaded", count=len(docs))
        return docs

    except Exception as e:
        log.error("Failed loading documents", error=str(e))
        raise DocumentPortalException("Error loading documents", e) from e


class FastAPIFileAdapter:
    """Adapt FastAPI UploadFile to the interface expected by file_io.py."""

    def __init__(self, upload_file: UploadFile):
        """Initialize the adapter and expose the uploaded filename."""
        self._file = upload_file
        self.name = upload_file.filename or "file"

    def getbuffer(self) -> bytes:
        """Reset the file pointer and return uploaded content as bytes."""
        self._file.file.seek(0)
        return self._file.file.read()

# =============================================================================
# DOCUMENT LOADING WORKFLOW
# =============================================================================
#
# 1. data_ingestion.py calls save_uploaded_files() from file_io.py.
# 2. file_io.py saves uploaded files and returns their file paths.
# 3. ChatIngestor calls load_documents(paths) from this module.
# 4. load_documents() checks each file extension:
#       .pdf  -> PyPDFLoader
#       .docx -> Docx2txtLoader
#       .txt  -> TextLoader (UTF-8)
# 5. Each loader converts the file content and metadata into LangChain
#    Document objects.
# 6. All loaded documents are collected into one list and returned.
# 7. data_ingestion.py receives the documents and continues with:
#       Document Chunking
#           -> Embedding Generation
#           -> FAISS Index Creation / Update
#           -> Retriever Creation
#
# FastAPI upload path:
#       FastAPI UploadFile
#           -> FastAPIFileAdapter
#           -> .name and .getbuffer()
#           -> file_io.py
#
# =============================================================================
