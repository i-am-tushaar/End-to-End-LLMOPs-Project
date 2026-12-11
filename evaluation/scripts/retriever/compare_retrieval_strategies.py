
"""
Module: compare_retrieval_strategies.py

Purpose:
    Compare FAISS Similarity, Similarity + Cross-Encoder,
    and MMR across the Retriever Evaluation dataset.

Strategies:
    1. Similarity: Retrieve top 3 documents.
    2. Similarity + Reranker: Retrieve 20 candidates and rerank to top 3.
    3. MMR: Fetch 20 candidates and return top 3.

Workflow:
    Dataset -> FAISS Retrieval -> Reranking -> Comparison Report
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from multi_doc_chat.src.document_chat.step_02_document_retriever import load_faiss_retriever
from multi_doc_chat.src.document_chat.step_03_document_reranker import rerank_documents


# =============================================================================
# 1. CONFIGURATION
# =============================================================================

# Script location: evaluation/scripts/retriever/
PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATASET_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "datasets"
    / "component"
    / "retriever_eval.json"
)

INDEX_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "fixtures"
    / "test_indexes"
    / "attention_is_all_you_need"
)

REPORT_DIR = (
    PROJECT_ROOT
    / "evaluation"
    / "reports"
    / "component"
    / "retriever_reports"
)

TOP_K = 3
FETCH_K = 20
LAMBDA_MULT = 0.5


# =============================================================================
# 2. LOAD AND VALIDATE DATASET
# =============================================================================

def load_dataset():
    """Load and validate the Retriever Evaluation test cases."""

    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, dict):
        raise ValueError("Dataset must be a JSON object.")

    test_cases = dataset.get("test_cases")

    if not isinstance(test_cases, list) or not test_cases:
        raise ValueError("Dataset must contain non-empty test_cases.")

    for item in test_cases:
        if not isinstance(item, dict):
            raise ValueError(f"Invalid test case: {item}")

        for field in ("id", "input", "expected_output"):
            if not item.get(field):
                raise ValueError(f"Missing '{field}' in test case: {item}")

    return dataset, test_cases


# =============================================================================
# 3. FORMAT DOCUMENT RESULTS
# =============================================================================

def format_documents(documents):
    """Convert retrieved documents into report-friendly dictionaries."""

    return [
        {
            "content": doc.page_content,
            "metadata": doc.metadata
        }
        for doc in documents
    ]


# =============================================================================
# 4. MAIN COMPARISON
# =============================================================================

def main():
    """Compare all three retrieval strategies without LLM judge calls."""

    # 4.1 Load and validate the evaluation dataset.
    dataset, test_cases = load_dataset()

    if not INDEX_PATH.is_dir():
        raise FileNotFoundError(f"FAISS index not found: {INDEX_PATH}")

    # 4.2 Load Similarity retriever and reuse its FAISS vectorstore.
    similarity_retriever, _ = load_faiss_retriever(
        index_path=str(INDEX_PATH),
        k=TOP_K,
        search_type="similarity"
    )

    vectorstore = similarity_retriever.vectorstore

    # 4.3 Configure MMR directly using the same FAISS vectorstore.
    # This avoids the automatic candidate_k adjustment in the project loader.
    mmr_retriever = vectorstore.as_retriever(
        search_type="mmr",
        search_kwargs={
            "k": TOP_K,
            "fetch_k": FETCH_K,
            "lambda_mult": LAMBDA_MULT
        }
    )

    results = []

    # 4.4 Run all three retrieval strategies for each test case.
    for item in test_cases:

        question = item["input"]

        print(f"\nEvaluating: {item['id']} | {question}")

        # Strategy 1: Similarity retrieval.
        similarity_candidates = similarity_retriever.invoke(question)
        similarity_top3 = similarity_candidates[:TOP_K]

        # Strategy 2: Similarity retrieval followed by Cross-Encoder reranking.
        reranked_top3 = rerank_documents(
            question=question,
            documents=similarity_candidates,
            top_n=TOP_K
        )

        # Strategy 3: MMR retrieval.
        mmr_top3 = mmr_retriever.invoke(question)

        # Validate final result counts.
        if len(similarity_top3) > TOP_K or len(reranked_top3) > TOP_K or len(mmr_top3) > TOP_K:
            raise ValueError(f"Unexpected retrieval result count for {item['id']}.")

        case_result = {
            "id": item["id"],
            "input": question,
            "expected_output": item["expected_output"],
            "candidate_count": len(similarity_candidates),
            "similarity": format_documents(similarity_top3),
            "similarity_reranker": format_documents(reranked_top3),
            "mmr": format_documents(mmr_top3)
        }

        results.append(case_result)

        print(
            f"  Similarity: {len(similarity_top3)} | "
            f"Reranked: {len(reranked_top3)} | "
            f"MMR: {len(mmr_top3)}"
        )

    # 4.5 Save the comparison report.
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": dataset.get("dataset_name"),
        "dataset_version": dataset.get("version"),
        "index_id": "attention_is_all_you_need",
        "top_k": TOP_K,
        "similarity_candidates": 20,
        "mmr_fetch_k": FETCH_K,
        "mmr_lambda_mult": LAMBDA_MULT,
        "reranker_model": "BAAI/bge-reranker-base",
        "judge_used": False,
        "results": results
    }

    report_path = REPORT_DIR / "retrieval_strategy_comparison.json"

    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"\nComparison report saved: {report_path}")
    print(f"Total test cases: {len(results)}")
    print("No Groq judge calls were made.")


# =============================================================================
# 5. SCRIPT EXECUTION
# =============================================================================

if __name__ == "__main__":
    main()


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. Load and validate the evaluation dataset.
# 2. Load the existing FAISS Similarity retriever.
# 3. Reuse its FAISS vectorstore.
# 4. Retrieve 20 Similarity candidates per question.
# 5. Select the top 3 Similarity results.
# 6. Rerank the 20 candidates using the Cross-Encoder.
# 7. Select the top 3 reranked results.
# 8. Configure MMR with fetch_k=20 and k=3.
# 9. Retrieve the top 3 MMR results.
# 10. Save all results in a JSON comparison report.
#
# =============================================================================
# ASCII FLOWCHART
# =============================================================================
#
#                 Evaluation Dataset
#                         |
#                         v
#                     FAISS Index
#                         |
#              +----------+----------+
#              |          |          |
#              v          v          v
#          Similarity  Similarity    MMR
#           Top 20      Top 20      Fetch 20
#              |          |          |
#              v          v          v
#            Top 3    Cross-Encoder  Top 3
#                         |
#                         v
#                       Top 3
#              |          |          |
#              +----------+----------+
#                         |
#                         v
#                 Comparison JSON
#
# =============================================================================
