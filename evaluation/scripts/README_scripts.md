# Evaluation Scripts

## 1. Purpose

The `evaluation/scripts/` directory contains supporting scripts used to prepare evaluation resources, inspect retrieval behavior, and compare retrieval strategies.

These scripts support the main evaluators. They do not replace the main component, pipeline, or application evaluators.

Run commands from the repository root using `uv run python -m ...` so the project uses its managed environment and project imports resolve correctly.

## 2. Folder structure

```text
evaluation/
└── scripts/
    ├── README.md
    ├── index_management/
    │   └── build_first_eval_index.py
    └── retriever/
        ├── compare_retrieval_strategies.py
        ├── diagnose_retriever.py
        └── evaluate_retriever_relevance.py
```

### `index_management/`
Contains scripts that prepare or manage resources required for evaluation.

### `retriever/`
Contains scripts that investigate and measure retriever behavior: strategy comparisons, focused diagnostics, and human-annotated relevance metrics.

Future supporting scripts can be added to `generator/`, `pipeline/`, or `application/` when those workflows are implemented. The focused diagnostic script has its own `diagnose_retriever/` directory because it is maintained separately from the broader retriever comparison and relevance-evaluation scripts.

---

## 3. Script guide

### 3.1 `index_management/build_first_eval_index.py`

**Purpose:** Builds a dedicated FAISS evaluation index from the sample Transformer research paper using the project's existing document-ingestion pipeline.

**Input**
```text
evaluation/fixtures/test_documents/attention_is_all_you_need.pdf
```

**Generated resources**
```text
evaluation/fixtures/
├── test_uploads/
│   └── attention_is_all_you_need/
│       └── <saved-upload-file>.pdf
└── test_indexes/
    └── attention_is_all_you_need/
        ├── index.faiss
        ├── index.pkl
        └── ingested_meta.json
```

**Important variables**

| Variable | Responsibility |
|---|---|
| `PROJECT_ROOT` | Resolves the repository root from the script location. |
| `DOCUMENT_PATH` | Points to the source evaluation PDF. |
| `UPLOAD_DIR` | Stores the upload copy created by the ingestion workflow. |
| `INDEX_BASE_DIR` | Parent directory for evaluation FAISS indexes. |
| `SESSION_ID` | Names the evaluation session/index folder. |
| `INDEX_DIR` | Full path to the session's index files. |

**Class**
- `EvaluationFile`: wraps the local PDF bytes in an `io.BytesIO` object and adds a `filename` attribute. This makes a local file behave like the upload object expected by the ingestion pipeline.

**Function**
- `main()`: checks that the PDF exists, prevents accidental replacement of an existing index, creates a `ChatIngestor`, builds the retriever, verifies the expected index and metadata files, reads metadata, and prints the registered chunk count and file sizes.

**Why it is used:** Evaluation needs a known, reproducible index. This script creates that index using the same ingestion code as the application.

**Run**
```cmd
uv run python -m evaluation.scripts.index_management.build_first_eval_index
```

The script stops if `index.faiss` or `index.pkl` already exists in the target session directory. Do not remove an existing index unless you intend to rebuild it and have confirmed it is no longer needed.

---

### 3.2 `retriever/compare_retrieval_strategies.py`

**Purpose:** Runs three retrieval strategies against the same questions and FAISS index, then saves the retrieved documents for side-by-side inspection.

**Strategies**
1. **Similarity Search:** retrieves candidates using vector similarity and selects the top 3.
2. **Similarity + Cross-Encoder:** retrieves candidates using similarity search, then reranks them with the Cross-Encoder and selects the top 3.
3. **MMR:** selects the top 3 using Maximal Marginal Relevance, balancing relevance and diversity.

**Inputs**
- Dataset: `evaluation/datasets/component/retriever/retriever_eval.json`
- Index: `evaluation/fixtures/test_indexes/attention_is_all_you_need/`

**Important variables**

| Variable | Responsibility |
|---|---|
| `PROJECT_ROOT` | Resolves the repository root. |
| `DATASET_PATH` | Locates the retriever evaluation questions and reference answers. |
| `INDEX_PATH` | Locates the evaluation FAISS index. |
| `REPORT_DIR` | Selects the retriever reports directory. |
| `TOP_K` | Number of final documents selected per strategy (3). |
| `FETCH_K` | MMR candidate pool size (20). |
| `LAMBDA_MULT` | Controls the MMR relevance/diversity balance (0.5). |

**Functions**
- `load_dataset()`: reads the JSON dataset and checks its structure and required test-case fields.
- `format_documents(documents)`: converts LangChain documents into JSON-friendly dictionaries containing page content and metadata.
- `main()`: loads the dataset and index, configures the strategies, runs each question through all three strategies, collects results, and writes the comparison report.

**Output**
```text
evaluation/reports/component/retriever_reports/
└── retrieval_strategy_comparison.json
```

**Why it is used:** It helps compare how different retrieval strategies rank and return context for the same questions. It is a comparison/inspection script, not an LLM-judge evaluation. It does not make Groq judge calls.

**Run**
```cmd
uv run python -m evaluation.scripts.retriever.compare_retrieval_strategies
```

---

### 3.3 `diagnose_retriever/diagnose_retriever.py`

**Purpose:** Investigates two focused retriever questions from the Transformer paper:

- **Q6:** Why does the Transformer decoder use masking during self-attention?
- **Q9:** How does positional encoding provide position information to the Transformer?

The script compares Similarity Search, Similarity + Cross-Encoder reranking, and MMR against the same evaluation FAISS index.

**Candidate retrieval and reranking**

- Retrieves a candidate pool of up to 20 chunks for inspection.
- Uses `BAAI/bge-reranker-base` to score query/document pairs locally.
- Sorts the candidate chunks by Cross-Encoder score and displays their Cross-Encoder rank, original FAISS rank, score, page metadata, keyword matches, and content preview.
- Displays the top-three results for the retrieval strategies being compared.

**Important variables**

| Variable | Responsibility |
|---|---|
| `PROJECT_ROOT` | Resolves the repository root from the script location. |
| `INDEX_PATH` | Points to the evaluation FAISS index. |
| `TOP_K` | Number of final documents displayed (3). |
| `FETCH_K` | Candidate pool size used for inspection (20). |
| `LAMBDA_MULT` | MMR relevance/diversity balance (0.5). |
| Query definitions | Store the focused Q6 and Q9 questions and their diagnostic keyword terms. |

**Function**

- `score_and_display_candidates(query, candidates, reranker, keywords, top_k)`: builds query/document pairs, scores the candidates with the Cross-Encoder, sorts them by score, displays ranking details and returns the top-ranked documents.

The rest of the script loads the evaluation retriever and reranker, runs the retrieval strategies for Q6 and Q9, and prints the diagnostic results.

**Recorded observations**

- **Q6:** The identified decoder-masking passage moved from FAISS rank 4 to Cross-Encoder rank 1, with a Cross-Encoder score of `0.6750`.
- **Q9:** A potentially relevant passage about replacing sinusoidal positional encodings with learned positional embeddings was present at FAISS rank 16. The Cross-Encoder placed it at rank 10, with a score of `0.1036`, outside the top three.
- For both questions, keyword-match counts are simple diagnostic observations. They are not formal Precision@K, Recall@K, MRR, or DeepEval scores.

**Why it is used:** It helps investigate whether useful passages are present in the initial candidate pool and whether Cross-Encoder reranking promotes them into the final results.

**Important limitations**

- The diagnostic covers only Q6 and Q9, so it is not a complete evaluation of retriever quality.
- Keyword matching is a simple text-based signal. It does not prove semantic relevance.
- A potentially relevant chunk at a low rank should be reviewed in context before treating it as a confirmed relevant result.
- The diagnostic does not make Groq judge calls.
- The production retriever and reranker implementations are not modified by this diagnostic script.

**Run**

```cmd
uv run python evaluation\\scripts\\diagnose_retriever\\diagnose_retriever.py
```

This script prints diagnostic output to the terminal. It does not write a JSON report.

---|---|
| `PROJECT_ROOT` | Resolves the repository root. |
| `INDEX_PATH` | Points to the evaluation FAISS index. |
| `QUERY` | The diagnostic question. |
| `TOP_K` | Number of final documents displayed (3). |
| `FETCH_K` | MMR candidate pool size (20). |
| `LAMBDA_MULT` | MMR relevance/diversity balance (0.5). |
| `MASKING_TERMS` | Text terms used to flag whether a retrieved chunk contains matching masking-related wording. |

**Function**
- `display_results(title, documents)`: prints each result's rank, whether one of the configured masking terms appears, document metadata, and a shortened content preview.

The rest of the script loads the retriever, runs the three strategies, displays their results, and prints a count of results matching the configured terms.

**Why it is used:** It is a focused debugging aid. It helps inspect why a particular question may retrieve useful or less useful chunks and whether reranking changes their order.

**Important limitation:** `MASKING_TERMS` is a simple keyword check, not a semantic relevance metric or human annotation. A chunk can be relevant without containing one of those exact terms, and a matching term does not guarantee that the chunk fully answers the question.

**Run**
```cmd
uv run python -m evaluation.scripts.diagnose_retriever.diagnose_retriever
```

This script prints diagnostic output to the terminal. It does not write a JSON report.

---

### 3.4 `retriever/evaluate_retriever_relevance.py`

**Purpose:** Calculates retrieval ranking metrics using the human-annotated relevance dataset. It evaluates recorded rankings from the three strategies without calling an LLM judge.

**Input**
```text
evaluation/datasets/component/retriever_relevance_with_summary.json
```

The dataset contains queries, candidate chunk IDs, human relevance labels, and the recorded ranks at which strategies retrieved candidates.

**Metrics**

| Metric | Meaning |
|---|---|
| Precision@K | Relevant results in the top K divided by K. |
| Recall@K | Relevant results in the top K divided by all relevant candidates annotated in the pooled dataset for that query. |
| MRR | Reciprocal rank of the first relevant result. |

**Important variables**

| Variable | Responsibility |
|---|---|
| `PROJECT_ROOT` | Resolves the repository root. |
| `DATASET_PATH` | Locates the completed human-annotated dataset. |
| `REPORT_DIR` | Selects the retriever reports directory. |
| `REPORT_PATH` | Full path of the generated JSON report. |
| `TOP_K` | Number of top-ranked results evaluated (3). |
| `STRATEGIES` | Maps dataset strategy keys to readable names. |

**Functions**
- `load_dataset()`: checks that annotation is marked completed, query IDs and chunk IDs are unique, query/candidate data exists, relevance labels are booleans, and retrieval-rank metadata is present.
- `get_ranked_candidates(candidates, strategy)`: gathers a strategy's recorded ranks, sorts candidates by rank, selects the top K, and checks that selected ranks are valid and distinct.
- `calculate_metrics(ranked_candidates, pooled_relevant_count)`: calculates Precision@K, pooled Recall@K, and MRR for one query.
- `main()`: evaluates every query for every strategy, calculates per-query and mean metrics, prints the comparison, and writes the JSON report.

**Output**
```text
evaluation/reports/component/retriever_reports/
└── retriever_relevance_results.json
```

**Why it is used:** Human relevance labels provide an explicit reference for whether retrieved chunks are relevant. This script measures ranking quality against those labels.

**Important limitation of Recall@K:** Recall is calculated against the relevant candidates pooled and annotated in this dataset. It is not recall against every relevant chunk that may exist in the complete document corpus. State this limitation when reporting the metric.

**Run**
```cmd
uv run python -m evaluation.scripts.retriever.evaluate_retriever_relevance
```

---

## 4. How the scripts connect

The scripts support a preparation → retrieval experiments → measurement workflow.

```text
                 Sample evaluation PDF
                           |
                           v
             build_first_eval_index.py
                           |
                           v
             Existing ingestion pipeline
                           |
             +-------------+-------------+
             |                           |
             v                           v
       test_uploads/                test_indexes/
                                           |
                     +---------------------+---------------------+
                     |                     |                     |
                     v                     v                     v
             compare_retrieval_    diagnose_retriever.py   Human-annotated
             strategies.py                                  relevance dataset
                     |                     |                     |
                     v                     v                     v
             Strategy comparison    Focused terminal       evaluate_retriever_
             JSON report            diagnostics             relevance.py
                     |                                           |
                     |                                           v
                     |                                  Precision@K, Recall@K,
                     |                                  and MRR report
                     |                                           |
                     +----------------------+--------------------+
                                            |
                                            v
                              Review retriever performance
```

### Workflow in plain language

1. Put source evaluation documents in `evaluation/fixtures/test_documents/`.
2. Run `build_first_eval_index.py` to create an upload copy and FAISS index.
3. Run `compare_retrieval_strategies.py` to save the documents returned by Similarity, Cross-Encoder reranking, and MMR.
4. Run `diagnose_retriever.py` to inspect the focused Q6 and Q9 retrieval cases, including candidate scores and ranking changes.
5. Run `evaluate_retriever_relevance.py` to calculate ranking metrics against human annotations.
6. Review JSON reports under `evaluation/reports/component/retriever_reports/`.

The comparison and diagnostic scripts use the same evaluation index. The human-annotated metric script uses recorded ranks and labels in its dataset; it does not run retrieval again.

---

## 5. Relationship to the main evaluators

The scripts here are supporting tools. The main DeepEval retriever evaluator is separate:

```text
evaluation/evaluators/component/evaluate_retriever.py
```

That evaluator uses the DeepEval contextual metrics implemented in that file and its configured judge. The human-annotated relevance script is a separate evaluation approach and does not use that judge.

Keep these responsibilities distinct:

| Location | Responsibility |
|---|---|
| `scripts/` | Prepares resources, runs focused experiments, compares strategies, or calculates supporting metrics. |
| `evaluators/` | Contains the main component, pipeline, and application evaluation implementations. |
| `datasets/` | Contains evaluation inputs and annotations. |
| `reports/` | Contains generated evaluation outputs. |
| `fixtures/` | Contains sample documents, upload copies, and test indexes. |
| `judges/` | Contains LLM judge adapters used by applicable evaluators. |

---

## 6. Recommended execution order

For a fresh evaluation index:

```cmd
uv run python -m evaluation.scripts.index_management.build_first_eval_index
```

Then run the supporting retriever scripts:

```cmd
uv run python -m evaluation.scripts.retriever.compare_retrieval_strategies
uv run python -m evaluation.scripts.diagnose_retriever.diagnose_retriever
uv run python -m evaluation.scripts.retriever.evaluate_retriever_relevance
```

The index-building command is only needed when you need to create or intentionally rebuild the evaluation index. The other scripts expect the index to exist.

---

## 7. Dependencies and reproducibility

The supporting scripts use the project's existing environment and retrieval components. Depending on the script, the relevant dependencies include:

- **LangChain and FAISS:** document objects, vector-store loading, and retrieval.
- **Hugging Face embeddings:** embedding model used with the evaluation index.
- **Sentence Transformers:** local Cross-Encoder scoring with `BAAI/bge-reranker-base` in the focused diagnostic.

The focused Cross-Encoder diagnostic runs locally on CPU in the current project setup. Inference time depends on the number and length of candidate chunks and available machine resources.

For reproducible comparisons:

- Use the same dataset and evaluation index when comparing retrieval strategies.
- Keep human relevance labels query-specific and review candidate content before assigning labels.
- Preserve existing reports before rerunning scripts that overwrite their output files.
- Record the dataset version, index identity, model names, and relevant retrieval settings alongside results.
- Do not interpret keyword matches as formal relevance judgments.

---

## 8. Maintenance guidelines

- Run commands from the repository root.
- Keep script paths aligned with the current directory structure.
- If a script is moved, update its `PROJECT_ROOT` calculation and any imports or output paths that depend on its location.
- Keep source datasets in `datasets/`, test resources in `fixtures/`, and generated results in `reports/`.
- Do not mix generated reports with source datasets.
- Do not interpret keyword matching in `diagnose_retriever.py` as a formal relevance score.
- Clearly label pooled-candidate recall when sharing results.
- Record dataset versions and evaluation configuration so results can be reproduced.
- Do not commit API keys, tokens, or other secrets in scripts or reports.

## 9. Quick reference

| Script | Main job | Input | Output |
|---|---|---|---|
| `index_management/build_first_eval_index.py` | Build evaluation FAISS index | Sample PDF | Upload copy, FAISS files, metadata |
| `retriever/compare_retrieval_strategies.py` | Compare three retrieval strategies | Retriever dataset + FAISS index | Strategy comparison JSON |
| `diagnose_retriever/diagnose_retriever.py` | Inspect one retrieval question | Query + FAISS index | Terminal diagnostics |
| `retriever/evaluate_retriever_relevance.py` | Score rankings against human labels | Annotated relevance dataset | Precision@K, pooled Recall@K, MRR JSON |
