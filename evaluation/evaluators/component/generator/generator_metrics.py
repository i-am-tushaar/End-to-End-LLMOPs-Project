
"""
Module: generator_metrics.py

Purpose:
    Define DeepEval metrics for generator component evaluation.

Metadata:
    Metrics:
        1. Faithfulness
        2. Answer Relevancy
        3. Answer Correctness
        4. Answer Completeness

    Judge: Groq - openai/gpt-oss-20b

Workflow:
    1. Initialize one shared Groq judge.
    2. Create four evaluation metrics.
    3. Apply thresholds from evaluation_config.yaml.
    4. Return the metrics dictionary.
"""

# ============================================================
# 1. IMPORT DEPENDENCIES
# ============================================================

import yaml
from pathlib import Path

from deepeval.metrics import (
    FaithfulnessMetric,
    AnswerRelevancyMetric,
    GEval,
)

from deepeval.test_case import LLMTestCaseParams

from evaluation.judges.deepeval_groq_model import DeepEvalGroqModel


# ============================================================
# 2. CREATE GENERATOR METRICS
# ============================================================

def create_generator_metrics(thresholds: dict | None = None):
    """Create generator evaluation metrics using one Groq judge."""

    # Load evaluation configuration.
    config_path = Path("evaluation/config/evaluation_config.yaml")
    
    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    thresholds = thresholds or config["thresholds"]["component"]["generator"]

    # Step 1: Initialize one shared judge.
    judge_config = config["models"]["judge"]
    judge = DeepEvalGroqModel(
        model_name=judge_config["model_name"],
        temperature=judge_config["temperature"]
    )

    # Step 2: Evaluate factual support from retrieved context.
    faithfulness = FaithfulnessMetric(
        threshold=thresholds.get("faithfulness", 0.7),
        model=judge,
        include_reason=True,
        async_mode=False,
    )

    # Step 3: Evaluate whether the answer addresses the question.
    answer_relevancy = AnswerRelevancyMetric(
        threshold=thresholds.get("answer_relevancy", 0.7),
        model=judge,
        include_reason=True,
        async_mode=False,
    )

    # Step 4: Evaluate factual correctness against the expected answer.
    correctness = GEval(
        name="Answer Correctness",
        criteria=(
            "Evaluate whether the actual answer is factually correct "
            "compared with the expected answer. Penalize incorrect "
            "claims, factual contradictions, and unsupported statements."
        ),
        evaluation_params=[
            LLMTestCaseParams.INPUT,
            LLMTestCaseParams.ACTUAL_OUTPUT,
            LLMTestCaseParams.EXPECTED_OUTPUT,
        ],
        threshold=thresholds.get("correctness", 0.7),
        model=judge,
        async_mode=False,
    )

    # Step 5: Evaluate coverage of important expected information.
    completeness = GEval(
        name="Answer Completeness",
        criteria=(
            "Evaluate how completely the actual answer covers the "
            "important information present in the expected answer. "
            "Identify important missing facts or explanations. "
            "Penalize incomplete coverage. Do not reward unsupported "
            "or incorrect information."
        ),
        evaluation_params=[
            LLMTestCaseParams.INPUT,
            LLMTestCaseParams.ACTUAL_OUTPUT,
            LLMTestCaseParams.EXPECTED_OUTPUT,
        ],
        threshold=thresholds.get("completeness", 0.7),
        model=judge,
        async_mode=False,
    )

    # Step 6: Return all metrics.
    return {
        "faithfulness": faithfulness,
        "answer_relevancy": answer_relevancy,
        "correctness": correctness,
        "completeness": completeness,
    }


# ============================================================
# WORKFLOW
# ============================================================

# YAML Thresholds
#       |
#       v
# Shared Groq Judge
#       |
#       v
# +--------------------+
# | Faithfulness       |
# | Answer Relevancy   |
# | Correctness        |
# | Completeness       |
# +--------------------+
#       |
#       v
# Metrics Dictionary
