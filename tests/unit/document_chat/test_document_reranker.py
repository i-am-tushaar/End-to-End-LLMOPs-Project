
"""
MODULE: test_document_reranker.py

PURPOSE:
    Test Cross-Encoder loading and document reranking.

FUNCTION / FIXTURE DEFINITIONS:
    reset_reranker: Resets the global model before and after tests.
    test_get_reranker_loads_model: Tests initial model loading.
    test_get_reranker_reuses_model: Tests model caching.
    test_get_reranker_model_configuration: Tests model name and CPU settings.
    test_rerank_documents_success: Tests relevance-based ranking.
    test_rerank_documents_default_top_n: Tests default top 5 selection.
    test_rerank_documents_custom_top_n: Tests custom result count.
    test_rerank_documents_preserves_documents: Tests document identity and metadata.
    test_rerank_documents_empty_list: Tests empty document handling.
    test_rerank_documents_empty_question: Tests invalid questions.
    test_rerank_documents_invalid_top_n: Tests invalid top_n.
    test_rerank_documents_prediction_error: Tests model prediction errors.
    test_rerank_documents_model_loading_error: Tests model loading errors.

NOTES:
    - Cross-Encoder is mocked. No model download or inference occurs.
    - Tests verify reranking logic, not actual model relevance quality.
"""

from unittest.mock import MagicMock

import pytest
from langchain_core.documents import Document

from multi_doc_chat.src.document_chat import step_03_document_reranker as reranker


# =============================================================================
# FIXTURE
# =============================================================================

@pytest.fixture
def reset_reranker():
    """Reset the global Cross-Encoder model before and after each test."""

    # 1. Ensure each test starts without a cached model.
    original_model = reranker._RERANKER
    reranker._RERANKER = None

    yield

    # 2. Restore the previous global model after the test.
    reranker._RERANKER = original_model


# =============================================================================
# TEST 1: INITIAL MODEL LOADING
# =============================================================================

def test_get_reranker_loads_model(monkeypatch, reset_reranker):
    """Verify that get_reranker loads the Cross-Encoder model."""

    # 1. Create a mock model.
    mock_model = MagicMock()
    cross_encoder = MagicMock(return_value=mock_model)
    monkeypatch.setattr(reranker, "CrossEncoder", cross_encoder)

    # 2. Load the reranker.
    result = reranker.get_reranker()

    # 3. Verify model initialization and returned object.
    cross_encoder.assert_called_once_with(
        reranker.RERANKER_MODEL, max_length=512, device="cpu"
    )
    assert result is mock_model


# =============================================================================
# TEST 2: MODEL CACHING
# =============================================================================

def test_get_reranker_reuses_model(monkeypatch, reset_reranker):
    """Verify that repeated calls reuse the cached Cross-Encoder."""

    # 1. Configure the mocked model loader.
    mock_model = MagicMock()
    cross_encoder = MagicMock(return_value=mock_model)
    monkeypatch.setattr(reranker, "CrossEncoder", cross_encoder)

    # 2. Call get_reranker twice.
    first_result = reranker.get_reranker()
    second_result = reranker.get_reranker()

    # 3. Verify the model was loaded only once.
    cross_encoder.assert_called_once()
    assert first_result is second_result


# =============================================================================
# TEST 3: MODEL CONFIGURATION
# =============================================================================

def test_get_reranker_model_configuration(monkeypatch, reset_reranker):
    """Verify that the configured model uses CPU and max_length 512."""

    # 1. Mock the Cross-Encoder constructor.
    cross_encoder = MagicMock(return_value=MagicMock())
    monkeypatch.setattr(reranker, "CrossEncoder", cross_encoder)

    # 2. Load the model.
    reranker.get_reranker()

    # 3. Verify model configuration.
    args, kwargs = cross_encoder.call_args
    assert args[0] == "BAAI/bge-reranker-base"
    assert kwargs == {"max_length": 512, "device": "cpu"}


# =============================================================================
# TEST 4: SUCCESSFUL DOCUMENT RERANKING
# =============================================================================

def test_rerank_documents_success(monkeypatch):
    """Verify that documents are sorted by descending relevance scores."""

    # 1. Prepare documents and mock relevance scores.
    documents = [
        Document(page_content="Document A"),
        Document(page_content="Document B"),
        Document(page_content="Document C")
    ]

    mock_model = MagicMock()
    mock_model.predict.return_value = [0.2, 0.9, 0.5]
    monkeypatch.setattr(reranker, "get_reranker", lambda: mock_model)

    # 2. Rerank the documents.
    result = reranker.rerank_documents("What is RAG?", documents)

    # 3. Verify descending relevance order.
    assert result == [documents[1], documents[2], documents[0]]

    # 4. Verify query-document pairs and prediction settings.
    mock_model.predict.assert_called_once_with(
        [
            ("What is RAG?", "Document A"),
            ("What is RAG?", "Document B"),
            ("What is RAG?", "Document C")
        ],
        batch_size=reranker.RERANKER_BATCH_SIZE,
        show_progress_bar=False
    )


# =============================================================================
# TEST 5: DEFAULT TOP N
# =============================================================================

def test_rerank_documents_default_top_n(monkeypatch):
    """Verify that the default configuration returns at most five documents."""

    # 1. Create seven documents with descending scores.
    documents = [
        Document(page_content=f"Document {i}") for i in range(7)
    ]

    mock_model = MagicMock()
    mock_model.predict.return_value = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
    monkeypatch.setattr(reranker, "get_reranker", lambda: mock_model)

    # 2. Rerank without specifying top_n.
    result = reranker.rerank_documents("Explain RAG", documents)

    # 3. Verify that the five highest-scoring documents are returned.
    assert len(result) == 5
    assert result == documents[6:1:-1]


# =============================================================================
# TEST 6: CUSTOM TOP N
# =============================================================================

def test_rerank_documents_custom_top_n(monkeypatch):
    """Verify that a custom top_n controls the number of returned documents."""

    # 1. Prepare documents and scores.
    documents = [
        Document(page_content=f"Document {i}") for i in range(4)
    ]

    mock_model = MagicMock()
    mock_model.predict.return_value = [0.2, 0.9, 0.4, 0.7]
    monkeypatch.setattr(reranker, "get_reranker", lambda: mock_model)

    # 2. Request the top two documents.
    result = reranker.rerank_documents("Explain RAG", documents, top_n=2)

    # 3. Verify the two highest-scoring documents.
    assert result == [documents[1], documents[3]]


# =============================================================================
# TEST 7: DOCUMENT AND METADATA PRESERVATION
# =============================================================================

def test_rerank_documents_preserves_documents(monkeypatch):
    """Verify that original document objects and metadata are preserved."""

    # 1. Create documents containing metadata.
    documents = [
        Document(page_content="Document A", metadata={"source": "a.pdf"}),
        Document(page_content="Document B", metadata={"source": "b.pdf"})
    ]

    mock_model = MagicMock()
    mock_model.predict.return_value = [0.2, 0.9]
    monkeypatch.setattr(reranker, "get_reranker", lambda: mock_model)

    # 2. Rerank the documents.
    result = reranker.rerank_documents("Explain RAG", documents)

    # 3. Verify that original objects and metadata remain unchanged.
    assert result[0] is documents[1]
    assert result[1] is documents[0]
    assert result[0].metadata == {"source": "b.pdf"}
    assert result[1].metadata == {"source": "a.pdf"}


# =============================================================================
# TEST 8: EMPTY DOCUMENT LIST
# =============================================================================

def test_rerank_documents_empty_list(monkeypatch):
    """Verify that an empty document list returns without loading the model."""

    # 1. Mock the model loader.
    get_model = MagicMock()
    monkeypatch.setattr(reranker, "get_reranker", get_model)

    # 2. Call reranking with no documents.
    result = reranker.rerank_documents("Explain RAG", [])

    # 3. Verify an empty result and no model loading.
    assert result == []
    get_model.assert_not_called()


# =============================================================================
# TEST 9: EMPTY QUESTION
# =============================================================================

@pytest.mark.parametrize("question", ["", "   ", "\n\t"])
def test_rerank_documents_empty_question(question, monkeypatch):
    """Verify that empty or whitespace-only questions raise ValueError."""

    # 1. Mock the model loader.
    get_model = MagicMock()
    monkeypatch.setattr(reranker, "get_reranker", get_model)

    # 2. Verify invalid questions are rejected.
    with pytest.raises(ValueError, match="Question cannot be empty"):
        reranker.rerank_documents(question, [Document(page_content="RAG")])

    # 3. Verify the model was not loaded.
    get_model.assert_not_called()


# =============================================================================
# TEST 10: INVALID TOP N
# =============================================================================

@pytest.mark.parametrize("top_n", [0, -1])
def test_rerank_documents_invalid_top_n(top_n, monkeypatch):
    """Verify that zero or negative top_n values raise ValueError."""

    # 1. Mock the model loader.
    get_model = MagicMock()
    monkeypatch.setattr(reranker, "get_reranker", get_model)

    # 2. Verify invalid top_n values are rejected.
    with pytest.raises(ValueError, match="top_n must be greater than zero"):
        reranker.rerank_documents(
            "Explain RAG", [Document(page_content="RAG")], top_n=top_n
        )

    # 3. Verify the model was not loaded.
    get_model.assert_not_called()


# =============================================================================
# TEST 11: MODEL PREDICTION ERROR
# =============================================================================

def test_rerank_documents_prediction_error(monkeypatch):
    """Verify that prediction errors are logged and re-raised."""

    # 1. Configure the mock model to raise an error.
    mock_model = MagicMock()
    mock_model.predict.side_effect = RuntimeError("Prediction failed")
    monkeypatch.setattr(reranker, "get_reranker", lambda: mock_model)

    error_logger = MagicMock()
    monkeypatch.setattr(reranker.log, "error", error_logger)

    # 2. Verify that the original exception is raised.
    with pytest.raises(RuntimeError, match="Prediction failed"):
        reranker.rerank_documents(
            "Explain RAG", [Document(page_content="RAG")]
        )

    # 3. Verify that the error is logged.
    error_logger.assert_called_once()


# =============================================================================
# TEST 12: MODEL LOADING ERROR
# =============================================================================

def test_rerank_documents_model_loading_error(monkeypatch):
    """Verify that model loading errors are logged and re-raised."""

    # 1. Configure the model loader to raise an error.
    get_model = MagicMock(side_effect=RuntimeError("Model loading failed"))
    monkeypatch.setattr(reranker, "get_reranker", get_model)

    error_logger = MagicMock()
    monkeypatch.setattr(reranker.log, "error", error_logger)

    # 2. Verify that the original exception is raised.
    with pytest.raises(RuntimeError, match="Model loading failed"):
        reranker.rerank_documents(
            "Explain RAG", [Document(page_content="RAG")]
        )

    # 3. Verify that the error is logged.
    error_logger.assert_called_once()


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. Reset the global Cross-Encoder model for isolated tests.
# 2. Mock model loading and prediction.
# 3. Verify model initialization and caching.
# 4. Create query-document pairs and verify ranking.
# 5. Verify top-N selection and metadata preservation.
# 6. Test invalid inputs and error handling.
#
# FLOWCHART:
#
#       FAISS Documents
#             |
#             v
#       Mock Cross-Encoder
#             |
#             v
#       Generate Scores
#             |
#             v
#       Sort Documents
#             |
#             v
#        Select Top N
#             |
#             v
#       Verify Results
#
# =============================================================================
