
"""
Module: diagnose_retriever.py

Description:
    Diagnose retrieval failures by comparing FAISS Similarity,
    Similarity + Cross-Encoder, and MMR retrieval strategies
    for failed Transformer evaluation queries.

Metadata:
    Location: evaluation/scripts/diagnose_retriever/
    Index: evaluation/fixtures/test_indexes/attention_is_all_you_need
    Embedding: sentence-transformers/all-MiniLM-L6-v2
    Reranker: BAAI/bge-reranker-base
    Top-K: 3
    Fetch-K: 20
    MMR Lambda: 0.5

Queries:
    Q6: Transformer decoder masking
    Q9: Transformer positional encoding

Input:
    User query and existing FAISS index.

Output:
    Retrieved document chunks, Cross-Encoder scores,
    keyword matches, and retrieval comparison summary.

Workflow:
    FAISS -> Similarity / Cross-Encoder / MMR
          -> Keyword Inspection -> Compare Results
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from multi_doc_chat.src.document_chat.step_02_document_retriever import load_faiss_retriever
from multi_doc_chat.src.document_chat.step_03_document_reranker import get_reranker

# =============================================================================
# 1. CONFIGURATION
# =============================================================================

INDEX_PATH = PROJECT_ROOT / "evaluation" / "fixtures" / "test_indexes" / "attention_is_all_you_need"

QUERIES = {
    "Q6": {
        "question": "Why does the Transformer decoder use masking during self-attention?",
        "keywords": ("subsequent positions", "masking", "auto-regressive", "autoregressive", "future positions", "future tokens"),
    },
    "Q9": {
        "question": "How does the Transformer know the order of words without using recurrence?",
        "keywords": ("positional encoding", "positional encodings", "sinusoidal", "sine", "cosine", "sequence order", "word order"),
    },
}

TOP_K = 3
FETCH_K = 20
LAMBDA_MULT = 0.5


# =============================================================================
# 2. KEYWORD MATCHING
# =============================================================================

def get_matched_keywords(content, keywords):
    """Return query-specific keywords found in a document chunk."""

    content = content.lower()
    return [term for term in keywords if term.lower() in content]


# =============================================================================
# 3. RESULT DISPLAY
# =============================================================================

def display_results(title, documents, keywords):
    """Display retrieved chunks, metadata, and keyword matches."""

    print(f"\n{'=' * 75}\n{title}\n{'=' * 75}")

    if not documents:
        print("No documents retrieved.")
        return

    for rank, doc in enumerate(documents, start=1):
        matched_terms = get_matched_keywords(doc.page_content, keywords)

        print(f"\nRank: {rank} | Relevant keyword match: {'YES' if matched_terms else 'NO'}")
        print(f"Page: {doc.metadata.get('page_label', 'Unknown')}")

        if matched_terms:
            print(f"Matched terms: {', '.join(matched_terms)}")

        print(f"Metadata: {doc.metadata}")
        print(f"Content: {doc.page_content[:700]}")


# =============================================================================
# 4. INITIAL CANDIDATE POOL INSPECTION
# =============================================================================

def inspect_candidate_pool(query_id, candidates, keywords):
    """Inspect initial FAISS candidates to identify potentially relevant chunks."""

    print(f"\n{'=' * 75}\n{query_id} - INITIAL FAISS CANDIDATE POOL\n{'=' * 75}")

    matching_count = 0

    for rank, doc in enumerate(candidates, start=1):
        matched_terms = get_matched_keywords(doc.page_content, keywords)

        if matched_terms:
            matching_count += 1
            print(f"\nFAISS Rank: {rank} | Page: {doc.metadata.get('page_label', 'Unknown')}")
            print(f"Matched terms: {', '.join(matched_terms)}")
            print(f"Content: {doc.page_content[:500]}")

    print(f"\nCandidate pool: {len(candidates)} | Potentially relevant chunks: {matching_count}")

    if matching_count == 0:
        print("WARNING: No keyword-matching chunks found in the initial candidate pool.")

# =============================================================================
# 5. CROSS-ENCODER SCORE INSPECTION
# =============================================================================

def score_and_display_candidates(query, candidates, reranker, keywords, top_k):
    """Score all candidates once, display their original FAISS ranks, and return top N."""

    print(f"\n{'=' * 75}\nCROSS-ENCODER SCORES - ALL CANDIDATES\n{'=' * 75}")

    if not candidates:
        print("No candidates available for scoring.")
        return []

    pairs = [(query, doc.page_content) for doc in candidates]

    scores = reranker.predict(pairs, batch_size=2, show_progress_bar=False)

    scored_documents = sorted(
        [(float(score), faiss_rank, doc) for faiss_rank, (score, doc) in enumerate(zip(scores, candidates), start=1)],
        key=lambda item: item[0],
        reverse=True,
    )

    for rerank_position, (score, faiss_rank, doc) in enumerate(scored_documents, start=1):
        matched_terms = get_matched_keywords(doc.page_content, keywords)

        print(f"\nCross-Encoder Rank: {rerank_position} | FAISS Rank: {faiss_rank} | Score: {score:.4f}")
        print(f"Page: {doc.metadata.get('page_label', 'Unknown')}")
        print(f"Keyword Matches: {', '.join(matched_terms) if matched_terms else 'None'}")
        print(f"Content: {doc.page_content[:400]}")

    print(f"\nTop {top_k} candidates selected from {len(scored_documents)} scored documents.")

    return [doc for score, faiss_rank, doc in scored_documents[:top_k]]


# =============================================================================
# 6. LOAD FAISS AND EMBEDDINGS
# =============================================================================

if not INDEX_PATH.exists():
    raise FileNotFoundError(f"FAISS index not found: {INDEX_PATH}")

similarity_retriever, embeddings = load_faiss_retriever(
    index_path=str(INDEX_PATH),
    k=TOP_K,
    search_type="similarity",)

vectorstore = similarity_retriever.vectorstore

similarity_retriever = vectorstore.as_retriever(
    search_type="similarity",
    search_kwargs={"k": FETCH_K},)

# =============================================================================
# 7. CREATE MMR RETRIEVER
# =============================================================================

mmr_retriever = vectorstore.as_retriever(
    search_type="mmr",
    search_kwargs={"k": TOP_K, "fetch_k": FETCH_K, "lambda_mult": LAMBDA_MULT},
)


# =============================================================================
# 8. LOAD CROSS-ENCODER
# =============================================================================

reranker = get_reranker()


# =============================================================================
# 9. RUN RETRIEVAL EXPERIMENTS
# =============================================================================

FINAL_RESULTS = {}

for query_id, query_info in QUERIES.items():

    query = query_info["question"]
    keywords = query_info["keywords"]

    print(f"\n\n{'#' * 75}\nDIAGNOSING {query_id}: {query}\n{'#' * 75}")

    # -------------------------------------------------------------------------
    # A. FAISS SIMILARITY SEARCH
    # -------------------------------------------------------------------------

    similarity_candidates = similarity_retriever.invoke(query)
    inspect_candidate_pool(query_id, similarity_candidates, keywords)

    similarity_top3 = similarity_candidates[:TOP_K]

    display_results(f"{query_id} - A. FAISS SIMILARITY - TOP 3", similarity_top3, keywords)

    # -------------------------------------------------------------------------
    # B. SIMILARITY + CROSS-ENCODER RERANKING
    # -------------------------------------------------------------------------

    reranked_top3 = score_and_display_candidates(
    query=query,
    candidates=similarity_candidates,
    reranker=reranker,
    keywords=keywords,
    top_k=TOP_K,)


    display_results(f"{query_id} - B. SIMILARITY + CROSS-ENCODER - TOP 3", reranked_top3, keywords)

    # -------------------------------------------------------------------------
    # C. FAISS MMR SEARCH
    # -------------------------------------------------------------------------

    mmr_top3 = mmr_retriever.invoke(query)

    display_results(f"{query_id} - C. FAISS MMR - TOP 3", mmr_top3, keywords)

    # -------------------------------------------------------------------------
    # D. RETRIEVAL COMPARISON
    # -------------------------------------------------------------------------

    retrieval_methods = {
        "Similarity": similarity_top3,
        "Similarity + Cross-Encoder": reranked_top3,
        "MMR": mmr_top3,
    }

    print(f"\n{'=' * 75}\n{query_id} - RETRIEVAL COMPARISON\n{'=' * 75}")

    query_results = {}

    for method_name, documents in retrieval_methods.items():

        matched_chunks = sum(bool(get_matched_keywords(doc.page_content, keywords)) for doc in documents)
        total_chunks = len(documents)
        match_percentage = (matched_chunks / total_chunks) * 100 if total_chunks else 0.0

        query_results[method_name] = {
            "matched_chunks": matched_chunks,
            "total_chunks": total_chunks,
            "match_percentage": round(match_percentage, 2),
        }

        print(f"{method_name}: {matched_chunks}/{total_chunks} keyword-matching chunks ({match_percentage:.2f}%)")

    FINAL_RESULTS[query_id] = query_results


# =============================================================================
# 10. FINAL COMPARISON SUMMARY
# =============================================================================

print(f"\n\n{'#' * 75}\nFINAL RETRIEVAL DIAGNOSTIC SUMMARY\n{'#' * 75}")

for query_id, methods in FINAL_RESULTS.items():
    print(f"\n{query_id}")

    for method_name, result in methods.items():
        print(f"  {method_name}: {result['matched_chunks']}/{result['total_chunks']} ({result['match_percentage']:.2f}%)")


# =============================================================================
# WORKFLOW
# =============================================================================
# 1. Load the existing FAISS index and embedding model.
# 2. Retrieve 20 candidate chunks using Similarity Search.
# 3. Inspect the initial candidate pool for relevant chunks.
# 4. Select and display the top 3 Similarity results.
# 5. Rerank the same 20 candidates using the Cross-Encoder.
# 6. Display Cross-Encoder scores and top 3 reranked results.
# 7. Retrieve the top 3 chunks using MMR.
# 8. Compare keyword matches across all three retrieval methods.
# 9. Generate the final diagnostic summary.


# =============================================================================
# ASCII FLOWCHART
# =============================================================================
#
#                  Failed Evaluation Queries
#                         /       \
#                        v         v
#                       Q6         Q9
#                        \         /
#                         v       v
#                      FAISS Index
#                           |
#                           v
#                 Similarity Candidates (20)
#                           |
#              +------------+------------+
#              |            |            |
#              v            v            v
#          Similarity   Cross-Encoder    MMR
#            Top 3       Rerank 20      Top 3
#                          |
#                         Top 3
#              |            |            |
#              +------------+------------+
#                           |
#                           v
#                  Keyword Inspection
#                           |
#                           v
#                  Retrieval Comparison
#                           |
#                           v
#                 Final Diagnostic Summary
#
# =============================================================================
