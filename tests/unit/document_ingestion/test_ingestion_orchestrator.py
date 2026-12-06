
"""
MODULE: test_ingestion_orchestrator.py

PURPOSE:
    Test session creation, directory management, document ingestion,
    FAISS integration, retriever configuration, and error handling.

FUNCTION DEFINITIONS:
    mock_model_loader(): Provides a mocked ModelLoader.
    test_generate_session_id(): Tests unique session ID generation.
    test_chat_ingestor_initialization(): Tests session directory creation.
    test_shared_directory_initialization(): Tests non-session directories.
    test_resolve_dir(): Tests session-specific directory resolution.
    test_split_delegates_to_chunker(): Tests chunker delegation.
    test_build_retriever_new_index(): Tests new FAISS index workflow.
    test_build_retriever_existing_index(): Tests existing FAISS workflow.
    test_similarity_retriever_configuration(): Tests similarity parameters.
    test_invalid_search_type(): Tests invalid search type handling.
    test_no_files_saved(): Tests empty saved-file handling.
    test_no_documents_loaded(): Tests empty document handling.
    test_no_chunks_generated(): Tests empty chunk handling.
    test_built_retriver_alias(): Tests backward-compatible method.
    test_initialization_error(): Tests initialization exception handling.

NOTES:
    - ModelLoader, file operations, chunking, and FAISS are mocked.
    - No API calls, embeddings, or actual vector indexing are performed.
    - Temporary directories isolate filesystem operations.
"""

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.documents import Document

import multi_doc_chat.src.document_ingestion.ingestion_orchestrator as ingestion
from multi_doc_chat.src.document_ingestion.ingestion_orchestrator import (
    ChatIngestor,
    generate_session_id,
)
from multi_doc_chat.exception.custom_exception import DocumentPortalException


# ============================================================
# FIXTURE
# ============================================================

@pytest.fixture
def mock_model_loader():
    """Provide a mocked ModelLoader to avoid loading real models."""

    # 1. Create a mock ModelLoader.
    return MagicMock()


# ============================================================
# SESSION AND INITIALIZATION TESTS
# ============================================================

# TEST 1: Generate a session ID.
# Objective: Verify the ID format and uniqueness.

def test_generate_session_id():
    """Verify that generated session IDs are unique and correctly formatted."""

    # 1. Generate two session IDs.
    first_id = generate_session_id()
    second_id = generate_session_id()

    # 2. Verify the expected format.
    assert first_id.startswith("session_")
    assert len(first_id.split("_")[-1]) == 8

    # 3. Verify uniqueness.
    assert first_id != second_id


# TEST 2: Initialize ChatIngestor with session directories.
# Objective: Verify directory creation and session assignment.

def test_chat_ingestor_initialization(tmp_path, mock_model_loader):
    """Verify that session-specific ingestion directories are created."""

    # 1. Define temporary base directories.
    temp_base = tmp_path / "data"
    faiss_base = tmp_path / "faiss_index"

    # 2. Mock ModelLoader.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):

        # 3. Initialize ChatIngestor with a fixed session ID.
        ingestor = ChatIngestor(
            temp_base=temp_base,
            faiss_base=faiss_base,
            session_id="test_session",
        )

    # 4. Verify session configuration.
    assert ingestor.session_id == "test_session"
    assert ingestor.use_session is True

    # 5. Verify directories.
    assert ingestor.temp_dir == temp_base / "test_session"
    assert ingestor.faiss_dir == faiss_base / "test_session"
    assert ingestor.temp_dir.exists()
    assert ingestor.faiss_dir.exists()


# TEST 3: Initialize shared directories.
# Objective: Verify session directories are disabled.

def test_shared_directory_initialization(tmp_path, mock_model_loader):
    """Verify that base directories are used without session folders."""

    # 1. Define temporary directories.
    temp_base = tmp_path / "data"
    faiss_base = tmp_path / "faiss_index"

    # 2. Mock ModelLoader and initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=temp_base,
            faiss_base=faiss_base,
            use_session_dirs=False,
        )

    # 3. Verify shared directory configuration.
    assert ingestor.use_session is False
    assert ingestor.temp_dir == temp_base
    assert ingestor.faiss_dir == faiss_base


# TEST 4: Resolve a session-specific directory.
# Objective: Check _resolve_dir() behavior.

def test_resolve_dir(tmp_path, mock_model_loader):
    """Verify that _resolve_dir creates a session directory."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
            session_id="session_123",
        )

    # 2. Resolve another base directory.
    result = ingestor._resolve_dir(tmp_path / "other")

    # 3. Verify the session directory.
    assert result == tmp_path / "other" / "session_123"
    assert result.exists()


# ============================================================
# CHUNKING DELEGATION TEST
# ============================================================

# TEST 5: Delegate document splitting.
# Objective: Verify that _split() calls split_documents().

def test_split_delegates_to_chunker(tmp_path, mock_model_loader):
    """Verify that _split delegates to the document chunker."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Prepare documents and expected chunks.
    docs = [Document(page_content="Sample content")]
    expected_chunks = [Document(page_content="Sample chunk")]

    # 3. Mock the imported chunking function.
    with patch.object(ingestion, "split_documents", return_value=expected_chunks) as mock_split:
        result = ingestor._split(docs, chunk_size=500, chunk_overlap=100)

    # 4. Verify delegation and output.
    mock_split.assert_called_once_with(docs, chunk_size=500, chunk_overlap=100)
    assert result == expected_chunks


# ============================================================
# RETRIEVER BUILDING TESTS
# ============================================================

# TEST 6: Build a retriever with a new FAISS index.
# Objective: Verify the complete new-index ingestion path.

def test_build_retriever_new_index(tmp_path, mock_model_loader):
    """Verify ingestion and retriever creation for a new FAISS index."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Prepare uploaded paths, documents, and chunks.
    paths = [tmp_path / "sample.txt"]
    docs = [Document(page_content="Sample document", metadata={"source": "sample.txt"})]
    chunks = [Document(page_content="Sample chunk", metadata={"source": "sample.txt"})]

    # 3. Prepare a mocked FAISS manager and vector store.
    vector_store = MagicMock()
    retriever = MagicMock()
    vector_store.as_retriever.return_value = retriever

    mock_faiss = MagicMock()
    mock_faiss._exists.return_value = False
    mock_faiss.load_or_create.return_value = vector_store

    # 4. Mock ingestion dependencies.
    with (
        patch.object(ingestion, "save_uploaded_files", return_value=paths) as mock_save,
        patch.object(ingestion, "load_documents", return_value=docs) as mock_load,
        patch.object(ingestion, "split_documents", return_value=chunks),
        patch.object(ingestion, "FaissManager", return_value=mock_faiss),
    ):
        # 5. Build the retriever.
        result = ingestor.build_retriever(["uploaded_file"])

    # 6. Verify ingestion steps.
    mock_save.assert_called_once()
    mock_load.assert_called_once_with(paths)

    # 7. Verify new index creation and metadata registration.
    mock_faiss.load_or_create.assert_called_once_with(
        texts=["Sample chunk"],
        metadatas=[{"source": "sample.txt"}],
    )
    mock_faiss.register_existing_documents.assert_called_once_with(chunks)

    # 8. Verify default MMR retriever configuration.
    vector_store.as_retriever.assert_called_once_with(
        search_type="mmr",
        search_kwargs={"k": 5, "fetch_k": 20, "lambda_mult": 0.5},
    )
    assert result is retriever


# TEST 7: Build a retriever with an existing FAISS index.
# Objective: Verify loading and adding chunks to an existing index.

def test_build_retriever_existing_index(tmp_path, mock_model_loader):
    """Verify that new chunks are added to an existing FAISS index."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Prepare sample documents and chunks.
    paths = [tmp_path / "sample.txt"]
    docs = [Document(page_content="Existing document")]
    chunks = [Document(page_content="New chunk")]

    # 3. Prepare the mocked FAISS manager.
    vector_store = MagicMock()
    retriever = MagicMock()
    vector_store.as_retriever.return_value = retriever

    mock_faiss = MagicMock()
    mock_faiss._exists.return_value = True
    mock_faiss.load_or_create.return_value = vector_store
    mock_faiss.add_documents.return_value = 1

    # 4. Mock ingestion dependencies.
    with (
        patch.object(ingestion, "save_uploaded_files", return_value=paths),
        patch.object(ingestion, "load_documents", return_value=docs),
        patch.object(ingestion, "split_documents", return_value=chunks),
        patch.object(ingestion, "FaissManager", return_value=mock_faiss),
    ):
        # 5. Build the retriever.
        result = ingestor.build_retriever(["uploaded_file"])

    # 6. Verify existing index loading and chunk addition.
    mock_faiss.load_or_create.assert_called_once_with()
    mock_faiss.add_documents.assert_called_once_with(chunks)

    # 7. Verify retriever output.
    assert result is retriever


# TEST 8: Configure similarity search.
# Objective: Verify similarity search uses only k.

def test_similarity_retriever_configuration(tmp_path, mock_model_loader):
    """Verify that similarity search receives the correct search parameters."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Prepare mocked ingestion results.
    vector_store = MagicMock()
    vector_store.as_retriever.return_value = MagicMock()
    mock_faiss = MagicMock()
    mock_faiss._exists.return_value = False
    mock_faiss.load_or_create.return_value = vector_store

    # 3. Mock the ingestion pipeline.
    with (
        patch.object(ingestion, "save_uploaded_files", return_value=["sample.txt"]),
        patch.object(ingestion, "load_documents", return_value=[Document(page_content="Text")]),
        patch.object(ingestion, "split_documents", return_value=[Document(page_content="Chunk")]),
        patch.object(ingestion, "FaissManager", return_value=mock_faiss),
    ):
        # 4. Request similarity search with a custom k.
        ingestor.build_retriever(["uploaded_file"], search_type="similarity", k=8)

    # 5. Verify similarity search parameters.
    vector_store.as_retriever.assert_called_once_with(
        search_type="similarity",
        search_kwargs={"k": 8},
    )


# ============================================================
# INPUT VALIDATION AND ERROR HANDLING TESTS
# ============================================================

# TEST 9: Reject invalid search type.
# Objective: Verify unsupported search modes are rejected.

def test_invalid_search_type(tmp_path, mock_model_loader):
    """Verify that invalid search types raise DocumentPortalException."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Pass an unsupported search type.
    # 3. Verify the error is wrapped.
    with pytest.raises(DocumentPortalException, match="Failed to build retriever"):
        ingestor.build_retriever(["file"], search_type="invalid")


# TEST 10: Handle no saved files.
# Objective: Verify empty file-saving results are rejected.

def test_no_files_saved(tmp_path, mock_model_loader):
    """Verify that ingestion fails when no files are saved."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Mock file saving to return an empty list.
    with patch.object(ingestion, "save_uploaded_files", return_value=[]):

        # 3. Verify the wrapped error.
        with pytest.raises(DocumentPortalException, match="Failed to build retriever"):
            ingestor.build_retriever(["file"])


# TEST 11: Handle no loaded documents.
# Objective: Verify empty document-loading results are rejected.

def test_no_documents_loaded(tmp_path, mock_model_loader):
    """Verify that ingestion fails when no documents are loaded."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Mock successful saving but empty document loading.
    with (
        patch.object(ingestion, "save_uploaded_files", return_value=["sample.txt"]),
        patch.object(ingestion, "load_documents", return_value=[]),
    ):
        # 3. Verify the wrapped error.
        with pytest.raises(DocumentPortalException, match="Failed to build retriever"):
            ingestor.build_retriever(["file"])


# TEST 12: Handle empty chunks.
# Objective: Verify empty chunking results are rejected.

def test_no_chunks_generated(tmp_path, mock_model_loader):
    """Verify that ingestion fails when chunking returns no chunks."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Mock saving, loading, and chunking.
    with (
        patch.object(ingestion, "save_uploaded_files", return_value=["sample.txt"]),
        patch.object(ingestion, "load_documents", return_value=[Document(page_content="Text")]),
        patch.object(ingestion, "split_documents", return_value=[]),
    ):
        # 3. Verify the wrapped error.
        with pytest.raises(DocumentPortalException, match="Failed to build retriever"):
            ingestor.build_retriever(["file"])


# TEST 13: Verify backward-compatible method.
# Objective: Check that built_retriver delegates to build_retriever.

def test_built_retriver_alias(tmp_path, mock_model_loader):
    """Verify that the legacy method delegates to build_retriever."""

    # 1. Initialize the ingestor.
    with patch.object(ingestion, "ModelLoader", return_value=mock_model_loader):
        ingestor = ChatIngestor(
            temp_base=tmp_path / "data",
            faiss_base=tmp_path / "faiss",
        )

    # 2. Mock the current retriever-building method.
    expected_retriever = MagicMock()
    with patch.object(
        ingestor,
        "build_retriever",
        return_value=expected_retriever,
    ) as mock_build:

        # 3. Call the legacy method.
        result = ingestor.built_retriver(["file"], k=3)

    # 4. Verify delegation and returned value.
    mock_build.assert_called_once_with(["file"], k=3)
    assert result is expected_retriever


# TEST 14: Handle initialization errors.
# Objective: Verify initialization failures are wrapped.

def test_initialization_error(tmp_path):
    """Verify that ModelLoader initialization errors are wrapped."""

    # 1. Mock ModelLoader to simulate initialization failure.
    with patch.object(
        ingestion,
        "ModelLoader",
        side_effect=RuntimeError("Model initialization failed"),
    ):
        # 2. Verify the custom exception.
        with pytest.raises(DocumentPortalException, match="Initialization error in ChatIngestor"):
            ChatIngestor(
                temp_base=tmp_path / "data",
                faiss_base=tmp_path / "faiss",
            )


# ============================================================
# WORKFLOW
# ============================================================
#
# 1. generate_session_id() creates a unique session identifier.
# 2. ChatIngestor.__init__() initializes ModelLoader and directories.
# 3. _resolve_dir() creates session-specific or shared directories.
# 4. build_retriever() validates the search type.
# 5. save_uploaded_files() saves uploaded files.
# 6. load_documents() loads the saved documents.
# 7. _split() delegates to split_documents().
# 8. FaissManager loads an existing index or creates a new one.
# 9. New chunks are registered or added to FAISS.
# 10. The vector store creates a similarity or MMR retriever.
# 11. The retriever is returned to the RAG pipeline.
# 12. built_retriver() maintains compatibility with the old method name.
#
# ============================================================
# FLOWCHART
# ============================================================
#
# Uploaded Files
#       |
#       v
#  ChatIngestor
#       |
#       v
# Save Uploaded Files
#       |
#       v
# Load Documents
#       |
#       v
# Split into Chunks
#       |
#       v
#   FaissManager
#       |
#       v
# Check Existing Index
#       |
#    +--+--+
#    |     |
# Existing New
#    |     |
#    v     v
# Load   Create
# Index  Index
#    |     |
#    v     v
# Add New Register
# Chunks  Chunks
#    |     |
#    +--+--+
#       |
#       v
#  Vector Store
#       |
#       v
# Configure Retriever
#       |
#       v
#  Return Retriever
#
# ============================================================
