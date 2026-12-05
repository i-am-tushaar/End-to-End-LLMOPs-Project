
"""
Module: step_03_document_reranker.py

Purpose:
    Reranks retrieved document chunks using a Cross-Encoder model.

Functions:
    get_reranker(): Loads and reuses the Cross-Encoder model.
    rerank_documents(): Scores documents and returns the top-ranked results.

Pipeline:
    FAISS Retriever -> Cross-Encoder Reranker -> Context Builder

Important Notes:
    - Uses BAAI/bge-reranker-base.
    - Runs on CPU.
    - Model is loaded only once and reused.
    - Returns top 5 documents by default.
"""

from typing import List

from sentence_transformers import CrossEncoder
from langchain_core.documents import Document
from multi_doc_chat.logger import GLOBAL_LOGGER as log


_RERANKER = None
RERANKER_MODEL = "BAAI/bge-reranker-base"
RERANKER_BATCH_SIZE = 2


def get_reranker():
    """Load the Cross-Encoder model once and reuse it."""
    global _RERANKER

    if _RERANKER is None:
        _RERANKER = CrossEncoder(RERANKER_MODEL, max_length=512, device="cpu")
        log.info("Cross-Encoder reranker loaded successfully", model=RERANKER_MODEL)

    return _RERANKER


def rerank_documents(question: str, documents: List[Document], top_n: int = 5) -> List[Document]:
    """Rank retrieved documents by relevance to the question."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    if top_n <= 0:
        raise ValueError("top_n must be greater than zero")

    if not documents:
        log.info("No documents received for reranking")
        return []

    try:
        reranker = get_reranker()
        pairs = [(question, doc.page_content) for doc in documents]

        scores = reranker.predict(pairs, batch_size=RERANKER_BATCH_SIZE, show_progress_bar=False)

        ranked_documents = sorted(zip(scores, documents), key=lambda item: float(item[0]), reverse=True)
        selected_documents = [doc for score, doc in ranked_documents[:top_n]]

        log.info("Documents reranked successfully", candidates=len(documents), selected=len(selected_documents))
        return selected_documents

    except Exception as e:
        log.error("Document reranking failed", error=str(e))
        raise


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. rag_pipeline.py calls rerank_documents().
# 2. Receives the standalone question and candidate documents from FAISS.
# 3. get_reranker() loads the Cross-Encoder if it is not already loaded.
# 4. Creates question-document pairs.
# 5. CrossEncoder.predict() calculates relevance scores.
# 6. Sorts documents by scores in descending order.
# 7. Selects the top N documents.
# 8. Returns selected documents to the context builder.
#
# IMPORTANT:
# - FAISS performs vector-based retrieval.
# - Cross-Encoder performs query-document relevance scoring.
# - Original document content and metadata are preserved.
# - Scores are relevance scores, not necessarily probabilities.
#
# FLOWCHART:
#
# FAISS Candidate Documents
#           |
#           v
#    Standalone Question
#           |
#           v
#   Create Query-Document Pairs
#           |
#           v
#    Cross-Encoder Model
#           |
#           v
#     Calculate Scores
#           |
#           v
#     Sort by Relevance
#           |
#           v
#       Select Top N
#           |
#           v
#     Context Builder
#
# =============================================================================
