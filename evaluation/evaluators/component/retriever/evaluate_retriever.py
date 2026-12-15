
"""
Module: evaluate_retriever.py
Purpose: Evaluate FAISS retrieval quality using DeepEval metrics.

Metadata:
    Evaluation: Component-level Retriever
    Metrics: Contextual Precision, Contextual Recall
    Judge: Groq - openai/gpt-oss-20b
    Retrieval: FAISS + MMR

Workflow:
    1. Load and validate the evaluation dataset.
    2. Resolve dedicated FAISS indexes using index_id.
    3. Retrieve relevant chunks for each question.
    4. Evaluate retrieval using DeepEval and Groq.
    5. Generate and save the evaluation report.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from deepeval.metrics import ContextualPrecisionMetric, ContextualRecallMetric
from deepeval.test_case import LLMTestCase
from langchain_community.vectorstores import FAISS

from evaluation.judges.deepeval_groq_model import DeepEvalGroqModel
from multi_doc_chat.utils.model_loader import ModelLoader


# 1. PROJECT CONFIGURATION

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATASET_PATH = PROJECT_ROOT / "evaluation" / "datasets" / "component" / "retriever" / "retriever_eval.json"
INDEX_BASE_DIR = PROJECT_ROOT / "evaluation" / "fixtures" / "test_indexes"
REPORT_DIR = PROJECT_ROOT / "evaluation" / "reports" / "component" / "retriever_reports"

TOP_K, FETCH_K, LAMBDA_MULT, THRESHOLD = 3, 10, 0.5, 0.7


# 2. DATASET LOADING AND VALIDATION

def load_dataset() -> tuple[dict, list[dict]]:
    """Load and validate the retriever evaluation dataset."""

    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    if not isinstance(dataset, dict):
        raise ValueError("Dataset must be a JSON object.")

    required = ("dataset_name", "version", "description", "evaluation_level", "category", "test_cases", "workflow", "flowchart")
    missing = [field for field in required if field not in dataset]
    if missing:
        raise ValueError(f"Missing dataset metadata: {missing}")

    cases = dataset["test_cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("test_cases must be a non-empty list.")

    seen_ids = set()
    for item in cases:
        if not isinstance(item, dict):
            raise ValueError("Each test case must be a JSON object.")

        for field in ("id", "input", "expected_output", "index_id"):
            if not item.get(field):
                raise ValueError(f"Missing '{field}' in test case: {item}")

        if item["id"] in seen_ids:
            raise ValueError(f"Duplicate test case ID: {item['id']}")

        if not isinstance(item["input"], str):
            raise ValueError(f"Invalid input in test case: {item['id']}")

        seen_ids.add(item["id"])

    return dataset, cases


# 3. FAISS INDEX LOADING

def load_retriever(index_id: str, embeddings, cache: dict):
    """Load a dedicated FAISS index and reuse it through caching."""

    if not isinstance(index_id, str) or not index_id.strip():
        raise ValueError("Invalid index_id.")

    index_path = (INDEX_BASE_DIR / index_id).resolve()

    if not index_path.is_relative_to(INDEX_BASE_DIR.resolve()):
        raise ValueError(f"Invalid index path: {index_id}")

    if index_id not in cache:
        if not index_path.is_dir():
            raise FileNotFoundError(f"Index not found: {index_path}")

        for filename in ("index.faiss", "index.pkl"):
            if not (index_path / filename).is_file():
                raise FileNotFoundError(f"Missing index file: {filename}")

        vectorstore = FAISS.load_local(str(index_path), embeddings, index_name="index", allow_dangerous_deserialization=True)
        cache[index_id] = vectorstore.as_retriever(search_type="mmr", search_kwargs={"k": TOP_K, "fetch_k": FETCH_K, "lambda_mult": LAMBDA_MULT})

        print(f"Loaded FAISS index: {index_id}")

    return cache[index_id]


# 4. RETRIEVER EVALUATION

def main() -> None:
    """Run retrieval evaluation and generate the JSON report."""

    dataset_info, test_cases = load_dataset()
    embeddings = ModelLoader().load_embeddings()
    judge = DeepEvalGroqModel(model_name="openai/gpt-oss-20b")

    metrics = {
        "contextual_precision": ContextualPrecisionMetric(threshold=THRESHOLD, model=judge, include_reason=True),
        "contextual_recall": ContextualRecallMetric(threshold=THRESHOLD, model=judge, include_reason=True),
    }

    retriever_cache, results = {}, []

    for item in test_cases:
        print(f"\nEvaluating {item['id']}: {item['input']}")

        case_result = {"id": item["id"], "input": item["input"], "index_id": item["index_id"], "document": item.get("document")}

        try:
            retriever = load_retriever(item["index_id"], embeddings, retriever_cache)
            documents = retriever.invoke(item["input"])
            contexts = [doc.page_content for doc in documents]

            case_result.update({"retrieved_chunks": len(contexts), "retrieved_context": contexts})

            if not contexts:
                raise ValueError("Retriever returned no documents.")

            # Reference answer is a proxy because this evaluates retrieval only.
            test_case = LLMTestCase(input=item["input"], actual_output=item["expected_output"], expected_output=item["expected_output"], retrieval_context=contexts)

            for name, metric in metrics.items():
                try:
                    metric.measure(test_case)
                    score = float(metric.score)
                    case_result[name] = {"score": score, "passed": score >= THRESHOLD, "reason": getattr(metric, "reason", None)}
                    print(f"  {name}: {score:.3f}")
                except Exception as exc:
                    case_result[name] = {"error": f"{type(exc).__name__}: {exc}"}
                    print(f"  {name} failed: {exc}")

        except Exception as exc:
            case_result["error"] = f"{type(exc).__name__}: {exc}"
            print(f"  Test case failed: {exc}")

        results.append(case_result)

    # 5. REPORT GENERATION

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": dataset_info["dataset_name"],
        "dataset_version": dataset_info["version"],
        "embedding_model": "Configured by ModelLoader",
        "judge_model": judge.get_model_name(),
        "retriever": {"search_type": "mmr", "top_k": TOP_K, "fetch_k": FETCH_K, "lambda_mult": LAMBDA_MULT},
        "threshold": THRESHOLD,
        "total_test_cases": len(test_cases),
        "results": results,
    }

    report_path = REPORT_DIR / "retriever_eval_results.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nReport saved: {report_path}")

    # 6. EVALUATION SUMMARY

    for name in metrics:
        scores = [r[name]["score"] for r in results if isinstance(r.get(name), dict) and "score" in r[name]]
        if scores:
            passed = sum(score >= THRESHOLD for score in scores)
            print(f"{name}: Average={sum(scores) / len(scores):.3f}, Passed={passed}/{len(scores)}")
        else:
            print(f"{name}: No successful scores.")


if __name__ == "__main__":
    main()


# WORKFLOW
# 1. Load and validate dataset.
# 2. Resolve index_id and load the dedicated FAISS index.
# 3. Retrieve relevant document chunks.
# 4. Evaluate contextual precision and recall using Groq.
# 5. Save detailed results and summary metrics.

# ASCII FLOWCHART
#
#       Evaluation Dataset
#               |
#               v
#         Read index_id
#               |
#               v
#         Load FAISS Index
#               |
#               v
#         Retrieve Chunks
#               |
#               v
#        DeepEval + Groq
#               |
#          +----+----+
#          |         |
#          v         v
#       Precision  Recall
#          |         |
#          +----+----+
#               |
#               v
#        Generate Report
#               |
#               v
#              END
