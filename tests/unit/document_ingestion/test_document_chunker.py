
"""
MODULE: test_document_chunker.py

PURPOSE:
    Test document splitting, chunk configuration, metadata preservation,
    empty input handling, and logging.

FUNCTION DEFINITIONS:
    test_split_documents_with_default_settings(): Tests default chunk settings.
    test_split_documents_with_custom_settings(): Tests custom chunk settings.
    test_split_documents_preserves_metadata(): Tests metadata preservation.
    test_split_documents_with_empty_input(): Tests empty document input.
    test_split_documents_logs_chunk_details(): Tests logging information.

NOTES:
    - Uses LangChain Document objects.
    - Mocks the splitter where constructor behavior is tested.
    - No embeddings or FAISS operations are performed.
"""

from unittest.mock import MagicMock, patch

from langchain_core.documents import Document

from multi_doc_chat.src.document_ingestion.step_01_document_chunker import (
    split_documents,
)


# ============================================================
# DOCUMENT CHUNKING TESTS
# ============================================================

# TEST 1: Verify default chunk settings.
# Objective: Check default chunk size and overlap.

def test_split_documents_with_default_settings():
    """Verify splitting uses chunk_size=1000 and overlap=200."""

    # 1. Prepare sample documents.
    docs = [Document(page_content="Sample document content")]

    # 2. Prepare mock chunks.
    expected_chunks = [Document(page_content="Sample chunk")]

    # 3. Mock the text splitter.
    with patch(
        "multi_doc_chat.src.document_ingestion.step_01_document_chunker.RecursiveCharacterTextSplitter"
    ) as mock_splitter:
        mock_splitter.return_value.split_documents.return_value = expected_chunks

        # 4. Call the function using default settings.
        result = split_documents(docs)

    # 5. Verify default configuration and returned chunks.
    mock_splitter.assert_called_once_with(chunk_size=1000, chunk_overlap=200)
    mock_splitter.return_value.split_documents.assert_called_once_with(docs)
    assert result == expected_chunks


# TEST 2: Verify custom chunk settings.
# Objective: Check that custom values reach the splitter.

def test_split_documents_with_custom_settings():
    """Verify custom chunk size and overlap are applied."""

    # 1. Prepare sample documents.
    docs = [Document(page_content="Custom chunking test")]

    # 2. Prepare mock chunks.
    expected_chunks = [Document(page_content="Custom chunk")]

    # 3. Mock the text splitter.
    with patch(
        "multi_doc_chat.src.document_ingestion.step_01_document_chunker.RecursiveCharacterTextSplitter"
    ) as mock_splitter:
        mock_splitter.return_value.split_documents.return_value = expected_chunks

        # 4. Call the function with custom settings.
        result = split_documents(docs, chunk_size=500, chunk_overlap=100)

    # 5. Verify custom configuration and output.
    mock_splitter.assert_called_once_with(chunk_size=500, chunk_overlap=100)
    assert result == expected_chunks


# TEST 3: Verify metadata preservation.
# Objective: Check that original document metadata reaches the chunks.

def test_split_documents_preserves_metadata():
    """Verify that generated chunks retain source document metadata."""

    # 1. Create a document with metadata.
    docs = [
        Document(
            page_content="A " * 1500,
            metadata={"source": "sample.pdf", "page": 1},
        )
    ]

    # 2. Split the document using real LangChain splitting.
    chunks = split_documents(docs, chunk_size=500, chunk_overlap=100)

    # 3. Verify multiple chunks are generated.
    assert len(chunks) > 1

    # 4. Verify metadata is preserved in every chunk.
    for chunk in chunks:
        assert chunk.metadata["source"] == "sample.pdf"
        assert chunk.metadata["page"] == 1


# TEST 4: Verify empty input.
# Objective: Check that empty input produces no chunks.

def test_split_documents_with_empty_input():
    """Verify that an empty document list returns an empty list."""

    # 1. Pass an empty document list.
    result = split_documents([])

    # 2. Verify the returned result.
    assert result == []


# TEST 5: Verify logging.
# Objective: Check that chunk details are logged.

def test_split_documents_logs_chunk_details():
    """Verify that chunk count and configuration are logged."""

    # 1. Prepare sample documents and expected chunks.
    docs = [Document(page_content="Sample content")]
    expected_chunks = [
        Document(page_content="Chunk one"),
        Document(page_content="Chunk two"),
    ]

    # 2. Mock the splitter and logger.
    with (
        patch(
            "multi_doc_chat.src.document_ingestion.step_01_document_chunker.RecursiveCharacterTextSplitter"
        ) as mock_splitter,
        patch(
            "multi_doc_chat.src.document_ingestion.step_01_document_chunker.log.info"
        ) as mock_log,
    ):
        mock_splitter.return_value.split_documents.return_value = expected_chunks

        # 3. Execute document splitting.
        result = split_documents(docs, chunk_size=500, chunk_overlap=100)

    # 4. Verify returned chunks.
    assert result == expected_chunks

    # 5. Verify structured logging details.
    mock_log.assert_called_once_with(
        "Documents split",
        chunks=2,
        chunk_size=500,
        overlap=100,
    )


# ============================================================
# WORKFLOW
# ============================================================
#
# 1. Prepare LangChain Document objects.
# 2. Call split_documents() from the document chunker.
# 3. RecursiveCharacterTextSplitter divides documents into chunks.
# 4. Original metadata is preserved.
# 5. Chunk details are logged.
# 6. Generated chunks are returned to ingestion_orchestrator.py.
#
# ============================================================
# FLOWCHART
# ============================================================
#
# LangChain Documents
#         |
#         v
#   split_documents()
#         |
#         v
# RecursiveCharacterTextSplitter
#         |
#         v
#    Document Chunks
#         |
#         v
#  Preserve Metadata
#         |
#         v
#     Log Details
#         |
#         v
#    Return Chunks
#         |
#         v
# ingestion_orchestrator.py
#
# ============================================================
