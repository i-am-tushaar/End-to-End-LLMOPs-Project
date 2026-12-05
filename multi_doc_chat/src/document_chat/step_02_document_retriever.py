
"""
Module: step_02_document_retriever.py

Purpose:
    Loads a FAISS index and creates a document retriever.

Function:
    load_faiss_retriever(): Loads embeddings and FAISS index,
    then returns a configured retriever.

Pipeline:
    Query Rewriter -> FAISS Retriever -> Document Reranker
"""

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from langchain_community.vectorstores import FAISS

from multi_doc_chat.utils.model_loader import ModelLoader
from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.exception.custom_exception import DocumentPortalException


def load_faiss_retriever(index_path: str, k: int = 5, index_name: str = "index",
                         search_type: str = "similarity", fetch_k: int = 20,
                         lambda_mult: float = 0.5,
                         search_kwargs: Optional[Dict[str, Any]] = None) -> Tuple[Any, Any]:
    """Load the FAISS index and return its retriever and embeddings."""

    try:
        # 1. Validate input parameters.
        if search_type not in {"similarity", "mmr"}:
            raise ValueError("search_type must be 'similarity' or 'mmr'")

        if k <= 0 or fetch_k <= 0:
            raise ValueError("k and fetch_k must be greater than zero")

        if not 0 <= lambda_mult <= 1:
            raise ValueError("lambda_mult must be between 0 and 1")

        # 2. Validate the FAISS index directory.
        index_dir = Path(index_path)

        if not index_dir.is_dir():
            raise FileNotFoundError(f"FAISS index directory not found: {index_path}")

        # 3. Load the configured embeddings.
        embeddings = ModelLoader().load_embeddings()

        # 4. Load the existing FAISS index.
        vectorstore = FAISS.load_local(
            str(index_dir),
            embeddings,
            index_name=index_name,
            allow_dangerous_deserialization=True
        )

        # 5. Configure candidate retrieval.
        candidate_k = max(k * 4, 20)
        configured_kwargs = dict(search_kwargs) if search_kwargs else {"k": candidate_k}
        configured_kwargs["k"] = max(configured_kwargs.get("k", candidate_k), candidate_k)

        # 6. Configure MMR when selected.
        if search_type == "mmr":
            configured_kwargs["fetch_k"] = max(configured_kwargs.get("fetch_k", fetch_k), configured_kwargs["k"])
            configured_kwargs["lambda_mult"] = lambda_mult

        # 7. Create the retriever.
        retriever = vectorstore.as_retriever(
            search_type=search_type,
            search_kwargs=configured_kwargs
        )

        log.info("FAISS retriever loaded successfully", index_path=str(index_dir),
                 search_type=search_type, candidate_k=configured_kwargs["k"])

        return retriever, embeddings

    except Exception as e:
        log.error("FAISS retriever loading failed", error=str(e))
        raise DocumentPortalException("Error loading FAISS retriever", e) from e


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. rag_pipeline.py calls load_faiss_retriever().
# 2. Validates the search configuration and index directory.
# 3. ModelLoader.load_embeddings() loads the configured embedding model.
# 4. FAISS.load_local() loads the existing FAISS index.
# 5. Calculates candidate_k = max(k * 4, 20).
# 6. Configures similarity or MMR search.
# 7. vectorstore.as_retriever() creates the retriever.
# 8. Returns retriever and embeddings to rag_pipeline.py.
#
# IMPORTANT:
# - FAISS performs vector-based document retrieval.
# - Similarity retrieves based on vector similarity.
# - MMR balances relevance and document diversity.
# - allow_dangerous_deserialization=True should only be used
#   with trusted local FAISS index files.
#
# FLOWCHART:
#
#       FAISS Index Directory
#                |
#                v
#        Load Embeddings
#                |
#                v
#         Load FAISS Index
#                |
#                v
#       Configure Search Type
#                |
#          +-----+-----+
#          |           |
#          v           v
#      Similarity     MMR
#          |           |
#          +-----+-----+
#                |
#                v
#        Create Retriever
#                |
#                v
#       Return Retriever
#
# =============================================================================
