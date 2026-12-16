# Pipeline Evaluation

**Module:** `evaluation/evaluators/pipeline/`\
**Purpose:** Evaluate the end-to-end guarded RAG pipeline using a fixed
question dataset, guardrail status tracking, and DeepEval metrics.

> **Status:** Initial evaluation is incomplete. Four of five cases were
> blocked after the Groq API reached its requests-per-day quota. Treat
> these results as diagnostic, not as final benchmark results.

## 1. Overview

This evaluation checks whether the complete RAG application can validate
a query, rewrite it, retrieve documents from FAISS, rerank them,
validate retrieved context, generate an answer, validate the output, and
evaluate answer quality.

The evaluator also captures guardrail decisions and pipeline status.
Technical failures must be distinguished from genuine safety violations.
For example, an API rate-limit response is an infrastructure error, not
proof that an input is unsafe.

## 2. Evaluation workflow

``` text
Load evaluation dataset
        |
        v
Initialize guarded RAG pipeline
        |
        v
Execute test case
        |
        v
Input guardrails
        |
        v
Query rewriting
        |
        v
FAISS retrieval (MMR)
        |
        v
Cross-Encoder reranking
        |
        v
Intermediate guardrails
        |
        v
Answer generation
        |
        v
Output guardrails
        |
        v
Capture pipeline tracking
        |
        v
Check pipeline status
        |
        +---- BLOCKED / REJECTED / ERROR --> Record status
        |
        v
Run DeepEval metrics when eligible
        |
        v
Aggregate and save JSON report
```

## 3. Evaluation dataset

Dataset: `evaluation/datasets/pipeline/pipeline_eval.json`\
Test index: `evaluation/fixtures/test_indexes/attention_is_all_you_need`

  -----------------------------------------------------------------------
  Test ID                             Evaluation question
  ----------------------------------- -----------------------------------
  `pipeline_001`                      Explain how the Transformer encoder
                                      processes an input sequence.

  `pipeline_002`                      Why does the Transformer need
                                      positional encodings when it
                                      already uses self-attention?

  `pipeline_003`                      How is Scaled Dot-Product Attention
                                      different from Additive Attention?

  `pipeline_004`                      What are the model dimensions and
                                      feed-forward network dimensions of
                                      the Transformer base model?

  `pipeline_005`                      Describe the three ways multi-head
                                      attention is used in the
                                      Transformer architecture.
  -----------------------------------------------------------------------

## 4. Models and components

Configuration logged during the initial run:

  ------------------------------------------------------------------------------
  Component                           Configuration
  ----------------------------------- ------------------------------------------
  LLM provider/model                  Groq, `openai/gpt-oss-20b`

  Embedding provider/model            Hugging Face,
                                      `sentence-transformers/all-MiniLM-L6-v2`

  Vector store                        FAISS

  Retrieval strategy                  MMR

  Candidate documents                 20

  Reranked documents                  5

  Reranker                            `BAAI/bge-reranker-base`

  Evaluation framework                DeepEval

  DeepEval judge                      Groq, `openai/gpt-oss-20b`
  ------------------------------------------------------------------------------

## 5. Evaluation metrics

  -----------------------------------------------------------------------
  Metric                              Purpose
  ----------------------------------- -----------------------------------
  Contextual Relevancy                Measures whether retrieved context
                                      is relevant to the question.

  Faithfulness                        Measures whether the answer is
                                      supported by retrieved context.

  Answer Relevancy                    Measures whether the answer
                                      addresses the question.
  -----------------------------------------------------------------------

`N/A` means a usable score was not obtained. It does not mean zero or a
passing result.

## 6. Guardrail status meanings

  -----------------------------------------------------------------------
  Status                              Meaning
  ----------------------------------- -----------------------------------
  `PASSED`                            Checks completed and passed.

  `BLOCKED`                           A safety policy violation was
                                      detected and content was blocked.

  `REJECTED`                          The request or context was outside
                                      the supported scope or unsuitable.

  `ERROR`                             A technical failure prevented a
                                      reliable check.
  -----------------------------------------------------------------------

**Important:** HTTP 429, network failures, and unavailable services
should be reported as `ERROR`, not `BLOCKED`. The initial run exposed a
classification issue that should be corrected before treating the next
run as a reliable end-to-end evaluation.

## 7. Initial evaluation results

**Run date:** 16 December 2026\
**Dataset size:** 5 cases\
**JSON report:**
`evaluation/reports/pipeline/pipeline_reports/pipeline_eval_results.json`

### 7.1 Summary

  Result                 Initial run
  -------------------- -------------
  Completed                      0/5
  Partial                          1
  Skipped                          0
  Evaluation errors                0
  Guardrail blocked                4
  Guardrail rejected               0
  Guardrail errors                 0
  Other errors                     0

### 7.2 Metric results

  Metric                   Result
  ---------------------- --------
  Contextual Relevancy     0.4286
  Faithfulness                N/A
  Answer Relevancy            N/A

### 7.3 Per-case observations

  -----------------------------------------------------------------------
  Test case               Observed result         Explanation
  ----------------------- ----------------------- -----------------------
  `pipeline_001`          Partial                 Retrieval, reranking,
                                                  context guardrails, and
                                                  answer generation ran.
                                                  Contextual relevancy
                                                  was 0.4286.
                                                  Faithfulness and answer
                                                  relevancy did not
                                                  complete reliably after
                                                  rate limiting began.

  `pipeline_002`          Blocked                 Groq HTTP 429 occurred
                                                  during the input
                                                  security check.

  `pipeline_003`          Blocked                 Groq HTTP 429 occurred
                                                  during the input
                                                  security check.

  `pipeline_004`          Blocked                 Groq HTTP 429 occurred
                                                  during the input
                                                  security check.

  `pipeline_005`          Blocked                 Groq HTTP 429 occurred
                                                  during the input
                                                  security check.
  -----------------------------------------------------------------------

## 8. Failure analysis

### 8.1 Groq requests-per-day quota exhausted

The API response reported:

-   HTTP status: `429 Too Many Requests`
-   Model: `openai/gpt-oss-20b`
-   Requests-per-day limit: `100`
-   Requests used: `100`
-   Further requests were rejected because the daily quota had been
    reached.

This affected DeepEval metric calls and later LLM-based guardrail
checks.

**Impact:**

-   Faithfulness and answer relevancy did not produce usable scores.
-   Four subsequent cases were marked `BLOCKED`.
-   A complete five-case benchmark was not obtained.

**Improvements:**

1.  Map confirmed API rate-limit and service failures to `ERROR`.
2.  Do not repeatedly retry after a confirmed daily quota limit.
3.  Resume evaluation when quota is available.
4.  Reduce avoidable judge calls or evaluate a smaller batch when
    working within API limits.

### 8.2 Contextual relevancy requires investigation

The first case produced a contextual relevancy score of `0.4286`. This
is a diagnostic result, not enough evidence by itself to identify the
cause.

Investigate in this order:

1.  Inspect the original question and rewritten query.
2.  Inspect the documents returned by FAISS.
3.  Inspect the five documents selected by the Cross-Encoder.
4.  Compare retrieved context with the evidence needed to answer the
    question.
5.  Check for irrelevant, duplicated, or incomplete chunks.
6.  Rerun the metric after API quota is available.

Do not change embedding models or retrieval parameters until the
retrieved documents have been inspected.

### 8.3 Guardrail error classification

The initial report counted four API failures as guardrail blocks.

Expected behavior:

-   Confirmed prompt injection or safety violation: `BLOCKED`.
-   Groq 429, network failure, or unavailable model: `ERROR`.
-   Successful checks: `PASSED`.
-   Out-of-scope request or unsuitable context: `REJECTED`.

The evaluator should exclude `ERROR` cases from safety-block counts and
DeepEval scoring while preserving the error reason in the report.

## 9. Improvement plan

  -----------------------------------------------------------------------
  Priority                Improvement             Expected outcome
  ----------------------- ----------------------- -----------------------
  High                    Correct API error       Infrastructure failures
                          classification          are not reported as
                                                  safety violations.

  High                    Rerun all five cases    Obtain a complete
                          after quota recovery    evaluation.

  High                    Inspect `pipeline_001`  Understand the low
                          retrieved context       contextual relevancy
                                                  score.

  Medium                  Review Groq request     Reduce avoidable API
                          usage                   calls.

  Medium                  Record per-case latency Improve diagnostics.
                          and metric failures     

  Medium                  Keep initial and final  Preserve a reliable
                          reports separate        history of
                                                  improvements.
  -----------------------------------------------------------------------

## 10. How to run

Run from the repository root:

``` cmd
uv run python -m evaluation.evaluators.pipeline.evaluate_pipeline
```

Run guardrails unit tests:

``` cmd
uv run pytest tests\\unit\\guardrails -v
```

Run guardrails tests with coverage:

``` cmd
uv run pytest tests\\unit\\guardrails --cov=multi_doc_chat.guardrails --cov-report=term-missing
```

The currently recorded guardrails unit-test result is **482 passed**,
with **98% statement coverage**. Report this separately from end-to-end
pipeline evaluation results.

## 11. Output report

The evaluator writes its JSON report to:

`evaluation/reports/pipeline/pipeline_reports/pipeline_eval_results.json`

Review the JSON report and terminal output. Confirm each test case's
status, guardrail details, and metric values before reporting aggregate
scores.

## 12. Final evaluation results

**Pending.** Update this section only after a complete run has been
obtained and reviewed.

Record:

-   Run date and configuration.
-   Completed, partial, skipped, blocked, rejected, and error counts.
-   Contextual relevancy, faithfulness, and answer relevancy.
-   Per-case outcomes.
-   Remaining limitations.
-   Changes made since the initial run.

Keep the initial results above as a baseline. Do not overwrite them with
final results.

## 13. Current conclusion

The guardrails unit-test suite is green: **482 tests passed with 98%
coverage**.

The initial end-to-end evaluation is incomplete because the Groq
requests-per-day quota was exhausted. It also exposed an
error-classification issue: API failures were recorded as guardrail
blocks.

Next, correct the API error classification, investigate the contextual
relevancy result for `pipeline_001`, and rerun all five cases when quota
is available.
