
"""
MODULE: test_faiss_index_manager.py

PURPOSE:
    Test FAISS initialization, index creation/loading, fingerprint generation,
    metadata management, and duplicate document prevention.

FUNCTION DEFINITIONS:
    mock_model_loader(): Provides a mocked ModelLoader.
    test_faiss_manager_initialization(): Tests manager initialization.
    test_exists_returns_true(): Tests existing index detection.
    test_exists_returns_false(): Tests missing index detection.
    test_fingerprint_generation(): Tests SHA-256 fingerprint generation.
    test_register_existing_documents(): Tests metadata registration.
    test_add_documents_before_loading(): Tests required initialization.
    test_add_new_documents(): Tests adding unique chunks.
    test_skip_duplicate_documents(): Tests duplicate prevention.
    test_load_existing_index(): Tests loading an existing index.
    test_create_new_index(): Tests new FAISS index creation.
    test_create_index_without_data(): Tests missing creation data.
    test_corrupted_metadata_starts_fresh(): Tests invalid metadata recovery.

NOTES:
    - FAISS operations are mocked to avoid actual vector indexing.
    - ModelLoader is mocked to avoid loading embedding models.
    - Temporary directories isolate filesystem operations.
"""

import hashlib
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.documents import Document

from multi_doc_chat.src.document_ingestion.step_02_faiss_index_manager import (
    FaissManager,
)
from multi_doc_chat.exception.custom_exception import DocumentPortalException


# ============================================================
# FIXTURE
# ============================================================

@pytest.fixture
def mock_model_loader():
    """Provide a mocked ModelLoader with a mock embedding model."""

    # 1. Create a mock model loader.
    loader = MagicMock()

    # 2. Configure the embedding model returned by the loader.
    loader.load_embeddings.return_value = MagicMock(name="mock_embeddings")

    # 3. Return the mock loader.
    return loader


# ============================================================
# INITIALIZATION AND INDEX CHECK TESTS
# ============================================================

# TEST 1: Verify FaissManager initialization.
# Objective: Check directory creation and embedding initialization.

def test_faiss_manager_initialization(tmp_path, mock_model_loader):
    """Verify that the manager initializes its directory and embeddings."""

    # 1. Define a new index directory.
    index_dir = tmp_path / "faiss_index"

    # 2. Initialize FaissManager.
    manager = FaissManager(index_dir, mock_model_loader)

    # 3. Verify directory and metadata path.
    assert index_dir.exists()
    assert manager.meta_path == index_dir / "ingested_meta.json"
    assert manager._meta == {"rows": {}}

    # 4. Verify embedding initialization.
    mock_model_loader.load_embeddings.assert_called_once()
    assert manager.emb is mock_model_loader.load_embeddings.return_value
    assert manager.vs is None


# TEST 2: Verify existing FAISS index detection.
# Objective: Check that both index files are required.

def test_exists_returns_true(tmp_path, mock_model_loader):
    """Verify that an index is detected when both files exist."""

    # 1. Initialize the manager.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 2. Create both required index files.
    (tmp_path / "index.faiss").touch()
    (tmp_path / "index.pkl").touch()

    # 3. Verify index detection.
    assert manager._exists() is True


# TEST 3: Verify missing FAISS index detection.
# Objective: Check that missing index files return False.

def test_exists_returns_false(tmp_path, mock_model_loader):
    """Verify that missing index files are not treated as an index."""

    # 1. Initialize the manager without index files.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 2. Verify that no index exists.
    assert manager._exists() is False

    # 3. Create only one required file.
    (tmp_path / "index.faiss").touch()

    # 4. Verify that both files are still required.
    assert manager._exists() is False


# ============================================================
# FINGERPRINT AND METADATA TESTS
# ============================================================

# TEST 4: Verify fingerprint generation.
# Objective: Check source, location, and SHA-256 content hash.

def test_fingerprint_generation():
    """Verify that fingerprints include normalized source and content hash."""

    # 1. Prepare document text and metadata.
    text = "Sample document content"
    metadata = {"source": "report_abcdef.pdf", "page": 2}

    # 2. Generate the expected SHA-256 hash.
    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

    # 3. Generate the fingerprint.
    result = FaissManager._fingerprint(text, metadata)

    # 4. Verify the fingerprint structure.
    assert result == f"report::2::{content_hash}"


# TEST 5: Register existing document fingerprints.
# Objective: Check metadata registration and JSON saving.

def test_register_existing_documents(tmp_path, mock_model_loader):
    """Verify that existing document fingerprints are saved."""

    # 1. Initialize the manager.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 2. Prepare documents with metadata.
    docs = [
        Document(page_content="First document", metadata={"source": "a.pdf", "page": 1}),
        Document(page_content="Second document", metadata={"source": "b.pdf", "page": 2}),
    ]

    # 3. Register document fingerprints.
    manager.register_existing_documents(docs)

    # 4. Verify registered fingerprints.
    assert len(manager._meta["rows"]) == 2

    # 5. Verify metadata was saved to JSON.
    saved_meta = json.loads(manager.meta_path.read_text(encoding="utf-8"))
    assert saved_meta == manager._meta


# TEST 6: Verify duplicate prevention before index loading.
# Objective: Check that add_documents requires load_or_create first.

def test_add_documents_before_loading(tmp_path, mock_model_loader):
    """Verify that documents cannot be added before loading an index."""

    # 1. Initialize the manager.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 2. Prepare a document.
    docs = [Document(page_content="Sample content")]

    # 3. Verify the required initialization error.
    with pytest.raises(RuntimeError, match="Call load_or_create"):
        manager.add_documents(docs)


# TEST 7: Verify addition of new documents.
# Objective: Check FAISS updates and metadata persistence.

def test_add_new_documents(tmp_path, mock_model_loader):
    """Verify that unique documents are added and saved."""

    # 1. Initialize the manager and mock its FAISS store.
    manager = FaissManager(tmp_path, mock_model_loader)
    manager.vs = MagicMock()

    # 2. Prepare new documents.
    docs = [
        Document(page_content="New document", metadata={"source": "new.pdf", "page": 1}),
        Document(page_content="Another document", metadata={"source": "new.pdf", "page": 2}),
    ]

    # 3. Add the documents.
    added_count = manager.add_documents(docs)

    # 4. Verify both documents were added.
    assert added_count == 2
    manager.vs.add_documents.assert_called_once_with(docs)
    manager.vs.save_local.assert_called_once_with(str(tmp_path))

    # 5. Verify fingerprints were saved.
    saved_meta = json.loads(manager.meta_path.read_text(encoding="utf-8"))
    assert len(saved_meta["rows"]) == 2


# TEST 8: Verify duplicate documents are skipped.
# Objective: Check that repeated fingerprints are added only once.

def test_skip_duplicate_documents(tmp_path, mock_model_loader):
    """Verify that duplicate chunks are not added to FAISS."""

    # 1. Initialize the manager and mock its FAISS store.
    manager = FaissManager(tmp_path, mock_model_loader)
    manager.vs = MagicMock()

    # 2. Prepare duplicate documents.
    doc = Document(page_content="Same content", metadata={"source": "a.pdf", "page": 1})
    docs = [doc, doc]

    # 3. Add the documents.
    added_count = manager.add_documents(docs)

    # 4. Verify only one document was added.
    assert added_count == 1
    manager.vs.add_documents.assert_called_once_with([doc])

    # 5. Verify the index and metadata were saved once.
    manager.vs.save_local.assert_called_once_with(str(tmp_path))
    assert len(manager._meta["rows"]) == 1


# ============================================================
# INDEX LOADING AND CREATION TESTS
# ============================================================

# TEST 9: Load an existing FAISS index.
# Objective: Check FAISS.load_local() behavior.

def test_load_existing_index(tmp_path, mock_model_loader):
    """Verify that an existing index is loaded from disk."""

    # 1. Initialize the manager.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 2. Create the files required for existing-index detection.
    (tmp_path / "index.faiss").touch()
    (tmp_path / "index.pkl").touch()

    # 3. Prepare a mock FAISS vector store.
    mock_vector_store = MagicMock()

    # 4. Mock FAISS.load_local().
    with patch(
        "multi_doc_chat.src.document_ingestion.step_02_faiss_index_manager.FAISS"
    ) as mock_faiss:
        mock_faiss.load_local.return_value = mock_vector_store

        # 5. Load the existing index.
        result = manager.load_or_create()

    # 6. Verify loading arguments and returned store.
    mock_faiss.load_local.assert_called_once_with(
        str(tmp_path),
        embeddings=manager.emb,
        allow_dangerous_deserialization=True,
    )
    assert result is mock_vector_store
    assert manager.vs is mock_vector_store


# TEST 10: Create a new FAISS index.
# Objective: Check FAISS.from_texts() and local saving.

def test_create_new_index(tmp_path, mock_model_loader):
    """Verify that a new FAISS index is created and saved."""

    # 1. Initialize the manager.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 2. Prepare text and metadata.
    texts = ["First document", "Second document"]
    metadatas = [{"source": "a.pdf"}, {"source": "b.pdf"}]

    # 3. Prepare a mock vector store.
    mock_vector_store = MagicMock()

    # 4. Mock FAISS.from_texts().
    with patch(
        "multi_doc_chat.src.document_ingestion.step_02_faiss_index_manager.FAISS"
    ) as mock_faiss:
        mock_faiss.from_texts.return_value = mock_vector_store

        # 5. Create the index.
        result = manager.load_or_create(texts, metadatas)

    # 6. Verify index creation arguments.
    mock_faiss.from_texts.assert_called_once_with(
        texts=texts,
        embedding=manager.emb,
        metadatas=metadatas,
    )

    # 7. Verify the index was saved.
    mock_vector_store.save_local.assert_called_once_with(str(tmp_path))
    assert result is mock_vector_store
    assert manager.vs is mock_vector_store


# TEST 11: Handle missing data for index creation.
# Objective: Check that an empty index cannot be created.

def test_create_index_without_data(tmp_path, mock_model_loader):
    """Verify that missing index and text data raise an exception."""

    # 1. Initialize the manager without existing index files.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 2. Attempt index creation without text data.
    with pytest.raises(
        DocumentPortalException,
        match="No existing FAISS index and no data to create one",
    ):
        manager.load_or_create()


# TEST 12: Recover from corrupted metadata.
# Objective: Check fallback to fresh metadata when JSON is invalid.

def test_corrupted_metadata_starts_fresh(tmp_path, mock_model_loader):
    """Verify that invalid metadata JSON does not stop initialization."""

    # 1. Create the index directory.
    tmp_path.mkdir(exist_ok=True)

    # 2. Write invalid JSON metadata.
    meta_path = tmp_path / "ingested_meta.json"
    meta_path.write_text("{invalid-json", encoding="utf-8")

    # 3. Initialize the manager.
    manager = FaissManager(tmp_path, mock_model_loader)

    # 4. Verify fresh metadata is used.
    assert manager._meta == {"rows": {}}
    assert manager.meta_path == meta_path


# ============================================================
# WORKFLOW
# ============================================================
#
# 1. FaissManager initializes the index directory.
# 2. ModelLoader.load_embeddings() provides the embedding model.
# 3. _exists() checks for index.faiss and index.pkl.
# 4. load_or_create() loads an existing index or creates a new one.
# 5. _fingerprint() generates unique chunk fingerprints.
# 6. register_existing_documents() saves initial fingerprints.
# 7. add_documents() skips duplicates and adds new chunks.
# 8. _save_meta() persists fingerprints in ingested_meta.json.
# 9. The FAISS vector store is returned to ingestion_orchestrator.py.
#
# ============================================================
# FLOWCHART
# ============================================================
#
# Document Chunks
#       |
#       v
#   FaissManager
#       |
#       v
# Load Embeddings
#       |
#       v
#  Check Index
#       |
#    +--+--+
#    |     |
# Existing New
#    |     |
#    v     v
# Load   Create
# Index  Index
#    |     |
#    +--+--+
#       |
#       v
# Generate Fingerprints
#       |
#       v
# Check Duplicates
#       |
#    +--+--+
#    |     |
# Duplicate New
#    |     |
#    v     v
#   Skip   Add
#    |     |
#    +--+--+
#       |
#       v
# Save Index and Metadata
#       |
#       v
# Return FAISS Vector Store
#
# ============================================================
