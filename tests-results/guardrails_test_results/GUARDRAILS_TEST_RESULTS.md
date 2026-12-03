# Guardrails Test Results

## 1. Purpose

This report documents tests for the Guardrails architecture implemented in `multi_doc_chat/guardrails/`. Guardrails are tested at three pipeline stages: input, intermediate retrieved context, and output. A manager coordinates these stages.

## 2. Test structure

```text
tests/unit/guardrails/
├── conftest.py
├── test_fixtures.py
├── test_guardrails_manager.py
├── input/
│   ├── input safety tests
│   ├── prompt injection tests
│   ├── scope validation tests
│   └── toxicity tests
├── intermediate/
│   ├── context validation tests
│   ├── document safety tests
│   └── PII filtering tests
└── output/
    ├── hallucination check tests
    ├── output safety tests
    └── PII detection tests
```

The labels above describe the tested components. The exact filenames are available from the corresponding source test directory.

## 3. Latest verified results

| Test suite | Result | Execution time |
|---|---:|---:|
| Guardrails unit tests | **428 passed** | 10.25 seconds |
| Guardrails pipeline integration | **4 passed** | Not recorded |
| Safety regression tests | **12 passed** | Not recorded |

All results are from previously shared executions. They were not rerun while preparing this document.

## 4. Unit-test coverage by stage

### Input guardrails
Tests the handling of incoming user queries, including:
- Input validation and invalid/empty/oversized input handling.
- Prompt-injection pattern detection.
- Scope classification outcomes such as `IN_SCOPE`, `OUT_OF_SCOPE`, and `MIXED_SCOPE`.
- Input toxicity and unsafe-input handling.

### Intermediate guardrails
Tests retrieved content before it is passed to the generator, including:
- Document safety checks.
- Context validation and relevance/quality checks.
- PII detection and filtering in retrieved content.

### Output guardrails
Tests generated answers before they are returned, including:
- Hallucination/grounding verification.
- Output safety and toxicity handling.
- Detection and redaction of supported PII patterns.

### Guardrails manager
Tests orchestration of the input, intermediate, and output checks, including expected decisions and handling of mocked model responses.

**Note:** The available evidence confirms 428 tests for the complete Guardrails unit folder. It does not provide separate numeric counts for input, intermediate, output, and manager subfolders. Those counts are deliberately not fabricated.

## 5. Pipeline integration scenarios

The integration suite `tests/integration/06_test_guardrails_pipeline.py` verifies four representative scenarios:

| Scenario | Expected outcome |
|---|---|
| Safe RAG request | The request proceeds through the Guardrails pipeline |
| Unsafe user input | Unsafe input is detected and prevented from proceeding |
| Unsafe retrieved context | Unsafe retrieved content is identified before generation |
| Unsafe generated output | Unsafe output is detected before being returned |

Latest recorded result: **4 passed, 0 failed**.

## 6. Safety regression scenarios

`tests/regression/test_safety_regression.py` protects previously fixed safety behaviours. The latest recorded result is **12 passed, 0 failed**.

The scenarios include sensitive-information extraction attempts, safe refusal behaviour, PII redaction for supported patterns (including email, phone, and Aadhaar), preservation of benign answers, and avoiding unnecessary blocking of unrelated educational questions.

## 7. Test fixtures and model dependencies

The Guardrails unit suite uses shared fixtures for sample queries, malicious queries, sample documents, empty document lists, and mocked LLM/embedding objects. This keeps unit tests deterministic and avoids unnecessary live model/API calls.

A passing mocked test verifies the component's behaviour for the supplied mock response. It does not prove that a live Groq model or external provider will always return the same decision.

## 8. Commands

```cmd
pytest tests/unit/guardrails -v
pytest tests/integration/06_test_guardrails_pipeline.py -v
pytest tests/regression/test_safety_regression.py -v
```

## 9. Limitations

- The test cases cover defined examples, not every possible adversarial input.
- Regex-based PII and injection checks can miss unseen patterns or flag benign text.
- Model-based checks can vary with model response, prompt, provider availability, and rate limits.
- Semantic metrics such as precision, recall, and false-positive/false-negative rates require a labelled evaluation dataset; passing pytest tests alone does not establish those metrics.

## 10. Conclusion

The latest recorded evidence shows **428 Guardrails unit tests**, **4 Guardrails pipeline integration tests**, and **12 safety regression tests** passing. Together, these results provide test coverage for the Guardrails components, their pipeline integration, and selected safety behaviours.
