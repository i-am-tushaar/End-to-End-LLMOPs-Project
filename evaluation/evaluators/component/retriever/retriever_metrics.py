
"""
Module: retriever_metrics.py

Purpose:
    Initialize DeepEval metrics for evaluating retrieval quality.

Metadata:
    Evaluation: Component-level Retriever
    Framework: DeepEval
    LLM Judge: Groq - openai/gpt-oss-20b

Evaluation Metrics:
    1. Contextual Precision
    2. Contextual Recall

Configuration:
    - evaluation/config/evaluation_config.yaml

Dependencies:
    - DeepEval
    - DeepEvalGroqModel
    - PyYAML

Workflow:
    1. Load evaluation configuration.
    2. Read Groq judge settings.
    3. Read retriever metric thresholds.
    4. Initialize one shared Groq judge.
    5. Create Contextual Precision and Recall metrics.
    6. Return initialized metrics.
"""

from pathlib import Path

import yaml

from deepeval.metrics import (
    ContextualPrecisionMetric,
    ContextualRecallMetric,
)

from evaluation.judges.deepeval_groq_model import DeepEvalGroqModel


# =============================================================================
# 1. CONFIGURATION
# =============================================================================

# Step 1: Resolve project root.
PROJECT_ROOT = Path(__file__).resolve().parents[4]

# Step 2: Define evaluation configuration path.
CONFIG_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "config"
    / "evaluation_config.yaml"
)


# =============================================================================
# 2. LOAD EVALUATION CONFIGURATION
# =============================================================================

def load_evaluation_config() -> dict:
    """Load the central evaluation configuration."""

    # Step 1: Check configuration file.
    if not CONFIG_PATH.is_file():
        raise FileNotFoundError(
            f"Evaluation configuration not found: {CONFIG_PATH}"
        )

    # Step 2: Read YAML configuration.
    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    # Step 3: Validate configuration.
    if not isinstance(config, dict):
        raise ValueError(
            "Evaluation configuration must be a YAML mapping."
        )

    return config


# =============================================================================
# 3. CREATE RETRIEVER METRICS
# =============================================================================

def create_retriever_metrics(
    thresholds: dict | None = None,
) -> dict:
    """
    Initialize DeepEval metrics for retriever evaluation.

    Args:
        thresholds:
            Optional custom metric thresholds.
            If not provided, thresholds are loaded from YAML.

    Returns:
        Dictionary containing initialized DeepEval metrics.
    """

    # Step 1: Load evaluation configuration.
    config = load_evaluation_config()

    # Step 2: Read judge configuration.
    judge_config = config["models"]["judge"]

    provider = judge_config["provider"]
    model_name = judge_config["model_name"]
    temperature = judge_config.get("temperature", 0.0)

    # Step 3: Validate judge provider.
    if provider.lower() != "groq":
        raise ValueError(
            f"Unsupported judge provider: {provider}. "
            "This evaluator currently uses Groq."
        )

    # Step 4: Read retriever thresholds.
    if thresholds is None:
        thresholds = config["thresholds"]["component"]["retriever"]

    precision_threshold = thresholds["contextual_precision"]
    recall_threshold = thresholds["contextual_recall"]

    # Step 5: Read report configuration.
    include_reason = config.get(
        "reports", {}
    ).get("include_reason", True)

    # Step 6: Initialize one shared Groq judge.
    judge = DeepEvalGroqModel(
        model_name=model_name,
        temperature=temperature,
    )

    # Step 7: Initialize DeepEval metrics.
    metrics = {
        "contextual_precision": ContextualPrecisionMetric(
            threshold=precision_threshold,
            model=judge,
            include_reason=include_reason,
        ),

        "contextual_recall": ContextualRecallMetric(
            threshold=recall_threshold,
            model=judge,
            include_reason=include_reason,
        ),
    }

    return metrics


# =============================================================================
# WORKFLOW
# =============================================================================
#
# Step 1: Load evaluation_config.yaml.
# Step 2: Read Groq judge model settings.
# Step 3: Read contextual precision and recall thresholds.
# Step 4: Initialize one shared Groq judge.
# Step 5: Create both DeepEval metrics.
# Step 6: Return metrics to evaluate_retriever.py.
#
# =============================================================================
# ASCII FLOWCHART
# =============================================================================
#
#          evaluation_config.yaml
#                    |
#                    v
#           Load Configuration
#                    |
#          +---------+---------+
#          |                   |
#          v                   v
#      Judge Config       Threshold Config
#          |                   |
#          v                   v
#       Groq Judge       Metric Thresholds
#          |                   |
#          +---------+---------+
#                    |
#                    v
#             DeepEval Metrics
#                    |
#             +------+------+
#             |             |
#             v             v
#        Contextual      Contextual
#        Precision        Recall
#             |             |
#             +------+------+
#                    |
#                    v
#              Return Metrics
#
# =============================================================================
