
"""
Module: pipeline_metrics.py

Purpose:
    Create DeepEval metrics for evaluating the complete RAG pipeline.

Metadata:
    Evaluation: End-to-End Pipeline
    Framework: DeepEval
    Judge Provider: Groq
    Judge Model: openai/gpt-oss-20b

Evaluation Metrics:
    1. Contextual Relevancy
    2. Faithfulness
    3. Answer Relevancy

Dependencies:
    - DeepEval
    - DeepEvalGroqModel
    - evaluation_config.yaml

Workflow:
    1. Load pipeline evaluation thresholds.
    2. Initialize the configured Groq judge.
    3. Create pipeline evaluation metrics.
    4. Return metrics to evaluate_pipeline.py.
"""

from pathlib import Path

import yaml

from deepeval.metrics import (
    ContextualRelevancyMetric,
    FaithfulnessMetric,
    AnswerRelevancyMetric,
)

from evaluation.judges.deepeval_groq_model import DeepEvalGroqModel


# =============================================================================
# 1. CONFIGURATION
# =============================================================================

# Step 1: Resolve the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[3]

CONFIG_PATH = PROJECT_ROOT / "evaluation" / "config" / "evaluation_config.yaml"


# Step 2: Load evaluation configuration.
with open(CONFIG_PATH, "r", encoding="utf-8") as file:
    CONFIG = yaml.safe_load(file)


# =============================================================================
# 2. PIPELINE METRIC INITIALIZATION
# =============================================================================


def create_pipeline_metrics(thresholds: dict | None = None) -> dict:
    """
    Initialize synchronous DeepEval metrics for end-to-end RAG evaluation.

    Args:
        thresholds: Optional metric-specific thresholds.

    Returns:
        Dictionary containing initialized DeepEval metrics.
    """

    # Step 1: Load configured thresholds.
    configured_thresholds = CONFIG["thresholds"]["pipeline"]
    thresholds = configured_thresholds if thresholds is None else thresholds

    metric_thresholds = {
        "contextual_relevancy": thresholds.get("contextual_relevancy", 0.7),
        "faithfulness": thresholds.get("faithfulness", 0.7),
        "answer_relevancy": thresholds.get("answer_relevancy", 0.7),
    }

    # Step 2: Initialize the Groq judge.
    judge_config = CONFIG["models"]["judge"]

    if judge_config["provider"].lower() != "groq":
        raise ValueError("Pipeline evaluation currently requires Groq.")

    judge = DeepEvalGroqModel(model_name=judge_config["model_name"])

    # Step 3: Create metrics with asynchronous execution disabled.
    metrics = {
        "contextual_relevancy": ContextualRelevancyMetric(
            threshold=metric_thresholds["contextual_relevancy"],
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
        "faithfulness": FaithfulnessMetric(
            threshold=metric_thresholds["faithfulness"],
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
        "answer_relevancy": AnswerRelevancyMetric(
            threshold=metric_thresholds["answer_relevancy"],
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
    }

    return metrics


# =============================================================================
# WORKFLOW
# =============================================================================
#
# Step 1: Load evaluation_config.yaml.
# Step 2: Read pipeline metric thresholds.
# Step 3: Initialize the Groq judge.
# Step 4: Create Contextual Relevancy, Faithfulness and Answer Relevancy.
# Step 5: Return metrics to the pipeline evaluator.
#
# =============================================================================
# ASCII FLOWCHART
# =============================================================================
#
#       evaluation_config.yaml
#                 |
#                 v
#        Read Pipeline Thresholds
#                 |
#                 v
#          Initialize Groq Judge
#                 |
#                 v
#           Create Metrics
#                 |
#        +--------+--------+
#        |        |        |
#        v        v        v
#    Contextual Faithfulness Answer
#    Relevancy              Relevancy
#        |        |        |
#        +--------+--------+
#                 |
#                 v
#        Return Metrics Dictionary
#
# =============================================================================
