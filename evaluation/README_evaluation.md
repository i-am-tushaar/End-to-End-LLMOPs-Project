# Evaluation Framework

## 1. Purpose

This module provides a structured evaluation framework for the End-to-End Multi-Document RAG application.

It evaluates individual components, the complete RAG pipeline, and application-level performance, quality, and safety.

## 2. Evaluation Levels

### Level 1: Component Evaluation

Evaluates individual RAG components independently.

- Retriever: Contextual Precision and Contextual Recall.
- Generator: Faithfulness and Answer Relevancy.

### Level 2: Pipeline Evaluation

Evaluates the complete RAG pipeline using RAG Triad metrics.

- Contextual Relevancy
- Faithfulness
- Answer Relevancy

### Level 3: Application Evaluation

Evaluates application behavior across three categories:

- Operations: Latency, execution time, errors and performance.
- Quality: Correctness, completeness and response quality.
- Safety: Input validation, prompt injection, PII, toxicity, scope validation and output safety.

## 3. Directory Responsibilities

| Directory | Responsibility |
|---|---|
| config | Evaluation configuration and thresholds |
| datasets | Evaluation test cases and expected results |
| test_documents | Source documents for evaluation |
| test_indexes | Dedicated evaluation FAISS indexes |
| scripts | Index creation and verification scripts |
| evaluators | Evaluation implementations |
| judges | Custom DeepEval Groq judge |
| utils | Reusable evaluation utilities |
| reports | Evaluation results and reports |

## 4. Evaluation Workflow

1. Prepare evaluation documents.
2. Build dedicated FAISS indexes.
3. Prepare evaluation datasets.
4. Run component evaluation.
5. Run complete RAG pipeline evaluation.
6. Run application evaluation.
7. Generate and analyze evaluation reports.
8. Optimize components based on evaluation results.

## 5. Technology Stack

- Python
- LangChain
- FAISS
- DeepEval
- Groq LLM
- Hugging Face Embeddings
- Pytest

## 6. Important Notes

- Evaluation indexes are separate from runtime indexes.
- Existing application modules are reused wherever possible.
- The configured Groq judge is shared across evaluations.
- Evaluation datasets are maintained independently by category.
- Evaluation results are stored separately by evaluation level.

## 7. Expected Outcome

A repeatable evaluation framework that measures retrieval performance, generation quality, RAG pipeline reliability, application behavior and safety.
