"""
MODULE: test_document_retriever.py

PURPOSE:
    Test FAISS retriever loading and search configuration.

FUNCTION / FIXTURE DEFINITIONS:
    mock_dependencies: Mocks ModelLoader and FAISS dependencies.
    test_load_faiss_retriever_similarity: Tests default similarity retrieval.
    test_load_faiss_retriever_custom_k: Tests candidate count calculation.
    test_load_faiss_retriever_custom_search_kwargs: Tests custom search settings.
    test_load_faiss_retriever_mmr: Tests MMR configuration.
    test_load_faiss_retriever_mmr_fetch_k: Tests MMR fetch_k adjustment.
    test_invalid_search_type: Tests unsupported search type.
    test_invalid_k: Tests invalid k.
    test_invalid_fetch_k: Tests invalid fetch_k.
    test_invalid_lambda_mult: Tests invalid lambda_mult.
    test_missing_index_directory: Tests missing FAISS directory.
    test_faiss_load_error: Tests FAISS loading errors.
    test_embedding_load_error: Tests embedding loading errors.
    test_retriever_creation_error: Tests retriever creation errors.

NOTES:
    - FAISS and ModelLoader are mocked.
    - No real embedding model or FAISS index is loaded.
"""

from unittest.mock import MagicMock

import pytest

from multi_doc_chat.src.document_chat import step_02_document_retriever as document_retriever
from multi_doc_chat.exception.custom_exception import DocumentPortalException


# =============================================================================
# FIXTURE
# =============================================================================

@pytest.fixture
def mock_dependencies(monkeypatch):
    """Mock ModelLoader and FAISS dependencies."""

    # 1. Create mock embeddings and retriever.
    embeddings = MagicMock(name="embeddings")
    retriever = MagicMock(name="retriever")
    vectorstore = MagicMock()
    vectorstore.as_retriever.return_value = retriever

    # 2. Mock ModelLoader.
    model_loader = MagicMock()
    model_loader.return_value.load_embeddings.return_value = embeddings
    monkeypatch.setattr(document_retriever, "ModelLoader", model_loader)

    # 3. Mock FAISS loading.
    faiss_load = MagicMock(return_value=vectorstore)
    monkeypatch.setattr(document_retriever.FAISS, "load_local", faiss_load)

    # 4. Return mocks for use in tests.
    return {
        "embeddings": embeddings,
        "retriever": retriever,
        "vectorstore": vectorstore,
        "model_loader": model_loader,
        "faiss_load": faiss_load
    }


# =============================================================================
# TEST 1: DEFAULT SIMILARITY RETRIEVAL
# =============================================================================

def test_load_faiss_retriever_similarity(tmp_path, mock_dependencies):
    """Verify that a FAISS retriever is created with default similarity settings."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Load the retriever using default parameters.
    retriever, embeddings = document_retriever.load_faiss_retriever(str(index_path))

    # 3. Verify the returned objects.
    assert retriever is mock_dependencies["retriever"]
    assert embeddings is mock_dependencies["embeddings"]

    # 4. Verify FAISS received the correct directory and embeddings.
    mock_dependencies["faiss_load"].assert_called_once_with(
        str(index_path), embeddings, index_name="index",
        allow_dangerous_deserialization=True
    )

    # 5. Verify default similarity configuration.
    mock_dependencies["vectorstore"].as_retriever.assert_called_once_with(
        search_type="similarity", search_kwargs={"k": 20}
    )


# =============================================================================
# TEST 2: CUSTOM K VALUE
# =============================================================================

def test_load_faiss_retriever_custom_k(tmp_path, mock_dependencies):
    """Verify that candidate_k is calculated using max(k * 4, 20)."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Load the retriever with k=6.
    document_retriever.load_faiss_retriever(str(index_path), k=6)

    # 3. Verify candidate_k becomes 24.
    mock_dependencies["vectorstore"].as_retriever.assert_called_once_with(
        search_type="similarity", search_kwargs={"k": 24}
    )


# =============================================================================
# TEST 3: CUSTOM SEARCH KWARGS
# =============================================================================

def test_load_faiss_retriever_custom_search_kwargs(tmp_path, mock_dependencies):
    """Verify that custom search kwargs are preserved and k is adjusted."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Provide custom search settings.
    search_kwargs = {"k": 2, "filter": {"source": "guide.pdf"}}

    # 3. Load the retriever with k=8.
    document_retriever.load_faiss_retriever(
        str(index_path), k=8, search_kwargs=search_kwargs
    )

    # 4. Verify k is raised to candidate_k=32 and filter is preserved.
    mock_dependencies["vectorstore"].as_retriever.assert_called_once_with(
        search_type="similarity",
        search_kwargs={"k": 32, "filter": {"source": "guide.pdf"}}
    )

    # 5. Verify the original dictionary was not modified.
    assert search_kwargs["k"] == 2


# =============================================================================
# TEST 4: MMR RETRIEVAL
# =============================================================================

def test_load_faiss_retriever_mmr(tmp_path, mock_dependencies):
    """Verify that MMR retrieval receives the correct search configuration."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Load the retriever with MMR settings.
    document_retriever.load_faiss_retriever(
        str(index_path), k=5, search_type="mmr",
        fetch_k=20, lambda_mult=0.7
    )

    # 3. Verify the MMR configuration.
    mock_dependencies["vectorstore"].as_retriever.assert_called_once_with(
        search_type="mmr",
        search_kwargs={"k": 20, "fetch_k": 20, "lambda_mult": 0.7}
    )


# =============================================================================
# TEST 5: MMR FETCH K ADJUSTMENT
# =============================================================================

def test_load_faiss_retriever_mmr_fetch_k(tmp_path, mock_dependencies):
    """Verify that MMR fetch_k is never lower than the configured candidate k."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Load MMR with a large k and small fetch_k.
    document_retriever.load_faiss_retriever(
        str(index_path), k=10, search_type="mmr", fetch_k=5
    )

    # 3. Verify candidate k and fetch_k are both adjusted to 40.
    mock_dependencies["vectorstore"].as_retriever.assert_called_once_with(
        search_type="mmr",
        search_kwargs={"k": 40, "fetch_k": 40, "lambda_mult": 0.5}
    )


# =============================================================================
# TEST 6: INVALID SEARCH TYPE
# =============================================================================

def test_invalid_search_type(tmp_path, mock_dependencies):
    """Verify that unsupported search types raise DocumentPortalException."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Verify that an invalid search type is rejected.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(
            str(index_path), search_type="invalid"
        )

    # 3. Verify the original validation error.
    assert isinstance(error.value.__cause__, ValueError)
    mock_dependencies["model_loader"].assert_not_called()


# =============================================================================
# TEST 7: INVALID K
# =============================================================================

@pytest.mark.parametrize("k", [0, -1])
def test_invalid_k(tmp_path, mock_dependencies, k):
    """Verify that zero or negative k values are rejected."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Verify that invalid k raises the wrapped exception.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(str(index_path), k=k)

    # 3. Verify the original validation error.
    assert isinstance(error.value.__cause__, ValueError)


# =============================================================================
# TEST 8: INVALID FETCH K
# =============================================================================

@pytest.mark.parametrize("fetch_k", [0, -1])
def test_invalid_fetch_k(tmp_path, mock_dependencies, fetch_k):
    """Verify that zero or negative fetch_k values are rejected."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Verify that invalid fetch_k raises the wrapped exception.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(
            str(index_path), fetch_k=fetch_k
        )

    # 3. Verify the original validation error.
    assert isinstance(error.value.__cause__, ValueError)


# =============================================================================
# TEST 9: INVALID LAMBDA MULT
# =============================================================================

@pytest.mark.parametrize("lambda_mult", [-0.1, 1.1])
def test_invalid_lambda_mult(tmp_path, mock_dependencies, lambda_mult):
    """Verify that lambda_mult outside the range 0 to 1 is rejected."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Verify that invalid lambda_mult raises the wrapped exception.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(
            str(index_path), lambda_mult=lambda_mult
        )

    # 3. Verify the original validation error.
    assert isinstance(error.value.__cause__, ValueError)


# =============================================================================
# TEST 10: MISSING INDEX DIRECTORY
# =============================================================================

def test_missing_index_directory(tmp_path, mock_dependencies):
    """Verify that a missing FAISS directory raises DocumentPortalException."""

    # 1. Create a path that does not exist.
    index_path = tmp_path / "missing_index"

    # 2. Verify that the missing directory is rejected.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(str(index_path))

    # 3. Verify the original file-not-found error.
    assert isinstance(error.value.__cause__, FileNotFoundError)

    # 4. Verify that embeddings were not loaded.
    mock_dependencies["model_loader"].assert_not_called()


# =============================================================================
# TEST 11: FAISS LOADING ERROR
# =============================================================================

def test_faiss_load_error(tmp_path, mock_dependencies):
    """Verify that FAISS loading errors are wrapped in DocumentPortalException."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Configure FAISS to raise an error.
    mock_dependencies["faiss_load"].side_effect = RuntimeError("FAISS failed")

    # 3. Verify that the error is wrapped.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(str(index_path))

    # 4. Verify the original error is preserved as the cause.
    assert isinstance(error.value.__cause__, RuntimeError)


# =============================================================================
# TEST 12: EMBEDDING LOADING ERROR
# =============================================================================

def test_embedding_load_error(tmp_path, mock_dependencies):
    """Verify that embedding loading errors are wrapped in DocumentPortalException."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Configure ModelLoader to raise an error.
    mock_dependencies["model_loader"].return_value.load_embeddings.side_effect = (
        RuntimeError("Embedding failed")
    )

    # 3. Verify that the error is wrapped.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(str(index_path))

    # 4. Verify the original error is preserved as the cause.
    assert isinstance(error.value.__cause__, RuntimeError)


# =============================================================================
# TEST 13: RETRIEVER CREATION ERROR
# =============================================================================

def test_retriever_creation_error(tmp_path, mock_dependencies):
    """Verify that retriever creation errors are wrapped in DocumentPortalException."""

    # 1. Create a valid index directory.
    index_path = tmp_path / "faiss_index"
    index_path.mkdir()

    # 2. Configure vectorstore to raise an error.
    mock_dependencies["vectorstore"].as_retriever.side_effect = (
        RuntimeError("Retriever creation failed")
    )

    # 3. Verify that the error is wrapped.
    with pytest.raises(DocumentPortalException) as error:
        document_retriever.load_faiss_retriever(str(index_path))

    # 4. Verify the original error is preserved as the cause.
    assert isinstance(error.value.__cause__, RuntimeError)


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. Mock ModelLoader and FAISS.
# 2. Create a temporary FAISS index directory.
# 3. Call load_faiss_retriever().
# 4. Verify embedding and FAISS loading.
# 5. Verify similarity and MMR search configuration.
# 6. Verify validation and exception handling.
#
# FLOWCHART:
#
#       Test Input
#           |
#           v
#      Validate Settings
#           |
#           v
#      Mock ModelLoader
#           |
#           v
#        Mock FAISS
#           |
#           v
#     Configure Retriever
#           |
#           v
#      Verify Results
#
# =============================================================================