# Test Results

Start with [TEST_RESULTS_SUMMARY.md](TEST_RESULTS_SUMMARY.md) for the latest verified folder-wise status.

## Current results folders

```text
tests-results/
├── README.md
├── TEST_RESULTS_SUMMARY.md
├── unit_test_results/
│   ├── CURRENT_UNIT_TEST_RESULTS.md
│   ├── UNIT_TEST_PLAN.md
│   └── individual module reports
├── guardrails_test_results/
│   └── GUARDRAILS_TEST_RESULTS.md
├── integration_test_results/
│   ├── 06_guardrails_pipeline_test_results.md
│   └── individual integration reports
├── regression_test_results/
│   └── REGRESSION_TESTING.md
└── api_test_results/
    └── API_test_results.md
```

## Latest verified evidence

- Unit tests: **562 passed in 11.57s**
- Guardrails unit tests: **428 passed in 10.25s** (included in the 562 unit tests)
- Prompt unit tests: **10 passed in 0.18s** (included in the 562 unit tests)
- Guardrails pipeline integration: **4 passed**
- Safety regression: **12 passed**

Older API and integration reports are retained for reference. They are not presented as current until rerun against the latest code.
