# Guardrails Module (Short Guide)

**Project:** End to End LLMOps | **Folder:** `guardrails/`

## 1. What and Why

**Guardrails** are runtime safety checks placed around the multi document RAG app. They check the user's question, the retrieved documents and the generated answer. They complement evaluation, testing and monitoring, but do not replace them.

Without them, the app may accept malicious input, follow prompt injection instructions hidden in a question or document, answer from irrelevant context, expose personal data, or return toxic or unsupported content.

The checks run at three points:

1. **Input:** screen the question before any processing.
2. **Intermediate:** inspect and filter the retrieved documents before generation.
3. **Output:** assess and clean the answer before returning it.

## 2. Workflow

```text
USER QUESTION
   → INPUT GUARDRAILS: validation and length, prompt injection or jailbreak, abusive request and input toxicity
   → DOCUMENT RETRIEVAL
   → INTERMEDIATE GUARDRAILS: document safety, scope classification, context quality, PII filtering
   → LLM ANSWER GENERATION
   → OUTPUT GUARDRAILS: evidence check, output toxicity, sensitive extraction refusal, PII redaction
   → SAFE ANSWER
```

A failed check can stop processing at its stage. Some checks are optional and run only if an LLM, embeddings, an ML classifier or an NER model is configured.

## 3. Folder Structure

```text
guardrails/
├── input/
│   └── toxicity.py              input toxicity and abusive request checks
├── output/
│   ├── output_safety.py         final refusal and PII redaction
│   ├── output_toxicity.py       toxicity in the generated answer
│   ├── pii_detection.py         regex PII detection utility
│   └── hallucination_check.py   answer versus evidence
└── guardrails_manager.py        coordinates everything
```

This tree shows the modules touched by the toxicity split. The other modules (`input_safety.py`, `prompt_injection.py`, `scope_validation.py`, `document_safety.py`, `context_validation.py`, `pii_filtering.py`) sit in their own stage folders.

Each module has one job. `guardrails_manager.py` runs them in the three stages.

## 4. Modules

| Module | Stage | What it does |
|---|---|---|
| `input_safety.py` | Input | Rejects input that is not a string, is empty or exceeds 5,000 characters, then runs an initial injection check. `validate_input()` raises `TypeError` or `ValueError` |
| `prompt_injection.py` | Input and documents | Detects attempts to override instructions or manipulate the model. See the methods below |
| `input/toxicity.py` | Input | `detect_toxicity()` finds abusive or threatening language in the question. `is_abusive_content_request()` finds requests to produce insulting or harassing content |
| `scope_validation.py` | Intermediate | Uses the LLM to classify the question against the retrieved context as `IN_SCOPE`, `OUT_OF_SCOPE` or `MIXED_SCOPE`, then validates the JSON reply. The prompt treats document text as untrusted |
| `document_safety.py` | Intermediate | Checks each retrieved document with rules, then optional ML and LLM checks, and splits them into safe and blocked |
| `context_validation.py` | Intermediate | Checks documents exist, have enough content and count, are relevant and sufficient |
| `pii_filtering.py` | Intermediate | Redacts email, phone, Aadhaar like, PAN like and credit card like values in documents. Optional spaCy NER finds person and location names |
| `hallucination_check.py` | Output | Uses the LLM to compare the answer's claims with the retrieved evidence. Status: `SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED` or `EVALUATION_ERROR` |
| `output_toxicity.py` | Output | `check_output_toxicity()` (used by the manager) calls `detect_output_toxicity()` to check the answer for abusive or threatening patterns. Returns a decision and a reason |
| `output_safety.py` | Output | Returns a fixed refusal for requests that try to extract sensitive personal data, otherwise redacts PII in the answer. It does **not** check toxicity |
| `pii_detection.py` | Utility | Regex detection of emails, Aadhaar like and PAN like numbers, phone numbers and addresses that follow recognized labels. Used by `output_safety.py` |
| `guardrails_manager.py` | All | Central coordinator (section 6) |

**Why toxicity is split in two:** Input and output toxicity now live in separate modules (`input/toxicity.py` and `output/output_toxicity.py`) with separate test files. Their patterns are kept independently, so changing one never changes the other. Both are pattern based, with no ML or Groq classifier.

**Prompt injection methods** (`prompt_injection.py`):

1. **Rules (always on):** regular expressions for known injection and jailbreak patterns.
2. **ML (optional):** a cached Hugging Face prompt injection classifier with a 0.80 decision threshold.
3. **LLM (optional):** the supplied LLM labels content `SAFE`, `PROMPT_INJECTION` or `JAILBREAK`.

`check_prompt_security()` runs the rules first, then the optional checks only if the earlier ones pass. `check_retrieved_content()` applies the rule checks to retrieved text.

**Document safety behavior:**

1. A rule match blocks the document immediately.
2. If ML flags a document and no LLM is available to review it, the result is `REVIEW_REQUIRED` and the document is blocked.
3. A classifier error or malformed result can produce `CHECK_ERROR`.

**Context validation:** Relevance uses cosine similarity between the query and document embeddings, with a default threshold of `0.50`. With no embeddings or LLM supplied, basic document validation alone can pass.

## 5. Detection Methods

| Method | Used for |
|---|---|
| Rules and regex | Input validation, injection and toxicity patterns, PII patterns, sensitive extraction |
| ML | Prompt injection and document security, when enabled |
| LLM | Prompt security, scope, context assessment, evidence assessment |
| Embedding similarity | Context relevance |

Not every module uses every method. Optional checks run only when enabled and when the needed model is supplied.

## 6. The Guardrails Manager

`GuardrailsManager` reuses the app's existing LLM and embedding objects, and never loads separate ones.

| Parameter | Purpose |
|---|---|
| `llm` | Existing LLM for LLM based checks |
| `embeddings` | Existing embedding model for context similarity |
| `use_ml` | Turns prompt injection ML checks on or off |
| `use_ner` | Turns NER based PII detection on or off |
| `similarity_threshold` | Context similarity threshold, default `0.50` |

| Method | Stage |
|---|---|
| `check_input()` | Input |
| `check_retrieved_context()` | Intermediate |
| `check_output()` | Output |

**Execution order:**

*Input stage*

1. Validate type, content and length.
2. Run `check_input_safety()`.
3. Run the fuller `check_prompt_security()` with optional ML and LLM checks.
4. Check for an abusive content request.
5. Check input toxicity.
6. Continue only if everything passes.

*Intermediate stage*

1. Run `check_documents_safety()` and stop if it fails.
2. Keep the safe documents and build the context text.
3. If an LLM is supplied, classify scope. Stop on `OUT_OF_SCOPE`, continue on `IN_SCOPE` and `MIXED_SCOPE`. Without an LLM, scope checking is skipped.
4. Run context quality checks.
5. Filter PII from the safe documents.
6. Return the filtered documents and diagnostics.

*Output stage*

1. Run the evidence check against the retrieved context. Stop on `EVALUATION_ERROR`.
2. Check output toxicity.
3. Apply the sensitive extraction refusal or PII redaction.
4. Return the answer and the check details.

Every check returns a decision plus details such as a reason, category, confidence or counts, so tests and logs can inspect them.

## 7. Limitations to Know

1. **Optional models:** ML, NER, embedding and LLM checks depend on configuration. Basic rule checks work without them.
2. **Repeated injection checks:** The input path runs injection rules in both `check_input_safety()` and `check_prompt_security()`, so some work is repeated.
3. **Scope needs an LLM:** The manager skips scope classification when none is supplied.
4. **Evidence policy gap:** The manager stops only on `EVALUATION_ERROR`. It does **not** block `UNSUPPORTED` or `PARTIALLY_SUPPORTED` answers, which are returned only as diagnostics. Review this policy and cover it with tests.
5. **PII:** Regex and NER find likely patterns, not verified identity data. False positives and misses are possible. Address detection needs recognizable labels.
6. **Toxicity:** Input and output checks use predefined patterns, not a semantic classifier, so they may miss indirect or context dependent abuse.
7. **Refusal path:** A sensitive extraction request returns the fixed refusal through the manager's normal success path.
8. **Evidence checks:** They estimate support from the supplied context. They cannot prove truth beyond that context.

## 8. Testing

**Test plan:**

1. **Unit tests:** Test each module with safe, unsafe, empty, malformed and boundary inputs.
2. **Mock models:** Mock LLM, embedding and classifier replies so tests are repeatable and need no API.
3. **Manager tests:** Verify call order and whether processing stops or continues correctly.
4. **RAG integration tests:** Confirm filtered documents and guarded answers flow through the app.
5. **Regression tests:** Keep a test for every safety issue found, so later changes cannot bring it back.

Tests should check reasons, categories, redacted content and stage behavior, not only the final pass or fail.

**Latest recorded results** (after splitting input and output toxicity):

| Test area | File or command | Result |
|---|---|---:|
| Input toxicity | `tests/unit/guardrails/input/test_toxicity.py` | 11 passed |
| Output toxicity | `tests/unit/guardrails/output/test_output_toxicity.py` | 8 passed |
| Complete guardrails suite | `pytest tests/unit/guardrails -v` | 432 passed in 44.95 seconds |

The manager integration tests also passed, including output toxicity failure handling and the successful output path. This covers the guardrails tests only, not a rerun of the whole project suite.

## 9. Summary

| When | What happens |
|---|---|
| Before retrieval | The question is validated and screened |
| After retrieval | Documents are inspected, scope and context quality are checked, and PII is filtered |
| After generation | The answer is checked for evidence support and toxicity, then refused or redacted if needed |
| Throughout | `GuardrailsManager` coordinates the checks and returns diagnostics |

The design gives each module one job, combines rule checks with optional ML and LLM checks, and reuses the app's configured models. Input and output toxicity now have separate modules and separate tests, and the latest recorded guardrails run passed all 432 tests.
