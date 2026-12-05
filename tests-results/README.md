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

- Latest Guardrails unit tests: **432 passed in 44.95s**
- Input toxicity focused tests: **11 passed in 0.42s** (included in the 432)
- Output toxicity focused tests: **8 passed in 0.17s** (included in the 432)
- Previously recorded full unit run: **562 passed in 11.57s** (not rerun after the latest Guardrails changes)
- Previously recorded prompt unit tests: **10 passed in 0.18s**
- Guardrails pipeline integration: **4 passed**
- Safety regression: **12 passed**

Older API and integration reports are retained for reference. They are not presented as current until rerun against the latest code. The 562-test aggregate is also historical relative to the latest toxicity-module split; no new full-unit aggregate is claimed.

See [GUARDRAILS_TEST_RESULTS.md](guardrails_test_results/GUARDRAILS_TEST_RESULTS.md) for the updated input/output toxicity architecture and test evidence.
