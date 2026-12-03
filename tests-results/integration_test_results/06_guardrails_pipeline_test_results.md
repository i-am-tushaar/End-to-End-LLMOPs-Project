# Guardrails Pipeline — Integration Test Results

## 1. Overview

- **Test file:** `tests/integration/06_test_guardrails_pipeline.py`
- **Testing framework:** Pytest
- **Latest recorded result:** **4 passed**
- **Status:** PASSED

## 2. Purpose

This suite checks the Guardrails manager as part of the RAG workflow rather than testing only isolated helper methods. It verifies representative safe and unsafe paths through the pipeline.

## 3. Scenarios covered

| Scenario | Expected behaviour |
|---|---|
| Safe RAG flow | A normal in-scope request can proceed through the Guardrails pipeline |
| Unsafe input | Unsafe user input is identified and blocked or rejected according to the guardrail decision |
| Unsafe retrieved context | Unsafe or disallowed retrieved content is identified before it is used downstream |
| Unsafe generated output | Unsafe generated content is detected by output checks |

## 4. Execution command

```cmd
pytest tests/integration/06_test_guardrails_pipeline.py -v
```

## 5. Result

The latest shared execution recorded **4 passed**. No failures were reported in that run.

## 6. Limitations

- The four scenarios cover representative paths, not every possible attack or document.
- Mocked LLM/model dependencies do not prove live-provider behaviour.
- A passing test suite does not guarantee zero false positives or false negatives in safety classifiers.
- Semantic quality, detection precision/recall, and production latency require separate evaluation.

**Final status: 4 passed, 0 failed (latest recorded run).**
