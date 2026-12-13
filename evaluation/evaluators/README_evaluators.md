# Evaluation Evaluators

## 1. Purpose

The `evaluation/evaluators/` directory contains evaluation modules that measure the quality and behavior of the RAG application.

- **Evaluators** run defined evaluation tests and calculate quality metrics.
- **Scripts** support the evaluation process, for example by building test indexes, comparing retrieval strategies, or diagnosing retrieval results.

Only the component-level retriever evaluator is implemented at present. The `pipeline/` and `application/` folders are placeholders for future evaluators.

## 2. Folder structure

```text
evaluation/
└── evaluators/
    ├── application/
    ├── component/
    │   └── evaluate_retriever.py
    └── pipeline/
```

| Folder | Intended responsibility | Current status |
|---|---|---|
| `component/` | Evaluate individual RAG components, such as retrieval or generation. | Retriever evaluator implemented. |
| `pipeline/` | Evaluate the complete retrieval-and-generation pipeline. | No evaluator file yet. |
| `application/` | Evaluate broader application qualities, such as safety and operational behavior. | No evaluator file yet. |

These names describe the intended organization, not completed functionality.

## 3. Implemented evaluator: `component/evaluate_retriever.py`

### Purpose

This module evaluates FAISS retrieval quality using two DeepEval metrics:

1. **Contextual Precision** checks whether retrieved context contains relevant information and whether relevant information is ranked usefully.
2. **Contextual Recall** checks whether retrieved context captures the information needed to answer the question.

The evaluator uses a Groq judge model, `openai/gpt-oss-20b`, and retrieves documents using FAISS with Maximal Marginal Relevance (MMR).

### Configuration

| Variable | Current value / source | Purpose |
|---|---|---|
| `PROJECT_ROOT` | Calculated from the script location | Resolves the project root. |
| `DATASET_PATH` | `evaluation/datasets/component/retriever_eval.json` | Dataset containing test cases. |
| `INDEX_BASE_DIR` | `evaluation/test_indexes` in the current source | Parent directory for indexes referenced by `index_id`. |
| `REPORT_DIR` | `evaluation/reports/component` in the current source | Directory where the JSON report is saved. |
| `TOP_K` | `3` | Number of chunks returned for each query. |
| `FETCH_K` | `10` | Number of candidates MMR considers before selecting final chunks. |
| `LAMBDA_MULT` | `0.5` | Balances relevance and diversity in MMR. |
| `THRESHOLD` | `0.7` | Minimum score for a metric result to pass. |

### Important path check after the folder reorganization

The source currently points to:

```text
evaluation/test_indexes
evaluation/reports/component
```

The reorganized structure discussed for the supporting scripts uses:

```text
evaluation/fixtures/test_indexes
evaluation/reports/component/retriever_reports
```

These paths are different. Before running this evaluator against the reorganized folders, update `INDEX_BASE_DIR` and `REPORT_DIR` to the locations you are actually using. For example:

```python
INDEX_BASE_DIR = PROJECT_ROOT / "evaluation" / "fixtures" / "test_indexes"
REPORT_DIR = PROJECT_ROOT / "evaluation" / "reports" / "component" / "retriever_reports"
```

Keep `DATASET_PATH` unchanged unless the dataset is moved.

### Functions

#### `load_dataset()`

**Purpose:** Reads and validates the retriever evaluation JSON dataset.

It checks that the file exists, the JSON root is an object, required metadata is present, `test_cases` is a non-empty list, each test case has `id`, `input`, `expected_output`, and `index_id`, IDs are unique, and each input is a string.

**Returns:** Dataset metadata and the test-case list.

**Why it is used:** It catches missing or malformed evaluation data before retrieval begins.

#### `load_retriever(index_id, embeddings, cache)`

**Purpose:** Loads the FAISS index selected by a test case and creates an MMR retriever.

It validates the index ID, resolves the index path under `INDEX_BASE_DIR`, checks that the resolved path remains inside that directory, verifies the index directory and required files (`index.faiss` and `index.pkl`), loads the vector store, creates an MMR retriever, and caches it.

**Returns:** The cached or newly created retriever.

**Why it is used:** Test cases can use different document indexes, and caching avoids loading the same index repeatedly.

**Security note:** The code sets `allow_dangerous_deserialization=True` when loading FAISS. Only load index files from trusted sources because pickle-based deserialization can execute unsafe content.

#### `main()`

**Purpose:** Runs the retriever evaluation and writes the JSON report.

It:
1. Loads and validates the dataset.
2. Loads embeddings through `ModelLoader`.
3. Creates the Groq DeepEval judge.
4. Configures Contextual Precision and Contextual Recall.
5. Iterates through test cases.
6. Loads the FAISS retriever specified by each `index_id`.
7. Retrieves chunks for each question.
8. Measures both metrics with DeepEval.
9. Records retrieved chunks, scores, pass/fail status, reasons, and errors.
10. Saves the JSON report.
11. Prints average scores and passing counts.

**Why it is used:** It measures retrieval quality consistently across a dataset rather than relying on a few manually inspected queries.

## 4. How the evaluation works

Each dataset test case supplies:

- `input`: the user's question.
- `expected_output`: the reference answer.
- `index_id`: the FAISS index to search.
- Optional `document` information.

The evaluator retrieves up to three chunks using MMR. DeepEval then uses the Groq judge to score the retrieved context for contextual precision and recall.

### Important limitation: reference answer is used as a proxy

This is a retrieval-only evaluation. The code sets both `actual_output` and `expected_output` in `LLMTestCase` to the dataset's `expected_output`, and supplies the retrieved chunks as `retrieval_context`.

Therefore, the evaluator does **not** generate a fresh answer from the RAG application. Interpret its results as measurements of retrieved-context quality, not generated-answer quality.

## 5. Output report

The current source writes:

```text
evaluation/reports/component/retriever_eval_results.json
```

If `REPORT_DIR` is updated to the reorganized report directory, the intended path becomes:

```text
evaluation/reports/component/retriever_reports/retriever_eval_results.json
```

The report contains:

| Field | Meaning |
|---|---|
| `generated_at` | UTC timestamp of report generation. |
| `dataset_name`, `dataset_version` | Dataset identity and version. |
| `embedding_model` | Indicates that the embedding model is configured through `ModelLoader`. |
| `judge_model` | Name of the configured DeepEval judge. |
| `retriever` | MMR configuration: search type, `top_k`, `fetch_k`, and `lambda_mult`. |
| `threshold` | Metric pass threshold. |
| `total_test_cases` | Number of dataset test cases. |
| `results` | Per-case inputs, index ID, retrieved chunks, metric scores, reasons, and errors. |

Each metric result records its score, whether it passed the threshold, and the judge's reason when available. Errors are recorded at metric or test-case level so one failure does not necessarily stop all remaining cases.

## 6. Run the evaluator

Run from the project root:

```cmd
python -m evaluation.evaluators.component.evaluate_retriever
```

The evaluator requires the dataset, the referenced FAISS indexes, the configured embedding model, and working Groq API access for the judge.

Before running, verify that `DATASET_PATH`, `INDEX_BASE_DIR`, and `REPORT_DIR` match the current project structure.

## 7. How it connects to other evaluation resources

```text
evaluation/datasets/component/retriever_eval.json
                  |
                  v
 evaluation/evaluators/component/
          evaluate_retriever.py
                  |
          +-------+--------+
          |                |
          v                v
   ModelLoader         index_id
   (embeddings)            |
                           v
                 FAISS index directory
                           |
                           v
                    MMR retriever
                           |
                           v
                    Retrieved chunks
                           |
                           v
                 DeepEval + Groq judge
                    /           \
                   v             v
          Contextual          Contextual
          Precision            Recall
                    \           /
                     v         v
                  JSON report
                           |
                           v
          evaluation/reports/component/
```

Supporting scripts in `evaluation/scripts/` prepare and inspect retrieval evaluation resources:

- `index_management/build_first_eval_index.py` builds a dedicated test FAISS index.
- `retriever/compare_retrieval_strategies.py` compares retrieval strategies.
- `retriever/diagnose_retriever.py` prints retrieved chunks for manual inspection.
- `retriever/evaluate_retriever_relevance.py` calculates ranking metrics from human-annotated relevance judgments.

These scripts support the workflow. `evaluate_retriever.py` is the DeepEval-based contextual precision and recall evaluator.

## 8. Current status and future organization

| Evaluation area | Intended responsibility | Status |
|---|---|---|
| Component: Retriever | Measure retrieved-context quality. | Implemented. |
| Component: Generator | Measure generated-answer quality, such as faithfulness and answer relevancy. | No evaluator file in this folder yet. |
| Pipeline | Measure the complete RAG workflow. | No evaluator file yet. |
| Application | Measure application-level quality, safety, and operational behavior. | No evaluator file yet. |

Add future evaluator modules to the folder matching their evaluation level. Document each module's dataset, metrics, judge/model, inputs, outputs, and run command here.

## 9. Quick reference

| Need | Use |
|---|---|
| Evaluate retrieved context with DeepEval | `component/evaluate_retriever.py` |
| Build a dedicated evaluation FAISS index | `scripts/index_management/build_first_eval_index.py` |
| Compare Similarity, reranking, and MMR | `scripts/retriever/compare_retrieval_strategies.py` |
| Inspect retrieved chunks | `scripts/retriever/diagnose_retriever.py` |
| Calculate metrics from human relevance labels | `scripts/retriever/evaluate_retriever_relevance.py` |

---

**In short:** `evaluators/` contains the evaluation modules. Its currently implemented module evaluates FAISS retrieval using DeepEval's Contextual Precision and Contextual Recall, with a Groq model acting as the judge.
