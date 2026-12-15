# Generator Component Evaluation

## 1. Overview

The Generator Component Evaluation measures the quality of answers produced by the RAG pipeline.

It evaluates whether generated answers are:
- Faithful to the retrieved document context.
- Relevant to the user's question.
- Factually correct compared with the expected answer.
- Complete enough to cover the important information.

The evaluation reuses the existing `ConversationalRAG` pipeline, FAISS retrieval, a Groq LLM, and DeepEval metrics. The dataset is based on the research paper **Attention Is All You Need**.

## 2. Objectives

1. Evaluate factual accuracy.
2. Identify hallucinations and unsupported claims.
3. Measure answer relevance.
4. Identify missing information.
5. Compare generated answers against reference answers.
6. Identify weaknesses in the RAG generation pipeline.
7. Generate structured reports for analysis and optimization.

## 3. Architecture

The evaluation reuses the existing RAG pipeline rather than implementing a separate generation pipeline.

| Component | Technology | Responsibility |
|---|---|---|
| Evaluation dataset | JSON | Stores questions, expected answers, and expected facts |
| RAG pipeline | `ConversationalRAG` | Generates answers |
| Vector store | FAISS | Retrieves relevant document chunks |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` | Converts text into embeddings |
| Retriever | MMR | Retrieves diverse relevant chunks |
| Reranker | `BAAI/bge-reranker-base` | Reorders retrieved chunks |
| Generation LLM | Groq `openai/gpt-oss-20b` | Generates answers |
| Evaluation framework | DeepEval | Evaluates answer quality |
| LLM judge | `DeepEvalGroqModel` | Scores generated answers |
| Report | JSON | Stores evaluation results |

### Architecture Flow

```text
             Generator Dataset
                     |
                     v
              Load Test Cases
                     |
                     v
             Initialize RAG
                     |
                     v
               Load FAISS
                     |
                     v
              User Question
                     |
                     v
              Query Rewriting
                     |
                     v
              MMR Retrieval
                     |
                     v
               Cross-Encoder
                  Reranking
                     |
                     v
             Retrieved Context
                     |
                     v
                Guardrails
                     |
                     v
              Prompt Building
                     |
                     v
                Groq LLM
                     |
                     v
             Generated Answer
                     |
                     v
              DeepEval Judge
                     |
          +----------+----------+
          |          |          |
          v          v          v
      Faithfulness Relevancy Correctness
          |          |          |
          +----------+----------+
                     |
                     v
                Completeness
                     |
                     v
              Aggregate Scores
                     |
                     v
                JSON Report
```

## 4. Evaluation Workflow

1. Load `evaluation_config.yaml`.
2. Load and validate the generator dataset.
3. Initialize the existing `ConversationalRAG` pipeline.
4. Load the corresponding FAISS index.
5. Pass each question through the RAG pipeline.
6. Retrieve relevant document chunks.
7. Generate an answer using the configured Groq LLM.
8. Capture the retrieved context.
9. Create a DeepEval `LLMTestCase`.
10. Evaluate the answer using four metrics.
11. Calculate aggregate metric scores.
12. Save individual results and aggregate scores in a JSON report.

## 5. Project Structure

```text
evaluation/
├── config/
│   └── evaluation_config.yaml
├── datasets/
│   └── component/
│       └── generator/
│           └── generator_eval.json
├── evaluators/
│   └── component/
│       └── generator/
│           ├── __init__.py
│           ├── evaluate_generator.py
│           ├── generator_metrics.py
│           └── README.md
├── judges/
│   └── deepeval_groq_model.py
├── fixtures/
│   └── test_indexes/
│       └── attention_is_all_you_need/
└── reports/
    └── component/
        └── generator_reports/
            └── generator_eval_results.json
```

| File | Responsibility |
|---|---|
| `generator_eval.json` | Stores questions, expected outputs, and expected facts |
| `evaluate_generator.py` | Executes generator evaluation |
| `generator_metrics.py` | Defines the four DeepEval metrics |
| `deepeval_groq_model.py` | Implements the custom Groq evaluation model |
| `evaluation_config.yaml` | Stores evaluation and retrieval configuration |
| `generator_eval_results.json` | Stores detailed evaluation results |

> If the judge file is stored in a different directory in your repository, update the tree above to match its actual location.

## 6. Evaluation Dataset

**Dataset:** Attention Is All You Need Generator Evaluation  
**Location:** `evaluation/datasets/component/generator/generator_eval.json`

The dataset contains 10 test cases based on the *Attention Is All You Need* research paper.

Each test case contains:
- `id`: Unique test case identifier.
- `document`: Reference document.
- `index_id`: FAISS index identifier.
- `question_type`: Category of the question.
- `input`: User question.
- `expected_output`: Reference answer.
- `expected_facts`: Important facts expected in the answer.

### Test Case Coverage

The dataset includes conceptual, reasoning, comparison, numerical, application, explanation, summarization, and technical-reasoning questions.

Topics include Transformer architecture, positional encoding, attention mechanisms, model dimensions, decoder masking, residual connections, and research findings.

## 7. Evaluation Metrics

### 7.1 Faithfulness

**Purpose:** Measures whether the generated answer is supported by the retrieved context. It helps identify unsupported claims and hallucinations.

Example:
- Retrieved context: "The Transformer encoder consists of six identical layers."
- Generated answer: "The Transformer encoder consists of twelve layers."

Expected interpretation: Low faithfulness because the answer contradicts the retrieved context.

### 7.2 Answer Relevancy

**Purpose:** Measures whether the generated answer addresses the user's question.

Example:
- Question: "What is positional encoding?"
- Generated answer: "Positional encoding provides information about token positions."

Expected interpretation: High relevancy.

### 7.3 Answer Correctness

**Purpose:** Measures factual correctness by comparing the generated answer with the expected reference answer.

Example:
- Expected answer: "The Transformer base model uses a model dimension of 512."
- Generated answer: "The Transformer base model uses a model dimension of 256."

Expected interpretation: Low correctness because the generated answer contains an incorrect value.

### 7.4 Answer Completeness

**Purpose:** Measures whether the generated answer covers the important information in the expected answer.

Example expected facts:
1. The encoder has six layers.
2. Each layer contains multi-head self-attention.
3. Each layer contains a feed-forward network.
4. Residual connections and layer normalization are applied.

Generated answer: "The encoder consists of six layers."

Expected interpretation: Low completeness because important facts are missing.

### Metric Comparison

| Metric | Main Evaluation Question |
|---|---|
| Faithfulness | Is the answer supported by retrieved context? |
| Answer Relevancy | Does the answer address the question? |
| Correctness | Is the answer factually correct? |
| Completeness | Does the answer cover the expected information? |

### Thresholds

Copy the actual configured thresholds from `generator_metrics.py` before publishing numerical values here. Do not assume all metrics share the same threshold.

| Metric | Threshold |
|---|---:|
| Faithfulness | Verify in `generator_metrics.py` |
| Answer Relevancy | Verify in `generator_metrics.py` |
| Correctness | Verify in `generator_metrics.py` |
| Completeness | Verify in `generator_metrics.py` |

## 8. Model and Configuration

| Parameter | Value |
|---|---|
| LLM provider | Groq |
| LLM model | `openai/gpt-oss-20b` |
| Temperature | 0 |
| Embedding provider | Hugging Face |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| Reranker | `BAAI/bge-reranker-base` |
| Vector store | FAISS |
| Evaluation framework | DeepEval |
| Judge | Custom `DeepEvalGroqModel` |

### Retrieval Configuration

The generator evaluation reuses retrieval settings configured in `evaluation_config.yaml`.

| Parameter | Purpose |
|---|---|
| `top_k` | Number of final retrieved chunks |
| `search_type` | Retrieval strategy |
| `fetch_k` | Candidate chunks considered by MMR |
| `lambda_mult` | Balances relevance and diversity |

### Custom Groq Judge

The custom judge extends `DeepEvalBaseLLM` and provides:
- Model initialization.
- Synchronous generation.
- Asynchronous generation.
- JSON response extraction.
- Pydantic schema validation.
- Model name reporting.

The same judge instance is shared across the four evaluation metrics.

## 9. How to Run the Evaluation

### Prerequisites

- Project environment configured with `uv`.
- Project dependencies installed.
- `GROQ_API_KEY` configured as an environment variable.
- Required FAISS index available.
- Generator evaluation dataset available.
- DeepEval installed.

### Step 1: Open the project terminal

```cmd
cd /d "F:\AI Projects\End-to-End-LLMOPs-Project"
```

### Step 2: Verify the API key

Ensure `GROQ_API_KEY` is available in the environment. Never commit API keys to Git.

### Step 3: Compile the evaluation modules

```cmd
uv run python -m py_compile evaluation\judges\deepeval_groq_model.py
uv run python -m py_compile evaluation\evaluators\component\generator\generator_metrics.py
uv run python -m py_compile evaluation\evaluators\component\generator\evaluate_generator.py
```

Adjust the judge path if the file is stored elsewhere in your repository.

### Step 4: Run generator evaluation

```cmd
uv run python -m evaluation.evaluators.component.generator.evaluate_generator
```

### Step 5: Inspect the generated report

```text
evaluation/reports/component/generator_reports/generator_eval_results.json
```

## 10. Evaluation Results

The report contains:
- Dataset name.
- Total number of test cases.
- Completed, skipped, and error counts.
- Aggregate metric scores.
- Individual test case results.
- Generated answers.
- Retrieved context.
- Evaluation reasons.
- Metric thresholds and success status.

### Aggregate Results

**Important:** Update this table from the latest `generator_eval_results.json` after confirming that it represents the full 10-case run. Do not publish estimated or historical scores as the latest final results.

| Metric | Latest Average |
|---|---:|
| Faithfulness | Update from latest JSON report |
| Answer Relevancy | Update from latest JSON report |
| Correctness | Update from latest JSON report |
| Completeness | Update from latest JSON report |

### Execution Status

| Status | Meaning |
|---|---|
| Completed | All four metrics finished for the test case |
| Partial | Some metric results are available, but the case did not finish fully |
| Skipped | Evaluation was not performed because approved retrieval context was unavailable |
| Error | An exception interrupted the test case |

A completed test case does not necessarily mean that all four metrics passed their thresholds. Completion and metric success must be reported separately.

## 11. Results Interpretation

| Observation | Possible Interpretation |
|---|---|
| Low faithfulness | Answer contains unsupported or contradictory claims |
| Low relevancy | Answer does not directly address the question |
| Low correctness | Answer contains factual inaccuracies |
| Low completeness | Important expected information is missing |
| High relevancy but low completeness | Answer is on-topic but does not explain enough |
| High correctness but low faithfulness | Answer may be correct but is not supported by retrieved context |

A strong generator should produce answers that are relevant, factually correct, complete, and grounded in retrieved context.

## 12. Known Issues and Limitations

### 12.1 Groq Rate Limits

The free Groq tier can return HTTP 429 errors when request or token limits are reached.

**Impact:**
- Evaluation calls may be delayed by retries.
- Some test cases may fail or remain incomplete.
- Full evaluation runs can take longer.

**Recommended improvements:**
- Execute evaluation in controlled batches.
- Reduce unnecessary prompt and context sizes.
- Preserve completed metric results.
- Resume failed cases instead of rerunning every test case.

### 12.2 Structured Output Reliability

The custom Groq judge parses JSON text and validates it using Pydantic. Malformed JSON or missing required fields can cause evaluation errors.

**Recommended improvements:**
- Test structured responses against actual DeepEval metric schemas.
- Add targeted validation tests.
- Record schema validation failures separately.

### 12.3 Retrieval Context Dependency

Faithfulness depends on the quality of retrieved context. If relevant information is missing from retrieved chunks, the generator may produce incomplete answers even when the underlying document contains the required information.

**Recommended improvements:**
- Analyze retrieval failures alongside generator failures.
- Improve chunking, embeddings, retrieval, and reranking where necessary.

### 12.4 LLM Judge Limitations

LLM-based evaluation is not a perfect substitute for human review. The judge may produce inconsistent scores or reasons.

**Recommended improvements:**
- Manually review a sample of results.
- Use well-defined evaluation criteria.
- Maintain fixed evaluation datasets and thresholds.
- Compare results across judge versions when making model changes.

### 12.5 Dataset Coverage

The current dataset contains 10 test cases based on one research paper. It is useful for initial component validation but does not establish general performance across all document types and domains.

**Recommended improvements:**
- Expand the dataset.
- Include difficult questions.
- Add ambiguous and multi-hop questions.
- Include insufficient-context scenarios.
- Add numerical and factual edge cases.

## 13. Improvement Roadmap

### Priority 1: Evaluation Reliability

- Implement retry handling for transient rate-limit failures.
- Preserve successful metric results when another metric fails.
- Add resume support for incomplete test cases.
- Track metric-level errors separately from test-case errors.

### Priority 2: Dataset Improvements

- Expand beyond 10 test cases.
- Add multi-hop reasoning questions.
- Add questions requiring information from multiple chunks.
- Add unanswerable questions.
- Add numerical and technical edge cases.
- Review expected facts for accuracy and completeness.

### Priority 3: Generator Quality

- Improve prompt instructions.
- Require answers to remain grounded in retrieved context.
- Encourage explicit acknowledgment when information is unavailable.
- Reduce unnecessary or unsupported explanations.
- Optimize context length and prompt structure.

### Priority 4: Evaluation Quality

- Add human-reviewed reference answers.
- Introduce additional evaluation criteria where useful.
- Validate LLM judge consistency.
- Compare judge scores against human assessments.
- Track metric-level trends across runs.

### Priority 5: Reporting and Observability

- Add historical evaluation comparisons.
- Track average scores and pass rates.
- Record failed and skipped test cases.
- Track token usage and evaluation latency.
- Integrate evaluation results into LangSmith monitoring.
- Add visual reports for metric trends.

## 14. Future Enhancements

1. Automated regression evaluation after code changes.
2. CI/CD integration for generator quality checks.
3. Evaluation dashboards.
4. Historical score comparisons.
5. Automated failure analysis.
6. Dataset versioning.
7. Judge model comparison.
8. Human feedback integration.
9. Evaluation of multiple document collections.
10. Performance and token-cost optimization.

## 15. Dependencies

| Dependency | Purpose |
|---|---|
| DeepEval | LLM evaluation |
| LangChain | LLM and RAG integration |
| `langchain-groq` | Groq model integration |
| Pydantic | Structured response validation |
| FAISS | Vector similarity search |
| Sentence Transformers | Embeddings and reranking |
| PyYAML | Configuration loading |

Project dependency versions are managed through `pyproject.toml` and `uv.lock`.

## 16. Final Summary

The Generator Component Evaluation provides a structured way to assess answer-generation quality in the existing RAG pipeline.

It evaluates four important dimensions:
- Faithfulness
- Answer Relevancy
- Correctness
- Completeness

The implementation reuses the existing RAG architecture and generates a detailed JSON evaluation report.

The current implementation establishes a foundation for generator quality measurement, regression testing, and future LLMOps improvements.

The next major objectives are to improve evaluation reliability, expand dataset coverage, and integrate automated quality checks into the CI/CD workflow.

---

**Project:** End-to-End-LLMOPs-Project  
**Evaluation Level:** Component Evaluation  
**Component:** Generator  
**Evaluation Framework:** DeepEval  
**LLM Judge:** Groq `openai/gpt-oss-20b`
