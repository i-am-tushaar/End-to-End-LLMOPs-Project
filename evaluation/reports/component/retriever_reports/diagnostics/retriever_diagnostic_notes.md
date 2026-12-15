# Retriever Diagnostic Notes

**Project:** End-to-End-LLMOPs-Project  
**Date:** 13 December 2026  
**Evaluation Type:** Retriever Diagnostic  
**Status:** Baseline Established

---

## 1. Objective

Compare three retrieval strategies:

1. FAISS Similarity Search
2. Similarity Search + Cross-Encoder Reranking
3. Maximum Marginal Relevance (MMR)

The objective is to investigate retrieval performance on two diagnostic queries, Q6 and Q9.

## 2. Model and Retrieval Configuration

| Component | Configuration |
|---|---|
| Vector Database | FAISS |
| Embedding Model | sentence-transformers/all-MiniLM-L6-v2 |
| Reranker | BAAI/bge-reranker-base |
| Reranker Device | CPU |
| Final Top K | 3 |
| MMR Fetch K | 20 |
| MMR Lambda | 0.5 |

## 3. Diagnostic Results

| Query | Similarity | Cross-Encoder | MMR |
|---|---:|---:|---:|
| Q6: Decoder Masking | 1/3 | 1/3 | 0/3 |
| Q9: Positional Encoding | 0/3 | 0/3 | 0/3 |

**Note:** These values represent keyword matches among the top three results. They are diagnostic indicators, not formal semantic relevance metrics.

## 4. Query-Level Findings

### Q6: Decoder Masking

Question: Why does the Transformer decoder use masking during self-attention?

- A relevant decoder masking passage was found in the initial candidate pool.
- Cross-Encoder ranked a relevant passage first.
- Similarity and MMR did not demonstrate better results in this diagnostic comparison.

### Q9: Positional Encoding

Question: How does the Transformer know the order of words without using recurrence?

- Relevant positional encoding passages were present in the initial FAISS candidate pool.
- Similarity top 3 did not contain keyword-matching passages.
- Cross-Encoder top 3 did not contain keyword-matching passages.
- MMR top 3 did not contain keyword-matching passages.

## 5. Known Issue

**Issue ID:** RET-001  
**Issue:** Positional Encoding Retrieval Failure  
**Status:** Open  
**Priority:** Medium

Relevant positional encoding chunks were retrieved in the initial candidate pool but were not ranked in the final top three.

Further investigation is required into query formulation, candidate ranking, document chunk quality and reranker performance.

## 6. Baseline Decision

The current retriever implementation and configuration will remain unchanged during Generator Component Evaluation.

The unresolved Q9 issue will be revisited after Full RAG Pipeline Evaluation.

## 7. Related Files

- `retriever_eval_results.json`
- `retriever_relevance_results.json`
- `retrieval_strategy_comparison.json`
- `retriever_diagnostic_2026-12-13.txt`

## 8. Conclusion

The current retriever diagnostic baseline has been documented.

Generator Component Evaluation can proceed using the existing retriever configuration. Further retrieval optimization will be based on end-to-end evaluation findings.
