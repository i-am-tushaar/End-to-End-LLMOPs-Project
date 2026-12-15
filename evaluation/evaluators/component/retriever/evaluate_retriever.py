
"""
Module: evaluate_retriever.py

Purpose:
    Evaluate FAISS retrieval quality using DeepEval metrics
    and a shared Groq judge.

Metadata:
    Evaluation: Component-level Retriever
    Dataset: retriever_eval.json
    Metrics:
        1. Contextual Precision
        2. Contextual Recall
    Judge: Groq - openai/gpt-oss-20b
    Retrieval: FAISS + MMR
    Configuration: evaluation_config.yaml
    Report: retriever_eval_results.json

Dependencies:
    - evaluation_config.yaml
    - retriever_metrics.py
    - DeepEval
    - FAISS
    - ModelLoader

Workflow:
    1. Load evaluation configuration.
    2. Load and validate the evaluation dataset.
    3. Initialize embeddings and retriever metrics.
    4. Resolve dedicated FAISS indexes using index_id.
    5. Retrieve relevant chunks for each question.
    6. Evaluate retrieval using DeepEval and Groq.
    7. Generate and save the evaluation report.
"""

import json
import yaml

from datetime import datetime, timezone
from pathlib import Path

from deepeval.test_case import LLMTestCase
from langchain_community.vectorstores import FAISS

from evaluation.evaluators.component.retriever.retriever_metrics import create_retriever_metrics
from multi_doc_chat.utils.model_loader import ModelLoader


# =============================================================================
# 1. PROJECT CONFIGURATION
# =============================================================================

# Step 1: Resolve project root.
PROJECT_ROOT = Path(__file__).resolve().parents[4]

# Step 2: Define configuration path.
CONFIG_PATH = PROJECT_ROOT / "evaluation" / "config" / "evaluation_config.yaml"

# Step 3: Load evaluation configuration.
if not CONFIG_PATH.is_file():
    raise FileNotFoundError(f"Configuration file not found: {CONFIG_PATH}")

with open(CONFIG_PATH, "r", encoding="utf-8") as file:
    CONFIG = yaml.safe_load(file)

if not isinstance(CONFIG, dict):
    raise ValueError("Evaluation configuration must be a YAML object.")

# Step 4: Resolve dataset and directory paths.
DATASET_PATH = PROJECT_ROOT / CONFIG["datasets"]["component"]["retriever"]
INDEX_BASE_DIR = PROJECT_ROOT / CONFIG["paths"]["indexes"]
REPORT_DIR = PROJECT_ROOT / CONFIG["paths"]["reports"] / "component" / "retriever_reports"

# Step 5: Read retriever configuration.
RETRIEVER_CONFIG = CONFIG["retriever"]

SEARCH_TYPE = RETRIEVER_CONFIG["search_type"]
TOP_K = RETRIEVER_CONFIG["top_k"]
FETCH_K = RETRIEVER_CONFIG["fetch_k"]
LAMBDA_MULT = RETRIEVER_CONFIG["lambda_mult"]

# Step 6: Read evaluation thresholds.
THRESHOLDS = CONFIG["thresholds"]["component"]["retriever"]

PRECISION_THRESHOLD = THRESHOLDS["contextual_precision"]
RECALL_THRESHOLD = THRESHOLDS["contextual_recall"]

# Step 7: Read report configuration.
REPORT_CONFIG = CONFIG.get("reports", {})

INCLUDE_REASON = REPORT_CONFIG.get("include_reason", True)
SAVE_RETRIEVED_CONTEXT = REPORT_CONFIG.get("save_retrieved_context", True)

# Step 8: Read judge configuration.
JUDGE_CONFIG = CONFIG["models"]["judge"]
JUDGE_MODEL = JUDGE_CONFIG["model_name"]


# =============================================================================
# 2. DATASET LOADING AND VALIDATION
# =============================================================================

def load_dataset() -> tuple[dict, list[dict]]:
    """Load and validate the retriever evaluation dataset."""

    # Step 1: Check dataset existence.
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    # Step 2: Load JSON dataset.
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, dict):
        raise ValueError("Dataset must be a JSON object.")

    # Step 3: Validate dataset metadata.
    required_metadata = (
        "dataset_name", "version", "description", "evaluation_level",
        "category", "test_cases", "workflow", "flowchart",
    )

    missing = [field for field in required_metadata if field not in dataset]

    if missing:
        raise ValueError(f"Missing dataset metadata: {missing}")

    # Step 4: Validate test cases.
    test_cases = dataset["test_cases"]

    if not isinstance(test_cases, list) or not test_cases:
        raise ValueError("test_cases must be a non-empty list.")

    required_fields = ("id", "input", "expected_output", "index_id")
    seen_ids = set()

    for case in test_cases:

        if not isinstance(case, dict):
            raise ValueError("Each test case must be a JSON object.")

        missing_fields = [field for field in required_fields if not case.get(field)]

        if missing_fields:
            raise ValueError(f"Missing fields in test case {case.get('id', 'unknown')}: {missing_fields}")

        if not isinstance(case["input"], str):
            raise ValueError(f"Invalid input in test case: {case['id']}")

        if case["id"] in seen_ids:
            raise ValueError(f"Duplicate test case ID: {case['id']}")

        seen_ids.add(case["id"])

    return dataset, test_cases


# =============================================================================
# 3. FAISS INDEX LOADING
# =============================================================================

def load_retriever(index_id: str, embeddings, cache: dict):
    """Load a dedicated FAISS index and reuse it through caching."""

    # Step 1: Validate index ID.
    if not isinstance(index_id, str) or not index_id.strip():
        raise ValueError("Invalid index_id.")

    # Step 2: Resolve index path safely.
    index_base = INDEX_BASE_DIR.resolve()
    index_path = (index_base / index_id).resolve()

    if not index_path.is_relative_to(index_base):
        raise ValueError(f"Invalid index path: {index_id}")

    # Step 3: Load index only if not already cached.
    if index_id not in cache:

        if not index_path.is_dir():
            raise FileNotFoundError(f"FAISS index not found: {index_path}")

        # Step 4: Validate required FAISS files.
        for filename in ("index.faiss", "index.pkl"):
            if not (index_path / filename).is_file():
                raise FileNotFoundError(f"Missing index file: {filename}")

        # Step 5: Load FAISS vector store.
        vectorstore = FAISS.load_local(str(index_path), embeddings, index_name="index", allow_dangerous_deserialization=True)

        # Step 6: Convert vector store into retriever.
        cache[index_id] = vectorstore.as_retriever(
            search_type=SEARCH_TYPE,
            search_kwargs={"k": TOP_K, "fetch_k": FETCH_K, "lambda_mult": LAMBDA_MULT},
        )

        print(f"Loaded FAISS index: {index_id}")

    return cache[index_id]


# =============================================================================
# 4. RETRIEVER EVALUATION
# =============================================================================

def evaluate_test_case(item: dict, embeddings, retriever_cache: dict, metrics: dict) -> dict:
    """Retrieve document chunks and evaluate retrieval quality."""

    print(f"\nEvaluating {item['id']}: {item['input']}")

    # Step 1: Initialize result structure.
    case_result = {
        "id": item["id"],
        "input": item["input"],
        "index_id": item["index_id"],
        "document": item.get("document"),
    }

    try:
        # Step 2: Load the required FAISS retriever.
        retriever = load_retriever(item["index_id"], embeddings, retriever_cache)

        # Step 3: Retrieve relevant document chunks.
        documents = retriever.invoke(item["input"])
        contexts = [document.page_content for document in documents]

        case_result["retrieved_chunks"] = len(contexts)

        if SAVE_RETRIEVED_CONTEXT:
            case_result["retrieved_context"] = contexts

        # Step 4: Validate retrieval results.
        if not contexts:
            raise ValueError("Retriever returned no documents.")

        # Step 5: Create DeepEval test case.
        # The reference answer is used as a proxy for actual_output
        # because this evaluation measures retrieval quality only.
        test_case = LLMTestCase(
            input=item["input"],
            actual_output=item["expected_output"],
            expected_output=item["expected_output"],
            retrieval_context=contexts,
        )

        # Step 6: Evaluate using configured DeepEval metrics.
        for name, metric in metrics.items():

            try:
                metric.measure(test_case)

                score = float(metric.score)
                threshold = THRESHOLDS[name]

                metric_result = {
                    "score": score,
                    "threshold": threshold,
                    "passed": score >= threshold,
                }

                if INCLUDE_REASON:
                    metric_result["reason"] = getattr(metric, "reason", None)

                case_result[name] = metric_result

                print(f"  {name}: {score:.3f} (threshold: {threshold:.2f})")

            except Exception as exc:
                case_result[name] = {"error": f"{type(exc).__name__}: {exc}"}
                print(f"  {name} failed: {exc}")

    except Exception as exc:
        case_result["error"] = f"{type(exc).__name__}: {exc}"
        print(f"  Test case failed: {exc}")

    return case_result


# =============================================================================
# 5. REPORT GENERATION
# =============================================================================

def generate_report(dataset_info: dict, test_cases: list[dict], results: list[dict]) -> Path:
    """Generate and save the retriever evaluation report."""

    # Step 1: Create report directory.
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Step 2: Prepare report metadata.
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": dataset_info["dataset_name"],
        "dataset_version": dataset_info["version"],
        "embedding_model": CONFIG["models"]["embeddings"]["model_name"],
        "judge_model": JUDGE_MODEL,
        "retriever": {
            "search_type": SEARCH_TYPE,
            "top_k": TOP_K,
            "fetch_k": FETCH_K,
            "lambda_mult": LAMBDA_MULT,
        },
        "metrics": {
            "contextual_precision": {"threshold": PRECISION_THRESHOLD},
            "contextual_recall": {"threshold": RECALL_THRESHOLD},
        },
        "total_test_cases": len(test_cases),
        "results": results,
    }

    # Step 3: Save JSON report.
    report_path = REPORT_DIR / "retriever_eval_results.json"

    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nReport saved: {report_path}")

    return report_path


# =============================================================================
# 6. EVALUATION SUMMARY
# =============================================================================

def print_evaluation_summary(results: list[dict], metrics: dict) -> None:
    """Print average metric scores and threshold pass counts."""

    print("\n" + "=" * 60)
    print("RETRIEVER EVALUATION SUMMARY")
    print("=" * 60)

    for name in metrics:

        threshold = THRESHOLDS[name]

        scores = [
            result[name]["score"]
            for result in results
            if isinstance(result.get(name), dict) and "score" in result[name]
        ]

        if scores:
            average_score = sum(scores) / len(scores)
            passed = sum(score >= threshold for score in scores)

            print(f"{name}: Average={average_score:.3f}, Passed={passed}/{len(scores)}, Threshold={threshold:.2f}")

        else:
            print(f"{name}: No successful scores.")

    print("=" * 60)


# =============================================================================
# 7. MAIN EXECUTION
# =============================================================================

def main() -> None:
    """Run the complete component-level retriever evaluation."""

    print("\nStarting Retriever Evaluation")
    print("=" * 60)

    # Step 1: Load and validate dataset.
    dataset_info, test_cases = load_dataset()

    print(f"Dataset: {dataset_info['dataset_name']}")
    print(f"Total test cases: {len(test_cases)}")

    # Step 2: Initialize embedding model.
    embeddings = ModelLoader().load_embeddings()

    # Step 3: Initialize shared DeepEval metrics.
    metrics = create_retriever_metrics()

    print(f"Initialized metrics: {list(metrics.keys())}")

    # Step 4: Initialize retriever cache and results.
    retriever_cache, results = {}, []

    # Step 5: Evaluate each test case.
    for item in test_cases:
        case_result = evaluate_test_case(item, embeddings, retriever_cache, metrics)
        results.append(case_result)

    # Step 6: Generate evaluation report.
    generate_report(dataset_info, test_cases, results)

    # Step 7: Print evaluation summary.
    print_evaluation_summary(results, metrics)

    print("\nRetriever Evaluation Completed.")


if __name__ == "__main__":
    main()


# =============================================================================
# WORKFLOW
# =============================================================================

# 1. Load evaluation_config.yaml.
# 2. Load and validate retriever_eval.json.
# 3. Initialize embeddings and shared DeepEval metrics.
# 4. Read index_id from each test case.
# 5. Load the corresponding FAISS index.
# 6. Retrieve relevant document chunks using configured MMR.
# 7. Evaluate Contextual Precision and Contextual Recall.
# 8. Save detailed results in JSON format.
# 9. Print the evaluation summary.


# =============================================================================
# ASCII FLOWCHART
# =============================================================================

#             evaluation_config.yaml
#                       |
#                       v
#              Load Configuration
#                       |
#                       v
#               Load Evaluation Dataset
#                       |
#                       v
#               Initialize Embeddings
#                       |
#                       v
#              Initialize DeepEval Metrics
#                       |
#                       v
#                  Read index_id
#                       |
#                       v
#                   Load FAISS
#                       |
#                       v
#                 Retrieve Chunks
#                       |
#                       v
#                  Create Test Case
#                       |
#                       v
#                  DeepEval + Groq
#                       |
#                +------+------+
#                |             |
#                v             v
#        Contextual        Contextual
#         Precision          Recall
#                |             |
#                +------+------+
#                       |
#                       v
#               Generate JSON Report
#                       |
#                       v
#              Print Evaluation Summary
#                       |
#                       v
#                      END
