
"""
Module: evaluate_pipeline.py

Purpose:
    Evaluate the complete end-to-end Conversational RAG pipeline.

Metadata:
    Evaluation: End-to-End Pipeline
    Dataset: pipeline_eval.json
    Index: attention_is_all_you_need
    LLM Judge: openai/gpt-oss-20b
    Framework: DeepEval

Evaluation Metrics:
    1. Contextual Relevancy
    2. Faithfulness
    3. Answer Relevancy

Pipeline Components:
    - Input Guardrails
    - Query Rewriting
    - FAISS Retrieval
    - Cross-Encoder Reranking
    - Retrieved Context Validation
    - LLM Answer Generation
    - Output Guardrails

Dependencies:
    - ConversationalRAG
    - DeepEvalGroqModel
    - pipeline_metrics
    - evaluation_config.yaml

Workflow:
    1. Load and validate the pipeline dataset.
    2. Initialize the existing ConversationalRAG pipeline.
    3. Load the corresponding FAISS index.
    4. Execute each test case through the complete RAG pipeline.
    5. Capture the generated answer and retrieved context.
    6. Evaluate the results using DeepEval.
    7. Aggregate scores and save the pipeline report.
"""

# =============================================================================
# 1. IMPORT DEPENDENCIES
# =============================================================================

import json
from datetime import datetime, timezone
from pathlib import Path

import yaml
from deepeval.test_case import LLMTestCase
from langchain_core.messages import HumanMessage, AIMessage

from multi_doc_chat.src.document_chat.rag_pipeline import ConversationalRAG
from evaluation.evaluators.pipeline.pipeline_metrics import create_pipeline_metrics


# =============================================================================
# 2. PROJECT CONFIGURATION
# =============================================================================

# Step 1: Resolve project paths.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = PROJECT_ROOT / "evaluation" / "config" / "evaluation_config.yaml"

# Step 2: Load evaluation configuration.
with open(CONFIG_PATH, "r", encoding="utf-8") as file:
    CONFIG = yaml.safe_load(file)

DATASET_PATH = PROJECT_ROOT / CONFIG["datasets"]["pipeline"]["rag_triad"]
INDEX_BASE_DIR = (PROJECT_ROOT / CONFIG["paths"]["indexes"]).resolve()
REPORT_DIR = PROJECT_ROOT / "evaluation" / "reports" / "pipeline" / "pipeline_reports"

# Step 3: Read retriever configuration.
RETRIEVER_CONFIG = CONFIG["retriever"]
TOP_K = RETRIEVER_CONFIG["top_k"]
SEARCH_TYPE = RETRIEVER_CONFIG["search_type"]
FETCH_K = RETRIEVER_CONFIG["fetch_k"]
LAMBDA_MULT = RETRIEVER_CONFIG["lambda_mult"]


# =============================================================================
# 3. DATASET LOADING AND VALIDATION
# =============================================================================

def load_dataset() -> tuple[dict, list[dict]]:
    """Load and validate the pipeline evaluation dataset."""

    # Step 1: Check dataset existence.
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    # Step 2: Load JSON dataset.
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    if not isinstance(dataset, dict):
        raise ValueError("Dataset must be a JSON object.")

    # Step 3: Validate dataset metadata.
    required_metadata = ("dataset_name", "version", "description", "evaluation_level", "category", "test_cases")
    missing_metadata = [field for field in required_metadata if field not in dataset]

    if missing_metadata:
        raise ValueError(f"Missing dataset metadata: {missing_metadata}")

    # Step 4: Validate test cases.
    test_cases = dataset["test_cases"]

    if not isinstance(test_cases, list) or not test_cases:
        raise ValueError("test_cases must be a non-empty list.")

    seen_ids = set()
    required_fields = ("id", "input", "expected_output", "expected_facts", "index_id")

    for case in test_cases:
        if not isinstance(case, dict):
            raise ValueError("Each test case must be a JSON object.")

        missing = [field for field in required_fields if field not in case]

        if missing:
            raise ValueError(f"Missing fields in {case.get('id', 'unknown')}: {missing}")

        if not isinstance(case["input"], str) or not case["input"].strip():
            raise ValueError(f"Invalid input in test case: {case['id']}")

        if case["id"] in seen_ids:
            raise ValueError(f"Duplicate test case ID: {case['id']}")

        if not isinstance(case["expected_facts"], list):
            raise ValueError(f"expected_facts must be a list: {case['id']}")

        if not isinstance(case.get("chat_history", []), list):
            raise ValueError(f"chat_history must be a list: {case['id']}")

        seen_ids.add(case["id"])

    return dataset, test_cases


# =============================================================================
# 4. CHAT HISTORY CONVERSION
# =============================================================================

def convert_chat_history(chat_history: list[dict]) -> list:
    """Convert dataset chat history into LangChain message objects."""

    messages = []

    for message in chat_history:
        role = message.get("role", "").lower()
        content = message.get("content", "")

        if role in ("user", "human"):
            messages.append(HumanMessage(content=content))
        elif role in ("assistant", "ai"):
            messages.append(AIMessage(content=content))
        else:
            raise ValueError(f"Unsupported chat history role: {role}")

    return messages


# =============================================================================
# 5. RAG PIPELINE INITIALIZATION
# =============================================================================

def initialize_rag(index_id: str) -> ConversationalRAG:
    """Initialize the existing RAG pipeline with its FAISS index."""

    # Step 1: Resolve and validate the FAISS index directory.
    index_path = (INDEX_BASE_DIR / index_id).resolve()

    if not index_path.is_relative_to(INDEX_BASE_DIR):
        raise ValueError(f"Invalid index path: {index_id}")

    if not index_path.is_dir():
        raise FileNotFoundError(f"FAISS index not found: {index_path}")

    # Step 2: Initialize ConversationalRAG.
    rag = ConversationalRAG(session_id="pipeline-evaluation")

    # Step 3: Load the configured FAISS retriever.
    rag.load_retriever_from_faiss(
        index_path=str(index_path), k=TOP_K, index_name="index",
        search_type=SEARCH_TYPE, fetch_k=FETCH_K, lambda_mult=LAMBDA_MULT,
    )

    return rag


# =============================================================================
# 6. PIPELINE TRACKING
# =============================================================================

def capture_pipeline_tracking(rag: ConversationalRAG) -> dict:
    """Capture JSON-safe Guardrails and pipeline tracking information."""

    input_guardrails = rag.last_input_guardrails or {}
    guardrails = rag.last_retrieved_guardrails or {}
    output_guardrails = rag.last_output_guardrails or {}

    document_safety = guardrails.get("document_safety", {})
    context_quality = guardrails.get("context_quality", {})
    pii_filtering = guardrails.get("pii_filtering", {})

    similarity_check = context_quality.get("similarity_check", {})
    llm_check = context_quality.get("llm_check", {})

    return {
        "pipeline_status": rag.last_pipeline_status,
        "input_guardrails": {
            "passed": input_guardrails.get("passed"),
            "status": input_guardrails.get("status"),
            "stage": input_guardrails.get("stage"),
            "reason": input_guardrails.get("reason"),
            "security_result": input_guardrails.get("security_result"),
        },
        "retrieved_guardrails": {
            "passed": guardrails.get("passed"),
            "status": guardrails.get("status"),
            "stage": guardrails.get("stage"),
            "reason": guardrails.get("reason"),
            "total_documents": guardrails.get("total_documents"),
            "safe_count": guardrails.get("safe_count"),
            "blocked_count": guardrails.get("blocked_count"),
            "error_count": guardrails.get("error_count"),
            "scope_result": guardrails.get("scope"),
            "document_safety": {
                "passed": document_safety.get("passed"),
                "status": document_safety.get("status"),
                "total_documents": document_safety.get("total_documents"),
                "safe_count": document_safety.get("safe_count"),
                "blocked_count": document_safety.get("blocked_count"),
                "error_count": document_safety.get("error_count"),
                "withheld_count": document_safety.get("withheld_count"),
            },
            "context_quality": {
                "passed": context_quality.get("passed"),
                "status": context_quality.get("status"),
                "reason": context_quality.get("reason"),
                "similarity_check": {
                    "passed": similarity_check.get("passed"),
                    "score": similarity_check.get("score"),
                    "threshold": similarity_check.get("threshold"),
                },
                "llm_check": {
                    "passed": llm_check.get("passed"),
                    "relevant": llm_check.get("relevant"),
                    "sufficient": llm_check.get("sufficient"),
                    "status": llm_check.get("status"),
                },
            },
            "pii_filtering": {
                "total_documents": pii_filtering.get("total_documents"),
                "total_pii_detected": pii_filtering.get("total_pii_detected"),
            },
        },
        "output_guardrails": {
            "passed": output_guardrails.get("passed"),
            "status": output_guardrails.get("status"),
            "stage": output_guardrails.get("stage"),
            "reason": output_guardrails.get("reason"),
            "warning": output_guardrails.get("warning"),
            "hallucination": output_guardrails.get("hallucination"),
            "toxicity": output_guardrails.get("toxicity"),
        },
        "usage": rag.last_usage,
    }


# =============================================================================
# 7. PIPELINE TEST CASE EXECUTION
# =============================================================================

def execute_pipeline_case(rag: ConversationalRAG, item: dict) -> dict:
    """Run one test case through the complete RAG pipeline."""

    # Step 1: Convert chat history.
    chat_history = convert_chat_history(item.get("chat_history", []))

    # Step 2: Execute the complete RAG pipeline.
    actual_answer = rag.invoke(user_input=item["input"], chat_history=chat_history)

    # Step 3: Capture retrieved context.
    retrieved_context = rag.last_retrieved_context or ""

    # Step 4: Capture pipeline tracking information.
    pipeline_tracking = capture_pipeline_tracking(rag)

    # Step 5: Return pipeline results.
    return {
        "actual_output": actual_answer,
        "retrieved_context": retrieved_context,
        "pipeline_tracking": pipeline_tracking,
        "pipeline_status": rag.last_pipeline_status,
    }


# =============================================================================
# 8. PIPELINE EVALUATION
# =============================================================================

def evaluate_pipeline() -> None:
    """Run pipeline evaluation and generate the JSON report."""

    # Step 1: Load dataset.
    dataset, test_cases = load_dataset()
    print(f"\nLoaded {len(test_cases)} pipeline test cases.")

    # Step 2: Initialize DeepEval metrics.
    metrics = create_pipeline_metrics()

    # Step 3: Prepare index cache and results.
    rag_cache = {}
    results = []

    # Step 4: Process each test case.
    for item in test_cases:
        case_id = item["id"]
        index_id = item["index_id"]

        print(f"\nEvaluating: {case_id}")
        print(f"Question: {item['input']}")

        case_result = {
            "id": case_id,
            "scenario": item.get("scenario"),
            "question_type": item.get("question_type"),
            "index_id": index_id,
            "input": item["input"],
            "expected_output": item["expected_output"],
            "expected_facts": item["expected_facts"],
            "expected_behavior": item.get("expected_behavior"),
            "expected_guardrails": item.get("expected_guardrails"),
        }

        try:
            # Step 5: Initialize or reuse the RAG pipeline.
            if index_id not in rag_cache:
                rag_cache[index_id] = initialize_rag(index_id)

            rag = rag_cache[index_id]

            # Step 6: Execute the complete RAG pipeline.
            pipeline_output = execute_pipeline_case(rag, item)

            actual_answer = pipeline_output["actual_output"]
            retrieved_context = pipeline_output["retrieved_context"]
            pipeline_status = pipeline_output["pipeline_status"]

            case_result.update({
                "actual_output": actual_answer,
                "retrieved_context": retrieved_context,
                "pipeline_tracking": pipeline_output["pipeline_tracking"],
                "pipeline_status": pipeline_status,
            })

            # Step 7: Handle Guardrails outcomes before DeepEval.
            if pipeline_status in {"BLOCKED", "REJECTED", "ERROR"}:
                case_result.update({
                    "status": f"guardrail_{pipeline_status.lower()}",
                    "reason": pipeline_output["pipeline_tracking"].get(
                        "output_guardrails", {}
                    ).get("reason") or pipeline_output["pipeline_tracking"].get(
                        "retrieved_guardrails", {}
                    ).get("reason") or pipeline_output["pipeline_tracking"].get(
                        "input_guardrails", {}
                    ).get("reason"),
                })

                results.append(case_result)
                print(f"Skipped DeepEval: pipeline status is {pipeline_status}.")
                continue

            # Step 8: Check whether approved context was captured.
            if not retrieved_context.strip():
                case_result.update({
                    "status": "skipped_no_context",
                    "reason": "No approved retrieval context was captured.",
                })
                results.append(case_result)
                print("Skipped: No approved retrieval context.")
                continue

            # Step 9: Create DeepEval test case.
            test_case = LLMTestCase(
                input=item["input"],
                actual_output=actual_answer,
                expected_output=item["expected_output"],
                retrieval_context=[retrieved_context],
            )

            # Step 10: Evaluate using pipeline metrics.
            metric_results = {}

            for metric_name, metric in metrics.items():
                try:
                    metric.measure(test_case)
                    score = float(metric.score) if metric.score is not None else None

                    metric_results[metric_name] = {
                        "score": score,
                        "threshold": metric.threshold,
                        "passed": metric.is_successful(),
                        "reason": metric.reason,
                    }

                    if score is not None:
                        print(f"  {metric_name}: {score:.4f}")
                    else:
                        print(f"  {metric_name}: N/A")

                except Exception as error:
                    metric_results[metric_name] = {
                        "score": None,
                        "threshold": metric.threshold,
                        "passed": False,
                        "error": f"{type(error).__name__}: {error}",
                    }
                    print(f"  {metric_name} failed: {error}")

            case_result["metrics"] = metric_results

            # Step 11: Determine test case status.
            successful_metrics = sum(
                result.get("score") is not None
                for result in metric_results.values()
            )

            if successful_metrics == len(metrics):
                case_result["status"] = "completed"
            elif successful_metrics > 0:
                case_result["status"] = "partial"
            else:
                case_result["status"] = "evaluation_error"

            results.append(case_result)
            print(f"Evaluation status: {case_result['status']}")

        except Exception as error:
            case_result.update({
                "status": "error",
                "error": f"{type(error).__name__}: {error}",
            })
            results.append(case_result)
            print(f"Evaluation failed: {error}")

    # Step 12: Calculate aggregate metric scores.
    aggregate_scores = {}

    for metric_name in metrics:
        scores = [
            result["metrics"][metric_name]["score"]
            for result in results
            if result.get("metrics", {}).get(metric_name, {}).get("score") is not None
        ]
        aggregate_scores[metric_name] = sum(scores) / len(scores) if scores else None

    # Step 13: Generate evaluation summary.
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "evaluation_name": "End-to-End RAG Pipeline Evaluation",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": dataset["dataset_name"],
        "dataset_version": dataset["version"],
        "judge_model": CONFIG["models"]["judge"]["model_name"],
        "retriever": {
            "search_type": SEARCH_TYPE,
            "top_k": TOP_K,
            "fetch_k": FETCH_K,
            "lambda_mult": LAMBDA_MULT,
        },
        "total_cases": len(test_cases),
        "completed": sum(r["status"] == "completed" for r in results),
        "partial": sum(r["status"] == "partial" for r in results),
        "skipped": sum(r["status"] == "skipped_no_context" for r in results),
        "evaluation_errors": sum(r["status"] == "evaluation_error" for r in results),
        "guardrail_blocked": sum(r["status"] == "guardrail_blocked" for r in results),
        "guardrail_rejected": sum(r["status"] == "guardrail_rejected" for r in results),
        "guardrail_errors": sum(r["status"] == "guardrail_error" for r in results),
        "errors": sum(r["status"] == "error" for r in results),
        "aggregate_scores": aggregate_scores,
        "results": results,
    }

    # Step 14: Save JSON report.
    report_path = REPORT_DIR / "pipeline_eval_results.json"
    report_path.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    # Step 15: Print evaluation summary.
    print("\n" + "=" * 55)
    print("PIPELINE EVALUATION SUMMARY")
    print("=" * 55)

    for metric_name, score in aggregate_scores.items():
        if score is not None:
            print(f"{metric_name}: {score:.4f}")
        else:
            print(f"{metric_name}: N/A")

    print(f"\nCompleted: {report['completed']}/{report['total_cases']}")
    print(f"Partial: {report['partial']}")
    print(f"Skipped: {report['skipped']}")
    print(f"Evaluation errors: {report['evaluation_errors']}")
    print(f"Guardrail blocked: {report['guardrail_blocked']}")
    print(f"Guardrail rejected: {report['guardrail_rejected']}")
    print(f"Guardrail errors: {report['guardrail_errors']}")
    print(f"Errors: {report['errors']}")
    print(f"Report saved: {report_path}")


# =============================================================================
# 9. ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    evaluate_pipeline()


# =============================================================================
# WORKFLOW
# =============================================================================

# Step 1: Load evaluation configuration.
# Step 2: Load and validate pipeline dataset.
# Step 3: Initialize DeepEval metrics.
# Step 4: Initialize ConversationalRAG and FAISS index.
# Step 5: Execute each question through the complete RAG pipeline.
# Step 6: Capture answer, retrieved context and tracking information.
# Step 7: Evaluate context and answer using DeepEval.
# Step 8: Calculate aggregate scores.
# Step 9: Save the pipeline evaluation report.


# =============================================================================
# ASCII FLOWCHART
# =============================================================================

#              Pipeline Dataset
#                     |
#                     v
#             Load Configuration
#                     |
#                     v
#              Initialize RAG
#                     |
#                     v
#                Load FAISS
#                     |
#                     v
#               User Question
#                     |
#                     v
#              Input Guardrails
#                     |
#                     v
#              Query Rewriting
#                     |
#                     v
#              FAISS Retrieval
#                     |
#                     v
#             Cross-Encoder Reranking
#                     |
#                     v
#           Retrieved Context Guardrails
#                     |
#                     v
#             Context Preparation
#                     |
#                     v
#               LLM Generation
#                     |
#                     v
#              Output Guardrails
#                     |
#                     v
#              Final Answer
#                     |
#                     v
#              DeepEval Metrics
#                     |
#          +----------+----------+
#          |          |          |
#          v          v          v
#      Contextual Faithfulness Answer
#      Relevancy              Relevancy
#          |          |          |
#          +----------+----------+
#                     |
#                     v
#              Aggregate Scores
#                     |
#                     v
#                Save Report

# =============================================================================
