
"""
===============================================================================
Module: step_01_document_chunker.py

Purpose:
    Splits loaded documents into smaller, overlapping text chunks for
    efficient embedding generation and document retrieval.

Main Function:
    split_documents():
        Uses RecursiveCharacterTextSplitter to divide LangChain documents
        into smaller chunks while preserving their metadata.

Dependencies:
    - typing.List
    - langchain_core.documents.Document
    - langchain_text_splitters.RecursiveCharacterTextSplitter
    - logger.GLOBAL_LOGGER

Pipeline Position:
    Document Ingestion stage.

    Receives loaded documents through:
        utils/document_ops.py -> load_documents()

    Called by:
        ingestion_orchestrator.py -> ChatIngestor._split()

    Returns chunks to:
        ingestion_orchestrator.py -> built_retriver()

    The orchestrator passes chunks to:
        step_02_faiss_index_manager.py -> FaissManager

Important Notes:
    - Default chunk size: 1000 characters.
    - Default chunk overlap: 200 characters.
    - Original document metadata is preserved.
    - This module only performs document splitting.
    - Embedding generation and FAISS indexing happen separately.

===============================================================================
"""

from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from multi_doc_chat.logger import GLOBAL_LOGGER as log


def split_documents(docs: List[Document], chunk_size: int = 1000,
                    chunk_overlap: int = 200) -> List[Document]:
    """Split loaded documents into smaller overlapping chunks."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )

    chunks = splitter.split_documents(docs)

    log.info("Documents split", chunks=len(chunks), chunk_size=chunk_size,
             overlap=chunk_overlap)

    return chunks


# =============================================================================
# DOCUMENT CHUNKING - WORKFLOW & FLOWCHART
# =============================================================================

# NUMBERED WORKFLOW:
#
# 1. User uploads PDF, DOCX, or TXT files.
#
# 2. ingestion_orchestrator.py receives the uploaded files through:
#       ChatIngestor.built_retriver()
#
# 3. The orchestrator calls:
#       utils/file_io.py -> save_uploaded_files()
#    to validate, sanitize, and save uploaded files in the session directory.
#
# 4. save_uploaded_files() returns a list of saved file paths.
#
# 5. The orchestrator calls:
#       utils/document_ops.py -> load_documents(paths)
#    to load saved files using PyPDFLoader, Docx2txtLoader, or TextLoader.
#
# 6. load_documents() returns LangChain Document objects with metadata.
#
# 7. The orchestrator calls:
#       ChatIngestor._split()
#    which delegates to this module:
#       step_01_document_chunker.py -> split_documents()
#
# 8. RecursiveCharacterTextSplitter divides documents into smaller,
#    overlapping chunks.
#
# 9. Original document metadata is preserved in the generated chunks.
#
# 10. The chunk count and splitting configuration are logged using:
#        logger/custom_logger.py -> GLOBAL_LOGGER
#
# 11. The generated chunks are returned to ingestion_orchestrator.py.
#
# 12. The orchestrator passes the chunks to:
#        step_02_faiss_index_manager.py -> FaissManager
#     for embedding generation and FAISS indexing.


# IMPORTANT NOTES:
#
# - file_io.py saves uploaded files; it does not load document content.
# - document_ops.py loads saved files into LangChain Document objects.
# - This module receives already-loaded Document objects.
# - split_documents() preserves original metadata.
# - Chunk overlap helps maintain context between consecutive chunks.
# - This module does not generate embeddings or manage FAISS indexes.


# ASCII FLOWCHART:
#
#                  User Uploads Files
#                         |
#                         v
#             ingestion_orchestrator.py
#                -> built_retriver()
#                         |
#                         v
#              utils/file_io.py
#                -> save_uploaded_files()
#                         |
#                         v
#                 Saved File Paths
#                         |
#                         v
#             utils/document_ops.py
#                -> load_documents()
#                         |
#                         v
#                LangChain Documents
#                         |
#                         v
#             ingestion_orchestrator.py
#                -> ChatIngestor._split()
#                         |
#                         v
#           step_01_document_chunker.py
#                -> split_documents()
#                         |
#                         v
#          RecursiveCharacterTextSplitter
#                         |
#                         v
#                  Document Chunks
#                         |
#                         v
#                 Preserve Metadata
#                         |
#                         v
#                   Return Chunks
#                         |
#                         v
#             ingestion_orchestrator.py
#                         |
#                         v
#       step_02_faiss_index_manager.py
#                -> FaissManager
#
# =============================================================================
