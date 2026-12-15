# Retriever Component Evaluation

## 1. Overview

The Retriever Component Evaluation measures the quality of document retrieval in the RAG pipeline.

It uses FAISS with Maximal Marginal Relevance (MMR) to retrieve document chunks and DeepEval to evaluate the retrieved context.

**Evaluation level:** Component-level Retriever  
**Dataset:** `retriever_eval.json`  
**Vector store:** FAISS  
**Retrieval strategy:** MMR  
**Embedding model:** `sentence-transformers/all-MiniLM-L6-v2` (configured through `ModelLoader`)  
**LLM judge:** Groq `openai/gpt-oss-20b`  
**Evaluation framework:** DeepEval

## 2. Evaluation Metrics

The evaluator uses two DeepEval metrics.

### 2.1 Contextual Precision

Measures whether the retrieved context contains relevant information and whether relevant chunks are ranked appropriately.

A higher score indicates that more of the retrieved context is useful and relevant to the question.

### 2.2 Contextual Recall

Measures how much of the information needed to answer the question is present in the retrieved context.

A higher score indicates that the retriever has found more of the required information.

### 2.3 Thresholds

Metric thresholds are read from `evaluation/config/evaluation_config.yaml`.

Current configured thresholds:

| Metric | Threshold |
|---|---:|
| Contextual Precision | 0.70 |
| Contextual Recall | 0.70 |

The thresholds are configuration values and can be changed in the YAML file without editing the evaluator.

## 3. Project Structure

```text
evaluation/
├── config/
│   └── evaluation_config.yaml
│
├── datasets/
│   └── component/
│       └── retriever/
│           └── retriever_eval.json
│
├── evaluators/
│   └── component/
│       └── retriever/
│           ├── evaluate_retriever.py
│           ├── retriever_metrics.py
│           └── README.md
│
├── fixtures/
│   └── test_indexes/
│       └── attention_is_all_you_need/
│
└── reports/
    └── component/
        └── retriever_reports/
            ├── retriever_eval_results.json
            └── diagnostics/
                ├── retrieval_strategy_comparison.json
                ├── retriever_diagnostic_2026-12-13.txt
                ├── retriever_diagnostic_notes.md
                └── retriever_relevance_results.json
```

The component evaluator report and the diagnostic reports are kept separate because they represent different evaluation methods.

## 4. Dataset

Dataset file:

```text
evaluation/datasets/component/retriever/retriever_eval.json
```

The dataset contains 10 test cases based on the *Attention Is All You Need* paper.

Each test case includes fields such as:

- `id`: Unique test case identifier.
- `document`: Source document name.
- `index_id`: FAISS index identifier to load.
- `question_type`: Type of question.
- `input`: User question sent to the retriever.
- `expected_output`: Reference answer used by the retrieval evaluation.
- `expected_facts`: Key facts associated with the expected answer.

The test cases cover different question types, including conceptual, numerical, multi-fact, reasoning, technical, and paraphrased questions.

## 5. Configuration

Configuration file:

```text
evaluation/config/evaluation_config.yaml
```

The evaluator reads the following settings from this file:

| Configuration | Purpose |
|---|---|
| `models.embeddings` | Embedding provider and model configuration |
| `models.judge` | Groq judge provider, model and temperature |
| `retriever.search_type` | Retrieval strategy, configured as `mmr` |
| `retriever.top_k` | Number of chunks returned |
| `retriever.fetch_k` | Candidate chunks considered before MMR selection |
| `retriever.lambda_mult` | Relevance-versus-diversity setting for MMR |
| `thresholds.component.retriever` | Contextual Precision and Recall thresholds |
| `datasets.component.retriever` | Retriever dataset path |
| `paths.indexes` | Base directory containing FAISS indexes |
| `paths.reports` | Base directory for evaluation reports |
| `reports.include_reason` | Whether metric reasoning is included |
| `reports.save_retrieved_context` | Whether retrieved text is saved in the report |

## 6. Retriever Metrics Module

File:

```text
evaluation/evaluators/component/retriever/retriever_metrics.py
```

The `create_retriever_metrics()` function:

1. Loads the judge configuration and retriever metric thresholds.
2. Initializes the shared `DeepEvalGroqModel`.
3. Creates `ContextualPrecisionMetric`.
4. Creates `ContextualRecallMetric`.
5. Returns both metrics in a dictionary.

The evaluator reuses this metric factory instead of creating another judge instance.

Metric initialization creates the metric objects. Actual Groq inference requests occur when the metrics are measured during evaluation.

## 7. Running the Evaluation

Run commands from the project root:

```cmd
uv run python -m py_compile evaluation\\evaluators\\component\\retriever\\retriever_metrics.py
uv run python -m py_compile evaluation\\evaluators\\component\\retriever\\evaluate_retriever.py
```

To run the component evaluation:

```cmd
uv run python -m evaluation.evaluators.component.retriever.evaluate_retriever
```

The full evaluation retrieves chunks for the dataset test cases and measures both DeepEval metrics. Metric measurement sends requests to the configured Groq judge, so check API availability and quota before running the full dataset.

## 8. Evaluation Workflow

1. Load `evaluation_config.yaml`.
2. Load and validate `retriever_eval.json`.
3. Initialize the configured embedding model.
4. Initialize Contextual Precision and Contextual Recall through `retriever_metrics.py`.
5. Read each test case's `index_id`.
6. Load the corresponding FAISS index. Loaded retrievers are cached and reused.
7. Retrieve document chunks using the configured MMR parameters.
8. Create a DeepEval `LLMTestCase`.
9. Measure Contextual Precision and Contextual Recall.
10. Save per-test-case results and print the evaluation summary.

### Workflow Diagram

```text
             evaluation_config.yaml
                       |
                       v
              Load Configuration
                       |
                       v
               Load Retriever Dataset
                       |
                       v
               Initialize Embeddings
                       |
                       v
              Initialize DeepEval Metrics
                       |
                       v
                  Read index_id
                       |
                       v
                   Load FAISS
                       |
                       v
                 Retrieve Chunks
                       |
                       v
                Create Test Case
                       |
                       v
                  DeepEval + Groq
                       |
                +------+------+
                |             |
                v             v
        Contextual        Contextual
         Precision          Recall
                |             |
                +------+------+
                       |
                       v
               Generate JSON Report
                       |
                       v
              Print Evaluation Summary
```

## 9. Evaluation Report

The component evaluation report is saved to:

```text
evaluation/reports/component/retriever_reports/retriever_eval_results.json
```

The report includes:

- Evaluation timestamp.
- Dataset name and version.
- Configured embedding model and judge model.
- Retriever settings (`search_type`, `top_k`, `fetch_k`, `lambda_mult`).
- Metric thresholds.
- Total number of test cases.
- Per-test-case retrieval information and metric scores.
- Metric pass/fail status and reasons when enabled.

The report is generated by the evaluator. It may be overwritten by a subsequent run, so copy or back it up first if you need to preserve a previous result.

## 10. Diagnostic Evaluation Reports

The `diagnostics/` directory contains a separate retrieval diagnostics workflow.

These files are not outputs of the DeepEval component evaluator:

| File | Purpose |
|---|---|
| `retrieval_strategy_comparison.json` | Compares retrieval strategies. |
| `retriever_diagnostic_2026-12-13.txt` | Diagnostic run output. |
| `retriever_diagnostic_notes.md` | Human-readable diagnostic findings. |
| `retriever_relevance_results.json` | Results from the human-labelled relevance evaluation. |

The diagnostic workflow uses labelled relevance judgments and retrieval-ranking measures such as Precision@3, Recall@3 and MRR. Keep it separate from DeepEval Contextual Precision and Contextual Recall because these measures answer different evaluation questions.

## 11. Important Evaluation Notes

- This is a retriever component evaluation, not a full end-to-end RAG or generator evaluation.
- The current evaluator uses the dataset's `expected_output` as both `actual_output` and `expected_output` in the DeepEval test case. This is a reference-answer proxy because the evaluator is assessing retrieved context rather than generating a new answer. Interpret the results with this design limitation in mind.
- A successful retrieval dry run confirms that the embedding model and FAISS index can load and return chunks. It does not confirm that DeepEval metrics have been measured.
- Metric initialization does not itself perform judge inference. Groq requests occur during `.measure()`.
- Check that all expected answers and expected facts in the dataset are consistent with the source paper before treating scores as a final benchmark.
- The diagnostic reports should not be deleted when regenerating the DeepEval report.

## 12. Summary

The retriever evaluation measures retrieval quality using DeepEval Contextual Precision and Contextual Recall with a Groq judge. FAISS and MMR provide the retrieved context, while YAML configuration controls the models, retrieval parameters, thresholds and paths.

The separate diagnostics workflow provides complementary evidence about retrieval strategy performance using human-labelled relevance judgments and ranking metrics.
