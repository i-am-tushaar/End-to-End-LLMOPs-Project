
"""
Evaluate human-annotated retriever relevance for retrieval strategy comparison.

Metrics:
- Precision@K: relevant retrieved candidates / K
- Recall@K: relevant retrieved candidates / all pooled relevant candidates
- MRR: reciprocal rank of the first relevant retrieved candidate

Recall is calculated against the pooled relevant candidates annotated in this
dataset (the union of candidates returned by the compared strategies), not every
relevant chunk in the full document corpus.
"""

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any


# Script location: evaluation/scripts/retriever/
PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATASET_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "datasets"
    / "component"
    / "retriever_relevance_with_summary.json"
)

REPORT_DIR = (
    PROJECT_ROOT
    / "evaluation"
    / "reports"
    / "component"
    / "retriever_reports"
)

REPORT_PATH = REPORT_DIR / "retriever_relevance_results.json"

TOP_K = 3
STRATEGIES = {
    "similarity": "Similarity Search",
    "similarity_reranker": "Similarity Search + Cross-Encoder Reranking",
    "mmr": "Maximal Marginal Relevance (MMR)",
}


def load_dataset() -> dict[str, Any]:
    """Load and validate the completed human-annotated relevance dataset."""
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Relevance dataset not found: {DATASET_PATH}")

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, dict):
        raise ValueError("The relevance dataset must be a JSON object.")

    metadata = dataset.get("metadata", {})
    if metadata.get("annotation_status") != "completed":
        raise ValueError("Annotation status must be 'completed' before evaluation.")

    queries = dataset.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("The dataset must contain a non-empty 'queries' list.")

    seen_query_ids = set()

    for query_item in queries:
        query_id = query_item.get("query_id")
        if not query_id or query_id in seen_query_ids:
            raise ValueError(f"Missing or duplicate query_id: {query_id}")
        seen_query_ids.add(query_id)

        if not query_item.get("query"):
            raise ValueError(f"Query text is missing for {query_id}.")

        candidates = query_item.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            raise ValueError(f"No candidates found for {query_id}.")

        seen_chunk_ids = set()
        for candidate in candidates:
            chunk_id = candidate.get("chunk_id")
            if not chunk_id or chunk_id in seen_chunk_ids:
                raise ValueError(
                    f"Missing or duplicate chunk_id in {query_id}: {chunk_id}"
                )
            seen_chunk_ids.add(chunk_id)

            if not isinstance(candidate.get("relevant"), bool):
                raise ValueError(
                    f"Candidate {chunk_id} in {query_id} must have "
                    "relevant=true or relevant=false."
                )

            if not isinstance(candidate.get("retrieved_by"), dict):
                raise ValueError(
                    f"Candidate {chunk_id} in {query_id} is missing retrieved_by."
                )

    return dataset


def get_ranked_candidates(
    candidates: list[dict[str, Any]],
    strategy: str,
) -> list[dict[str, Any]]:
    """Return candidates ranked by their recorded position for one strategy."""
    ranked = []

    for candidate in candidates:
        ranks = candidate.get("retrieved_by", {}).get(strategy, [])
        if not isinstance(ranks, list):
            raise ValueError(
                f"Invalid rank list for chunk {candidate['chunk_id']} "
                f"under strategy '{strategy}'."
            )

        for rank in ranks:
            if not isinstance(rank, int) or rank < 1:
                raise ValueError(
                    f"Invalid rank {rank!r} for chunk {candidate['chunk_id']}."
                )
            ranked.append((rank, candidate))

    ranked.sort(key=lambda item: item[0])

    # A strategy must have exactly TOP_K distinct ranked candidates per query.
    selected = ranked[:TOP_K]
    selected_ranks = [rank for rank, _ in selected]

    if len(selected) != TOP_K:
        raise ValueError(
            f"Strategy '{strategy}' has only {len(selected)} ranked candidates; "
            f"expected {TOP_K}."
        )

    if len(set(selected_ranks)) != TOP_K:
        raise ValueError(
            f"Strategy '{strategy}' has duplicate ranks: {selected_ranks}."
        )

    return [
        {"rank": rank, **candidate}
        for rank, candidate in selected
    ]


def calculate_metrics(
    ranked_candidates: list[dict[str, Any]],
    pooled_relevant_count: int,
) -> dict[str, float | int]:
    """Calculate Precision@K, pooled Recall@K, and MRR for one query."""
    relevant_ranks = [
        candidate["rank"]
        for candidate in ranked_candidates
        if candidate["relevant"] is True
    ]

    relevant_retrieved = len(relevant_ranks)
    precision = relevant_retrieved / TOP_K
    recall = (
        relevant_retrieved / pooled_relevant_count
        if pooled_relevant_count
        else 0.0
    )
    reciprocal_rank = 1.0 / min(relevant_ranks) if relevant_ranks else 0.0

    return {
        "precision_at_k": precision,
        "recall_at_k": recall,
        "mrr": reciprocal_rank,
        "relevant_retrieved": relevant_retrieved,
        "pooled_relevant_candidates": pooled_relevant_count,
    }


def main() -> None:
    """Evaluate all retrieval strategies and save a JSON comparison report."""
    dataset = load_dataset()
    query_results = []
    strategy_scores: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: defaultdict(list)
    )

    print("\nHuman-Annotated Retriever Relevance Evaluation")
    print("=" * 52)
    print(f"Dataset: {DATASET_PATH.name}")
    print(f"Queries: {len(dataset['queries'])}")
    print(f"Top K: {TOP_K}")

    for query_item in dataset["queries"]:
        query_id = query_item["query_id"]
        candidates = query_item["candidates"]

        pooled_relevant_count = sum(
            candidate["relevant"] is True for candidate in candidates
        )

        query_result = {
            "query_id": query_id,
            "query": query_item["query"],
            "pooled_candidate_count": len(candidates),
            "pooled_relevant_count": pooled_relevant_count,
            "strategies": {},
        }

        print(f"\n{query_id}: {query_item['query']}")

        for strategy, display_name in STRATEGIES.items():
            ranked_candidates = get_ranked_candidates(candidates, strategy)
            metrics = calculate_metrics(
                ranked_candidates,
                pooled_relevant_count,
            )

            query_result["strategies"][strategy] = {
                "display_name": display_name,
                "metrics": metrics,
                "top_k_results": [
                    {
                        "rank": item["rank"],
                        "chunk_id": item["chunk_id"],
                        "relevant": item["relevant"],
                    }
                    for item in ranked_candidates
                ],
            }

            for metric_name in ("precision_at_k", "recall_at_k", "mrr"):
                strategy_scores[strategy][metric_name].append(
                    metrics[metric_name]
                )

            print(
                f"  {display_name}: "
                f"P@{TOP_K}={metrics['precision_at_k']:.3f}, "
                f"R@{TOP_K}={metrics['recall_at_k']:.3f}, "
                f"MRR={metrics['mrr']:.3f}"
            )

        query_results.append(query_result)

    summary = {}
    print("\nOverall Strategy Comparison")
    print("=" * 52)

    for strategy, display_name in STRATEGIES.items():
        scores = strategy_scores[strategy]
        summary[strategy] = {
            "display_name": display_name,
            "mean_precision_at_k": mean(scores["precision_at_k"]),
            "mean_recall_at_k": mean(scores["recall_at_k"]),
            "mean_mrr": mean(scores["mrr"]),
        }

        result = summary[strategy]
        print(
            f"{display_name}: "
            f"Mean P@{TOP_K}={result['mean_precision_at_k']:.3f}, "
            f"Mean R@{TOP_K}={result['mean_recall_at_k']:.3f}, "
            f"Mean MRR={result['mean_mrr']:.3f}"
        )

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "evaluation_type": "human_annotated_retriever_relevance",
        "dataset_path": str(DATASET_PATH.relative_to(PROJECT_ROOT)),
        "dataset_name": dataset.get("dataset_name"),
        "dataset_version": dataset.get("dataset_version"),
        "annotation_summary": dataset.get("annotation_summary"),
        "top_k": TOP_K,
        "recall_definition": (
            "Recall@K is calculated against the pooled relevant candidates "
            "annotated in this dataset, not all relevant chunks in the full corpus."
        ),
        "strategy_summary": summary,
        "query_results": query_results,
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nEvaluation report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
