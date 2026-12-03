# Unit Test Results — Current Structure

## 1. Latest overall run

- **Command:** `pytest tests/unit -v`
- **Result:** **562 passed**
- **Duration:** 11.57 seconds
- **Failures:** 0
- **Status:** PASSED

## 2. Unit-test folder coverage

| Folder | Responsibility | Latest count available |
|---|---|---:|
| `tests/unit/config/` | Configuration loading and validation | Included in 562; separate count not available |
| `tests/unit/core/` | Core utilities, exceptions, logging, models, model loading | Included in 562; separate count not available |
| `tests/unit/guardrails/` | Input, intermediate, output guardrails, manager and fixtures | **428 passed** |
| `tests/unit/ingestion/` | File I/O, document operations, ingestion behaviour | Included in 562; separate count not available |
| `tests/unit/prompts/` | Prompt templates and prompt registry | **10 passed** |
| `tests/unit/retrieval/` | Retrieval and RAG component behaviour | Included in 562; separate count not available |

The Guardrails and prompt counts are subsets of the 562 total. The remaining 124 tests belong to the other unit-test folders collectively. Their individual counts are intentionally not estimated.

## 3. What the unit run verifies

The run verifies the assertions implemented in the current unit test files across the listed areas. The Guardrails tests include input safety, prompt-injection checks, scope validation, intermediate document/context checks, PII handling, output safety, and manager orchestration.

## 4. Re-run

```cmd
pytest tests/unit -v
```

For more detailed folder-level counts, run each subfolder separately:

```cmd
pytest tests/unit/config -v
pytest tests/unit/core -v
pytest tests/unit/guardrails -v
pytest tests/unit/ingestion -v
pytest tests/unit/prompts -v
pytest tests/unit/retrieval -v
```

**Final status: 562 passed, 0 failed (latest recorded overall unit run).**
