
"""
Module: diagnose_retriever.py

Purpose:
    Compare FAISS Similarity, Similarity + Cross-Encoder,
    and MMR retrieval for the Transformer masking query.

Workflow:
    FAISS -> Similarity / MMR -> Cross-Encoder -> Compare results
"""

from pathlib import Path

from multi_doc_chat.src.document_chat.step_02_document_retriever import load_faiss_retriever
from multi_doc_chat.src.document_chat.step_03_document_reranker import rerank_documents


# =============================================================================
# 1. CONFIGURATION
# =============================================================================

# Script location: evaluation/scripts/retriever/
PROJECT_ROOT = Path(__file__).resolve().parents[3]

INDEX_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "fixtures"
    / "test_indexes"
    / "attention_is_all_you_need"
)

QUERY = "Why does the Transformer decoder use masking during self-attention?"
TOP_K = 3
FETCH_K = 20
LAMBDA_MULT = 0.5

MASKING_TERMS = ("subsequent positions", "masking", "auto-regressive", "autoregressive")


# =============================================================================
# 2. RESULT DISPLAY
# =============================================================================

def display_results(title, documents):
    print(f"\n{'=' * 75}\n{title}\n{'=' * 75}")

    for rank, doc in enumerate(documents, 1):
        content = doc.page_content
        matched = any(term in content.lower() for term in MASKING_TERMS)

        print(f"\nRank: {rank} | Masking information: {'YES' if matched else 'NO'}")
        print(f"Metadata: {doc.metadata}")
        print(f"Content: {content[:700]}")


# =============================================================================
# 3. LOAD FAISS AND EMBEDDINGS
# =============================================================================

similarity_retriever, embeddings = load_faiss_retriever(
    index_path=str(INDEX_PATH),
    k=TOP_K,
    search_type="similarity"
)

vectorstore = similarity_retriever.vectorstore


# =============================================================================
# 4. EXPERIMENT A: SIMILARITY SEARCH
# =============================================================================

similarity_candidates = similarity_retriever.invoke(QUERY)
similarity_top3 = similarity_candidates[:TOP_K]

display_results("A. FAISS SIMILARITY SEARCH - TOP 3", similarity_top3)


# =============================================================================
# 5. EXPERIMENT B: SIMILARITY + CROSS-ENCODER
# =============================================================================

reranked_top3 = rerank_documents(
    question=QUERY,
    documents=similarity_candidates,
    top_n=TOP_K
)

display_results("B. SIMILARITY + CROSS-ENCODER - TOP 3", reranked_top3)


# =============================================================================
# 6. EXPERIMENT C: MMR SEARCH
# =============================================================================

mmr_retriever = vectorstore.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": TOP_K,
        "fetch_k": FETCH_K,
        "lambda_mult": LAMBDA_MULT
    }
)

mmr_top3 = mmr_retriever.invoke(QUERY)

display_results("C. FAISS MMR - TOP 3", mmr_top3)


# =============================================================================
# 7. SUMMARY
# =============================================================================

print("\n" + "=" * 75)
print("MASKING CHUNK RETRIEVAL SUMMARY")
print("=" * 75)

for name, documents in [
    ("Similarity", similarity_top3),
    ("Similarity + Reranker", reranked_top3),
    ("MMR", mmr_top3)
]:
    found = sum(
        any(term in doc.page_content.lower() for term in MASKING_TERMS)
        for doc in documents
    )
    print(f"{name}: {found}/{len(documents)} relevant chunks")


# =============================================================================
# WORKFLOW
# =============================================================================
# 1. Load the existing FAISS index and embedding model.
# 2. Retrieve candidates using similarity search.
# 3. Select the first three similarity results.
# 4. Rerank the same candidates using the existing Cross-Encoder.
# 5. Run MMR using the same FAISS vectorstore.
# 6. Compare the top-three results from all three approaches.

# =============================================================================
# ASCII FLOWCHART
# =============================================================================
#
#                 User Query
#                     |
#                     v
#                  FAISS
#                     |
#             Similarity Candidates
#                     |
#          +----------+----------+
#          |          |          |
#          v          v          v
#      Similarity  Reranker     MMR
#       Top 3      Top 3       Top 3
#          |          |          |
#          +----------+----------+
#                     |
#                     v
#              Compare Results
#
# =============================================================================
