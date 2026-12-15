
"""
Module: evaluate_generator.py

Purpose:
    Evaluate answer-generation quality using the existing
    ConversationalRAG pipeline and DeepEval metrics.

Metadata:
    Evaluation: Component-level Generator
    Dataset: generator_eval.json
    Index: Resolved dynamically using index_id
    LLM Judge: Groq - openai/gpt-oss-20b
    Framework: DeepEval

Evaluation Metrics:
    1. Faithfulness
    2. Answer Relevancy
    3. Answer Correctness
    4. Answer Completeness

Dependencies:
    - ConversationalRAG
    - DeepEvalGroqModel
    - generator_metrics
    - evaluation_config.yaml

Workflow:
    1. Load configuration and generator dataset.
    2. Initialize the corresponding RAG pipeline.
    3. Generate an answer for each question.
    4. Capture the actual retrieved context.
    5. Create DeepEval test cases.
    6. Evaluate using four metrics.
    7. Aggregate scores and save the report.
"""

# =============================================================================
# IMPORTS
# =============================================================================

import json
from datetime import datetime
from pathlib import Path

import yaml
from deepeval.test_case import LLMTestCase

from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG
from .generator_metrics import create_generator_metrics


# =============================================================================
# CONFIGURATION
# =============================================================================

# Step 1: Load project configuration.
ROOT = Path(__file__).resolve().parents[4]
CONFIG = yaml.safe_load((ROOT / "evaluation/config/evaluation_config.yaml").read_text(encoding="utf-8"))

DATASET_PATH = ROOT / CONFIG["datasets"]["component"]["generator"]
INDEX_DIR = ROOT / CONFIG["paths"]["indexes"]
REPORT_DIR = ROOT / CONFIG["paths"]["reports"] / "component/generator_reports"
REPORT_PATH = REPORT_DIR / "generator_eval_results.json"

THRESHOLDS = CONFIG["thresholds"]["component"]["generator"]
BLOCKED_OUTPUTS = {"hallucination evaluation failed."}


# =============================================================================
# DATASET LOADING
# =============================================================================

# Step 2: Load and validate all generator test cases.
def load_dataset():
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    test_cases = data.get("test_cases")

    if not isinstance(test_cases, list) or not test_cases:
        raise ValueError("Generator dataset must contain test_cases.")

    required = {"id", "input", "expected_output", "expected_facts", "index_id"}
    seen_ids = set()

    for case in test_cases:
        missing = required - case.keys()
        if missing:
            raise ValueError(f"Missing fields in {case.get('id', 'unknown')}: {missing}")
        if case["id"] in seen_ids:
            raise ValueError(f"Duplicate test case ID: {case['id']}")
        if not isinstance(case["expected_facts"], list):
            raise ValueError(f"expected_facts must be a list: {case['id']}")
        seen_ids.add(case["id"])

    return data


# =============================================================================
# RAG INITIALIZATION
# =============================================================================

# Step 3: Initialize the existing RAG pipeline with its FAISS index.
def initialize_rag(index_id):
    index_path = (INDEX_DIR / index_id).resolve()

    if not index_path.is_relative_to(INDEX_DIR.resolve()) or not index_path.is_dir():
        raise FileNotFoundError(f"Invalid FAISS index: {index_path}")

    rag = ConversationalRAG(session_id=f"generator_eval_{index_id}")
    rag.load_retriever_from_faiss(index_path=str(index_path), k=CONFIG["retriever"]["top_k"], search_type=CONFIG["retriever"]["search_type"], fetch_k=CONFIG["retriever"]["fetch_k"], lambda_mult=CONFIG["retriever"]["lambda_mult"])

    return rag


# =============================================================================
# TEST CASE CREATION
# =============================================================================

# Step 4: Create separate test cases for normal and completeness evaluation.
def create_test_cases(case, answer, context):
    common = {"input": case["input"], "actual_output": answer, "retrieval_context": [context]}

    main_case = LLMTestCase(**common, expected_output=case["expected_output"])
    completeness_case = LLMTestCase(**common, expected_output="\n".join(f"- {fact}" for fact in case["expected_facts"]))

    return main_case, completeness_case


# =============================================================================
# METRIC EVALUATION
# =============================================================================

# Step 5: Evaluate all four metrics and preserve individual metric errors.
def evaluate_metrics(test_cases, metrics):
    results = {}

    for name, metric in metrics.items():
        test_case = test_cases[1] if name == "completeness" else test_cases[0]

        try:
            metric.measure(test_case)
            results[name] = {"score": metric.score, "threshold": metric.threshold, "passed": metric.is_successful(), "reason": metric.reason}
        except Exception as error:
            results[name] = {"score": None, "threshold": metric.threshold, "passed": False, "error": str(error)}

    return results


# =============================================================================
# GENERATOR EVALUATION
# =============================================================================

# Step 6: Evaluate every test case and generate the consolidated report.
def evaluate_generator():
    dataset = load_dataset()
    test_cases = dataset["test_cases"]

    print(f"\nLoaded {len(test_cases)} generator test cases.")

    metrics = create_generator_metrics(THRESHOLDS)
    reports = []

    # Initialize one RAG pipeline per unique FAISS index.
    for index_id in dict.fromkeys(case["index_id"] for case in test_cases):
        rag = initialize_rag(index_id)

        for case in test_cases:
            if case["index_id"] != index_id:
                continue

            result = {"id": case["id"], "input": case["input"], "index_id": index_id}
            print(f"\nEvaluating: {case['id']}")

            try:
                # Generate answer and capture retrieved context.
                answer = rag.invoke(case["input"], chat_history=[])
                context = rag.last_retrieved_context or ""

                result.update({"actual_output": answer, "retrieved_context": context})

                if not context.strip():
                    result["status"] = "skipped_no_context"
                elif answer.strip().lower() in BLOCKED_OUTPUTS:
                    result["status"] = "blocked"
                else:
                    deepeval_cases = create_test_cases(case, answer, context)
                    result["metrics"] = evaluate_metrics(deepeval_cases, metrics)

                    scores = [item["score"] for item in result["metrics"].values() if item.get("score") is not None]
                    result["status"] = "completed" if len(scores) == len(metrics) else "partial" if scores else "error"

            except Exception as error:
                result.update({"status": "error", "error": str(error)})

            reports.append(result)
            print(f"{case['id']}: {result['status']}")

    # Step 7: Calculate aggregate scores using completed metric results.
    aggregate_scores = {}

    for metric_name in metrics:
        scores = [r["metrics"][metric_name]["score"] for r in reports if r.get("metrics", {}).get(metric_name, {}).get("score") is not None]
        aggregate_scores[metric_name] = round(sum(scores) / len(scores), 4) if scores else None

    # Step 8: Save the final evaluation report.
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "evaluation_name": "Generator Component Evaluation",
        "timestamp": datetime.now().isoformat(),
        "dataset": dataset.get("dataset_name"),
        "total_cases": len(test_cases),
        "completed": sum(r["status"] == "completed" for r in reports),
        "partial": sum(r["status"] == "partial" for r in reports),
        "skipped": sum(r["status"] == "skipped_no_context" for r in reports),
        "blocked": sum(r["status"] == "blocked" for r in reports),
        "errors": sum(r["status"] == "error" for r in reports),
        "aggregate_scores": aggregate_scores,
        "results": reports,
    }

    REPORT_PATH.write_text(json.dumps(report, indent=4, ensure_ascii=False), encoding="utf-8")

    # Step 9: Print evaluation summary.
    print("\n" + "=" * 55)
    print("GENERATOR EVALUATION SUMMARY")
    print("=" * 55)

    for name, score in aggregate_scores.items():
        print(f"{name}: {score:.4f}" if score is not None else f"{name}: N/A")

    print(f"\nCompleted: {report['completed']}/{report['total_cases']}")
    print(f"Partial: {report['partial']} | Skipped: {report['skipped']} | Blocked: {report['blocked']} | Errors: {report['errors']}")
    print(f"Report saved: {REPORT_PATH}")


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    evaluate_generator()


# =============================================================================
# WORKFLOW
# =============================================================================
# Dataset -> Configuration -> RAG -> FAISS -> Generate Answer
#         -> Capture Context -> DeepEval -> Aggregate -> JSON Report
#
# ASCII FLOWCHART:
#
#       [Generator Dataset]
#                |
#                v
#          [Load All Cases]
#                |
#                v
#           [Initialize RAG]
#                |
#                v
#          [FAISS Retrieval]
#                |
#                v
#          [Generate Answer]
#                |
#                v
#          [Capture Context]
#                |
#                v
#          [DeepEval Metrics]
#                |
#                v
#         [Aggregate Scores]
#                |
#                v
#           [JSON Report]
# =============================================================================
