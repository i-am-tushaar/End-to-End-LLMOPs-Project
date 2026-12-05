# Guardrails Architecture and Toxicity Module Separation

## High-level flow

```mermaid
flowchart TD
    A[User query] --> B[Input guardrails]
    B --> C{Input allowed?}
    C -- No --> D[Safe refusal / stop]
    C -- Yes --> E[Document retrieval]
    E --> F[Intermediate guardrails]
    F --> G{Retrieved context safe?}
    G -- No --> D
    G -- Yes --> H[LLM response generation]
    H --> I[Output guardrails]
    I --> J[Output safety and PII redaction]
    I --> K[Output toxicity check]
    J --> L{Output allowed?}
    K --> L
    L -- No --> M[Block or safe fallback]
    L -- Yes --> N[Return answer]
```

## Toxicity responsibility split

```mermaid
flowchart LR
    A[User input] --> B[input/toxicity.py]
    B --> C[detect_toxicity]
    B --> D[is_abusive_content_request]

    E[Generated answer] --> F[output/output_toxicity.py]
    F --> G[detect_output_toxicity]
    F --> H[check_output_toxicity]

    I[guardrails_manager.py] --> B
    I --> F
```

## Module responsibilities

| Module | Responsibility |
|---|---|
| `multi_doc_chat/guardrails/input/toxicity.py` | Detects abusive/threatening language in user input and requests to generate abusive content |
| `multi_doc_chat/guardrails/output/output_toxicity.py` | Detects configured abusive/threatening language in generated answers |
| `multi_doc_chat/guardrails/output/output_safety.py` | Applies output safety handling, including sensitive-extraction request blocking and PII redaction |
| `multi_doc_chat/guardrails/output/pii_detection.py` | Detects supported PII patterns used by output safety handling |
| `multi_doc_chat/guardrails/guardrails_manager.py` | Orchestrates the relevant input, intermediate, and output checks |

## Important distinction

Input toxicity and output toxicity solve different problems:

- Input toxicity examines what the user sends to the application.
- Output toxicity examines what the application is about to send back.
- `output_safety.py` remains necessary because output toxicity does not perform
  PII redaction or sensitive-extraction handling.

The test files follow the same separation:

- `tests/unit/guardrails/input/test_toxicity.py`
- `tests/unit/guardrails/output/test_output_toxicity.py`

The latest shared execution recorded 11 passing input toxicity tests, 8 passing
output toxicity tests, and 432 passing tests across `tests/unit/guardrails/`.
