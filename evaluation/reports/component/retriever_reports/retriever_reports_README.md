# Retriever Reports

## 1. Purpose

This folder contains the reports produced by the retriever evaluation work in the End-to-End Multi-Document RAG LLMOps project.

It is organized into two parts:

1. **Main component evaluation report**: evaluates retrieved context using DeepEval.
2. **Diagnostics**: investigates retrieval behavior, compares retrieval strategies, and evaluates retrieved chunks using human relevance labels.

These two parts are complementary. They use different evaluation methods and their scores should not be treated as interchangeable.

## 2. Folder Structure

```text
retriever_reports/
│
├── README.md
├── retriever_eval_results.json
│
└── diagnostics/
    ├── retrieval_strategy_comparison.json
    ├── retriever_diagnostic_2026-12-13.txt
    ├── retriever_diagnostic_notes.md
    └── retriever_relevance_results.json
```

## 3. Main Report

### `retriever_eval_results.json`

**What it is**

The main component-level retriever evaluation report produced by:

```text
evaluation/evaluators/component/retriever/evaluate_retriever.py
```

**What it evaluates**

The evaluator loads the configured FAISS index for each test case, retrieves document chunks using the configured retrieval strategy (currently MMR), and measures the retrieved context with two DeepEval metrics:

- **Contextual Precision**: evaluates whether retrieved context is relevant and appropriately ranked.
- **Contextual Recall**: evaluates how much of the information needed to answer the question is present in the retrieved context.

**Where its inputs come from**

- Test cases: `evaluation/datasets/component/retriever/retriever_eval.json`
- Model, retriever, threshold and path settings: `evaluation/config/evaluation_config.yaml`
- Embeddings: initialized through the project's `ModelLoader`
- Judge: configured Groq model, currently `openai/gpt-oss-20b`
- Vector indexes: `evaluation/fixtures/test_indexes/`

**What the report contains**

The evaluator writes the generation timestamp, dataset name and version, embedding and judge model names, retrieval settings, metric thresholds, total test-case count, and per-test-case results. Per-case results include retrieval details and metric scores, pass status and reasons when configured.

**How to generate it**

Run from the repository root:

```cmd
uv run python -m evaluation.evaluators.component.retriever.evaluate_retriever
```

Metric measurement sends inference requests to the configured Groq judge. Check API availability and quota before running.

**Important:** The current evaluator uses the dataset's `expected_output` as both `actual_output` and `expected_output` in its DeepEval test case. This is a reference-answer proxy because this component evaluation focuses on retrieved context rather than generating a new answer. Interpret the metric scores with this design limitation in mind.

The report is written to this folder and may be overwritten by a later run. Back it up first if you need to preserve an earlier run.

## 4. Diagnostics Folder

The `diagnostics/` folder contains supporting investigations that were carried out separately from the DeepEval component evaluation.

### 4.1 `retrieval_strategy_comparison.json`

**Purpose**

Stores the retrieval candidates and comparison data used to inspect three retrieval approaches:

1. Similarity Search
2. Similarity Search followed by Cross-Encoder reranking
3. FAISS MMR

**How it was produced**

The diagnostic workflow retrieved candidate chunks for the retriever evaluation questions from the `Attention Is All You Need` paper. For the Cross-Encoder approach, the candidate pool was reranked using `BAAI/bge-reranker-base`, with 20 candidates reranked and the top 3 selected in the recorded run.

**What it is used for**

- Inspect which chunks each strategy retrieves.
- Compare ranking differences.
- Identify relevant and irrelevant chunks.
- Supply candidates for the human relevance annotation process.

This file is the candidate/comparison source for the human-labelled relevance report. It is not the DeepEval report.

### 4.2 `retriever_diagnostic_2026-12-13.txt`

**Purpose**

A timestamped diagnostic run log for two difficult retriever questions:

- **Q6:** Decoder masking.
- **Q9:** Positional encoding.

**How it was produced**

The diagnostic script inspected the FAISS candidate pool and compared the top-three results from Similarity Search, Similarity Search with Cross-Encoder reranking, and MMR. The log includes retrieved text, page information, ranks and keyword-match observations.

**Recorded observations**

The diagnostic log reports the following keyword-match counts in the top three results:

| Query | Similarity | Similarity + Cross-Encoder | MMR |
|---|---:|---:|---:|
| Q6: Decoder masking | 1/3 (33.33%) | 1/3 (33.33%) | 0/3 (0.00%) |
| Q9: Positional encoding | 0/3 (0.00%) | 0/3 (0.00%) | 0/3 (0.00%) |

These are keyword-match observations from this diagnostic run. They are **not** Precision@3, Recall@3, MRR, or DeepEval metric scores.

**What it is used for**

- Understand why a particular query may retrieve weak chunks.
- Inspect the actual text returned by each strategy.
- Identify retrieval and ranking issues for further investigation.

### 4.3 `retriever_diagnostic_notes.md`

**Purpose**

A human-readable explanation of the diagnostic investigation and its findings.

**How it was produced**

It documents and interprets the diagnostic work recorded in the dated text log, including the problem queries and strategy observations.

**What it is used for**

- Give developers and reviewers a readable explanation without requiring them to parse the full terminal log.
- Preserve the reasoning and observations from the investigation.
- Provide context for future retriever improvements.

Use the dated `.txt` file when the detailed run output is needed, and this Markdown file for the explanatory summary.

### 4.4 `retriever_relevance_results.json`

**Purpose**

Contains human-labelled relevance judgments for the retrieved candidates from the strategy comparison.

**How it was produced**

The candidates in `retrieval_strategy_comparison.json` were reviewed query by query. Each candidate was labelled:

- `true`: the chunk directly helps answer that query.
- `false`: the chunk is unrelated or only shares general terminology.

A relevance note explains the reason for each judgment. Relevance is query-specific: the same chunk can be relevant to one query and irrelevant to another.

**Recorded annotation summary**

| Item | Result |
|---|---:|
| Queries annotated | 10 |
| Candidates labelled | 60 |
| Relevant candidates | 24 |
| Not-relevant candidates | 36 |
| Unlabelled candidates | 0 |
| Relevant share | 40% |
| Not-relevant share | 60% |

All 10 queries (`retriever_001` through `retriever_010`) were annotated. No candidates were left unlabelled.

**What it is used for**

The annotations provide reference relevance labels for calculating ranking metrics such as:

- **Precision@3**: proportion of the top three retrieved candidates that are relevant.
- **Recall@3**: proportion of the relevant annotated candidates retrieved in the top three, according to the evaluation's defined candidate pool.
- **MRR (Mean Reciprocal Rank)**: measures how highly the first relevant result appears.

These ranking measures help compare retrieval strategies against human relevance judgments. They are different from DeepEval Contextual Precision and Contextual Recall.

### 4.5 Q6 and Q9 Diagnostic Conclusion

A follow-up diagnostic inspected the full 20-candidate FAISS pool and then scored the candidates with the `BAAI/bge-reranker-base` Cross-Encoder. The Cross-Encoder scores were calculated once per query, and the candidates were sorted by those scores.

#### Q6: Decoder Masking

- The initial FAISS candidate pool contained keyword-matching chunks at several ranks, including ranks 3, 4, 5 and 7.
- The Cross-Encoder promoted the decoder-masking chunk from FAISS rank 4 to Cross-Encoder rank 1, with a score of `0.6750`.
- The top-three keyword-match counts were 1/3 for Similarity, 1/3 for Similarity + Cross-Encoder, and 0/3 for MMR.

**Conclusion:** The Cross-Encoder successfully promoted the identified decoder-masking passage to the first position. However, the top-three keyword-match count remained 1/3, so this result should be described as an improvement in the position of that passage, not an overall increase in the number of keyword matches.

#### Q9: Positional Encoding

- The initial FAISS candidate pool contained a potentially relevant passage at FAISS rank 16. It described replacing sinusoidal positional encodings with learned positional embeddings.
- The Cross-Encoder placed this passage at rank 10, with a score of `0.1036`, outside the top three.
- The Cross-Encoder's top-three results were unrelated to the positional-encoding query.
- Similarity, Similarity + Cross-Encoder, and MMR each returned 0/3 keyword-matching chunks in the top three.

**Conclusion:** Q9 remains an unresolved retrieval and ranking limitation. At least one potentially relevant passage was present in the 20-candidate pool, but it was not promoted into the top three. The result warrants further investigation of query formulation, candidate retrieval and reranker behavior.

#### Overall Findings and Next Steps

- The Q6 result shows that the Cross-Encoder can promote an identified relevant passage when it is present in the candidate pool.
- The Q9 result shows that having a potentially relevant passage in the candidate pool does not guarantee that it will rank in the top three.
- These focused checks cover only Q6 and Q9. Keyword matching is a simple diagnostic aid, not a substitute for human relevance judgments or formal ranking metrics.
- The results should be considered alongside the broader human-labelled ranking evaluation in `retriever_relevance_results.json`, not used alone to declare a winning retrieval strategy.
- The production retriever and reranker implementations were not changed as part of this diagnostic investigation.

**Next step:** Proceed with generator and end-to-end RAG pipeline evaluation, while recording Q9 as a known retriever limitation. Revisit query formulation and reranking optimization after reviewing the pipeline results. Avoid rerunning the full Groq-judged retriever evaluation while the API quota is unavailable; use the existing reports until quota is available.

## 5. How the Files Relate

The diagnostic and annotation workflow follows this sequence:

```text
Retriever evaluation questions
             |
             v
Run retrieval strategies
             |
             v
retrieval_strategy_comparison.json
             |
             v
Review retrieved candidates
             |
             v
Assign query-specific relevance labels
             |
             v
retriever_relevance_results.json
             |
             v
Calculate ranking metrics
Precision@3 / Recall@3 / MRR
             |
             v
Compare retrieval strategies
```

The dated diagnostic log and diagnostic notes provide a focused investigation of Q6 and Q9 alongside this broader comparison and annotation work.

The separate DeepEval workflow is:

```text
retriever_eval.json + evaluation_config.yaml
                    |
                    v
            evaluate_retriever.py
                    |
                    v
             FAISS retrieval
                    |
                    v
           DeepEval + Groq judge
                    |
             +------+------+
             |             |
             v             v
      Contextual       Contextual
       Precision         Recall
             |             |
             +------+------+
                    |
                    v
       retriever_eval_results.json
```

## 6. Which Report Should I Read?

| If you want to... | Open this file |
|---|---|
| See the main DeepEval retriever evaluation scores | `retriever_eval_results.json` |
| Inspect retrieved candidates from different strategies | `diagnostics/retrieval_strategy_comparison.json` |
| See the detailed Q6 and Q9 diagnostic output | `diagnostics/retriever_diagnostic_2026-12-13.txt` |
| Understand the Q6 and Q9 findings quickly | `diagnostics/retriever_diagnostic_notes.md` |
| Review human relevance labels and annotation totals | `diagnostics/retriever_relevance_results.json` |

## 7. Interpretation and Limitations

- The main DeepEval report evaluates retrieved context with an LLM judge. Its scores are not the same as human-labelled ranking metrics.
- The diagnostic log's keyword-match percentages are simple diagnostic observations, not formal ranking metrics.
- The human relevance results depend on the quality and consistency of the manual labels.
- The reported annotation totals (10 queries, 60 candidates, 24 relevant and 36 not relevant) describe the annotation dataset, not the performance score of a retrieval strategy.
- Do not infer an overall winning strategy from the Q6/Q9 keyword-match counts alone. Use the full candidate comparison and the calculated ranking metrics.
- In the follow-up diagnostic, Q6's identified decoder-masking passage moved from FAISS rank 4 to Cross-Encoder rank 1; this demonstrates a ranking improvement for that passage, not a higher top-three keyword-match count.
- For Q9, a potentially relevant positional-encoding passage was present at FAISS rank 16 and moved to Cross-Encoder rank 10, so it remained outside the top three. Treat Q9 as an unresolved limitation rather than evidence that the reranker is universally ineffective.
- The diagnostic files are historical evidence. Keep them when regenerating the main DeepEval report.
- Check the report timestamp before comparing results from different runs.

## 8. Summary

This folder keeps two complementary views of retriever quality:

1. **DeepEval component evaluation** measures the quality of retrieved context using Contextual Precision and Contextual Recall.
2. **Retrieval diagnostics** explain retrieval behavior, compare Similarity, Cross-Encoder reranking and MMR, and use human relevance annotations to support ranking evaluation with Precision@3, Recall@3 and MRR. The focused Q6/Q9 follow-up is documented in Section 4.5, including the Q6 ranking improvement and the unresolved Q9 limitation.

Keeping these workflows and their reports separate makes the evaluation process easier to inspect, reproduce and explain.
