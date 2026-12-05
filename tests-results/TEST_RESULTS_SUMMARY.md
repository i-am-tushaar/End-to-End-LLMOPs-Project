# End-to-End LLMOps Project — Test Results

## 1. Latest verified results

The following results are based on test executions previously shared for the current implementation. They have not been rerun while preparing this report.

| Test suite | Result | Notes |
|---|---:|---|
| `tests/unit/guardrails/` | **432 passed in 44.95s** | Latest verified Guardrails run after input/output toxicity separation |
| Input toxicity focused tests | **11 passed in 0.42s** | Included in the 432 Guardrails tests |
| Output toxicity focused tests | **8 passed in 0.17s** | Included in the 432 Guardrails tests |
| `tests/unit/` | **562 passed in 11.57s** | Previously recorded aggregate run; not rerun after the latest Guardrails changes |
| `tests/unit/prompts/` | **10 passed in 0.18s** | Previously recorded focused run |
| `tests/integration/06_test_guardrails_pipeline.py` | **4 passed** | End-to-end Guardrails integration scenarios |
| `tests/regression/test_safety_regression.py` | **12 passed** | Safety and PII regression scenarios |

The 11 input-toxicity tests and 8 output-toxicity tests are included within the 432 Guardrails total. The 432 Guardrails result is newer than the previously recorded 562-test aggregate; because the complete unit suite was not rerun after the toxicity split, do not combine these numbers or claim a newly verified aggregate total.

The individual counts for `config`, `core`, `ingestion`, and `retrieval` were not available in the shared overall output, so they are not estimated here.

## 2. Current test folder structure

```text
tests/
├── conftest.py
├── api/
│   └── test_main.py
├── integration/
│   ├── 01_test_document_ingestion.py
│   ├── 02_test_retrieval_chain.py
│   ├── 03_test_chat_with_history.py
│   ├── 04_test_api_upload_chat.py
│   ├── 05_test_config_model.py
│   └── 06_test_guardrails_pipeline.py
├── regression/
│   └── test_safety_regression.py
└── unit/
    ├── config/
    ├── core/
    ├── guardrails/
    │   ├── conftest.py
    │   ├── test_fixtures.py
    │   ├── test_guardrails_manager.py
    │   ├── input/
    │   ├── intermediate/
    │   └── output/
    ├── ingestion/
    ├── prompts/
    └── retrieval/
```

This tree reflects the latest known implemented structure. Run `tree tests /F` from the project root if filenames have changed since this report was prepared.

## 3. What each top-level test folder verifies

### `tests/unit/`
Tests individual functions and classes in isolation. External dependencies such as LLMs, embeddings, and services are mocked where appropriate.

- `config/`: configuration loading and validation.
- `core/`: shared core utilities and model-related components.
- `ingestion/`: file handling, document loading, splitting, metadata, and ingestion behaviour.
- `retrieval/`: retrieval and RAG component behaviour.
- `prompts/`: prompt templates, required variables, and prompt registry.
- `guardrails/`: input, intermediate-context, output, and manager behaviour.

### `tests/integration/`
Checks that multiple modules work together. The current Guardrails pipeline integration suite has a verified result of **4 passed**. The older integration suites 01–05 are retained in the results archive, but were not included in the latest verification evidence.

### `tests/api/`
Checks HTTP endpoints, request validation, response status codes, and error handling. The API result in the older report is historical and should be rerun before being presented as current.

### `tests/regression/`
Protects important previously fixed behaviours. The latest shared safety regression run recorded **12 passed**.

## 4. Guardrails test coverage

The implemented Guardrails package is organised into three stages:

| Guardrails stage | Test folder | Main coverage |
|---|---|---|
| Input | `tests/unit/guardrails/input/` | Input validation, prompt-injection detection, scope validation, and input toxicity/safety checks |
| Intermediate | `tests/unit/guardrails/intermediate/` | Retrieved-document safety, context validation, and PII filtering |
| Output | `tests/unit/guardrails/output/` | Output safety, hallucination/grounding checks, and PII detection/redaction |
| Orchestration | `tests/unit/guardrails/test_guardrails_manager.py` | Coordinates checks and determines the Guardrails pipeline result |
| Shared fixtures | `tests/unit/guardrails/conftest.py`, `test_fixtures.py` | Reusable documents, queries, mocked LLM and embedding fixtures |

**Latest Guardrails unit result: 432 passed in 44.95s.**

**Guardrails integration result: 4 passed.**

**Safety regression result: 12 passed.**

These results mean the assertions in those test runs passed. They do not prove that every prompt injection, malicious document, hallucination, or PII pattern will be detected. Detection systems can still have false positives and false negatives.

## 5. Commands to reproduce the results

Run from the project root:

```cmd
pytest tests/unit -v
pytest tests/unit/guardrails -v
pytest tests/unit/prompts -v
pytest tests/integration/06_test_guardrails_pipeline.py -v
pytest tests/regression/test_safety_regression.py -v
```

Run the API suite and older integration suites separately when verifying them:

```cmd
pytest tests/api -v
pytest tests/integration -v
```

Run the complete suite:

```cmd
pytest tests -v
```

For a folder-by-folder unit breakdown:

```cmd
pytest tests/unit/config -v
pytest tests/unit/core -v
pytest tests/unit/guardrails -v
pytest tests/unit/ingestion -v
pytest tests/unit/prompts -v
pytest tests/unit/retrieval -v
```

## 6. How to interpret the report

- **Passed:** all assertions in the executed test passed.
- **Failed:** one or more tests failed and need investigation.
- **Skipped:** pytest intentionally did not execute the test.
- **Not verified in latest run:** no current output was supplied for that suite. It does not mean the suite is failing.
- Passing unit tests with mocks does not prove live external-provider or production infrastructure behaviour.
- Integration tests verify connected components under the test setup.
- Regression tests protect selected critical behaviours from breaking again.

## 7. Overall conclusion

The latest shared Guardrails execution confirms **432 Guardrails unit tests passed**, including the newly separated input-toxicity (11 tests) and output-toxicity (8 tests) suites. The archive also retains a previously recorded aggregate of **562 unit tests**, plus previously recorded results of **4 Guardrails pipeline integration tests** and **12 safety regression tests**. The full unit aggregate, integration suite, and regression suite have not been rerun after the latest toxicity-module changes.

The API suite and integration tests 01–05 are not counted as current verified results because a fresh run against the latest code was not supplied. A full `pytest tests -v` run is needed before reporting a current total for the entire test directory.
