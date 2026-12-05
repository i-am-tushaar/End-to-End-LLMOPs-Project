# Guardrails Module Documentation

## 1. Definition

**Guardrails** are checks placed around an AI application to make its
behaviour safer, more reliable, and more controlled. In a
Retrieval-Augmented Generation (RAG) application, they validate user
requests, inspect retrieved documents and context, and check generated
answers before they are returned.

Guardrails are runtime protections. They complement, but do not replace,
model evaluation, application testing, or monitoring.

## 2. Why We Added Guardrails

This project is a multi-document RAG application. It receives a
question, retrieves relevant document content, and uses an LLM to
generate an answer.

Without guardrails, the application may accept malformed or malicious
input, follow prompt-injection instructions in a question or document,
answer from irrelevant context, expose personal information, or return
toxic and unsupported content.

The Guardrails folder introduces checks at three points: 1. **Input:**
screen the user's request before processing. 2. **Intermediate:**
inspect retrieved documents and validate/filter context before
generation. 3. **Output:** assess and sanitize the generated answer
before returning it.

## 3. End-to-End Workflow and Placement

``` text
                  USER QUESTION
                        |
                        v
                 INPUT GUARDRAILS
          - Input validation and length
          - Prompt injection / jailbreak
          - Abusive request and toxicity checks
                        |
                 If input passes
                        |
                        v
                DOCUMENT RETRIEVAL
                        |
                        v
             INTERMEDIATE GUARDRAILS
          - Retrieved-document safety
          - Query scope classification
          - Context quality and relevance
          - PII filtering in retrieved documents
                        |
                 If context passes
                        |
                        v
                 LLM ANSWER GENERATION
                        |
                        v
                 OUTPUT GUARDRAILS
          - Answer versus evidence check
          - Output toxicity check
          - Sensitive extraction refusal
          - PII redaction
                        |
                        v
                  SAFE ANSWER
```

A failed check can stop processing at its stage. Some checks are
optional and depend on whether an LLM, embeddings, ML classifier, or NER
model has been configured.

  --------------------------------------------------------------------------
  Stage                   Modules                    Where and why used
  ----------------------- -------------------------- -----------------------
  Input                   `input_safety.py`,         Validate and screen the
                          `prompt_injection.py`,     incoming question
                          `toxicity.py`              

  Scope                   `scope_validation.py`      Decide whether the
                                                     request is in scope,
                                                     out of scope, or mixed,
                                                     using the supplied LLM
                                                     and retrieved context

  Retrieved documents     `document_safety.py`       Detect prompt injection
                                                     or jailbreak content
                                                     inside retrieved
                                                     documents

  Retrieved context       `context_validation.py`    Check document
                                                     validity, relevance,
                                                     and sufficiency

  Document privacy        `pii_filtering.py`         Redact supported PII
                                                     from retrieved document
                                                     content

  Generated answer        `hallucination_check.py`   Assess whether answer
                                                     claims are supported by
                                                     retrieved evidence

  Output toxicity         `output_toxicity.py`       Check generated answers
                                                     for configured abusive
                                                     or threatening patterns

  Output safety           `output_safety.py`          Refuse sensitive
                                                     extraction requests
                                                     and redact supported
                                                     PII

  PII utility             `pii_detection.py`         Supply regex-based PII
                                                     detection used by
                                                     output safety
  --------------------------------------------------------------------------

## 4. Folder Structure

``` text
guardrails/
├── input/
│   └── toxicity.py
├── output/
│   ├── output_safety.py
│   ├── output_toxicity.py
│   ├── pii_detection.py
│   └── hallucination_check.py
└── guardrails_manager.py

Other input and intermediate guardrail modules remain in their respective
stage folders. The tree above highlights the toxicity and output modules
relevant to this guide update.
```

Each module has a focused responsibility. `guardrails_manager.py`
coordinates the modules into the three stages of the RAG request flow.

## 5. Module Details

### 5.1 `input_safety.py` - Basic Input Validation

**Purpose:** Reject invalid input and perform an initial injection
check.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `validate_input()`                  Checks that input is a string, is
                                      not empty, and does not exceed
                                      5,000 characters

  `detect_injection_attempt()`        Delegates to prompt-injection
                                      detection

  `check_input_safety()`              Combines validation and injection
                                      checking; returns a pass/fail
                                      result and reason
  -----------------------------------------------------------------------

**Output:** A validation/safety decision with a reason.
`validate_input()` raises `TypeError` for an incorrect type and
`ValueError` for invalid content; `check_input_safety()` handles these
validation exceptions in its own flow.

### 5.2 `prompt_injection.py` - Prompt Injection and Jailbreak Detection

**Purpose:** Detect attempts to override application instructions or
manipulate the model.

**Methods used:** - **Rule-based:** Regular expressions detect known
injection and jailbreak patterns. - **ML-based (optional):** A Hugging
Face prompt-injection classifier is loaded and cached. The configured
decision threshold is 0.80. - **LLM-based (optional):** The supplied LLM
classifies content as `SAFE`, `PROMPT_INJECTION`, or `JAILBREAK`.

  ---------------------------------------------------------------------------
  Function                                What it does
  --------------------------------------- -----------------------------------
  `detect_prompt_injection()`             Checks predefined injection
                                          patterns

  `detect_jailbreak()`                    Checks predefined jailbreak
                                          patterns

  `_load_ml_classifier()`                 Loads and caches the Hugging Face
                                          classifier

  `classify_prompt_with_ml()`             Runs ML classification and applies
                                          the confidence threshold

  `classify_prompt_security_with_llm()`   Uses the supplied LLM for security
                                          classification

  `check_prompt_security()`               Runs rules first, then optional ML
                                          and LLM checks if earlier checks
                                          pass

  `classify_prompt_with_llm()`            Backward-compatible boolean wrapper

  `check_prompt_safety()`                 Returns a simpler
                                          `(passed, reason)` result

  `check_retrieved_content()`             Applies rule-based injection and
                                          jailbreak checks to retrieved
                                          content
  ---------------------------------------------------------------------------

**Output:** Pass/fail, category, reason, and detection source. Optional
ML/LLM checks run only when configured and supplied. Retrieved-content
checking is rule-based.

### 5.3 `input/toxicity.py` - Input Toxicity and Abusive-Request Checks

**Purpose:** Screen user-submitted text before retrieval or generation.
This module is only for input-side checks.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `detect_toxicity()`                 Checks predefined abusive and
                                      threatening language patterns in
                                      the user's input

  `is_abusive_content_request()`      Checks whether the user is
                                      requesting abusive, insulting, or
                                      harassing content
  -----------------------------------------------------------------------

**Output:** A boolean decision and reason. This implementation uses
predefined regular-expression patterns. It does not run a separate ML
or Groq toxicity classifier.

**Important:** Generated-answer toxicity is handled separately by
`output/output_toxicity.py`. Keeping the two modules separate makes the
input and output responsibilities clear.

### 5.4 `scope_validation.py` - Query Scope Classification

**Purpose:** Determine whether a question can be answered using the
retrieved document context.

**Categories:** `IN_SCOPE` (relevant), `OUT_OF_SCOPE` (unrelated), and
`MIXED_SCOPE` (contains both relevant and unrelated parts).

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `validate_scope_result()`           Validates the result structure,
                                      category, fields, confidence, and
                                      consistency

  `_extract_json_response()`          Extracts and parses a JSON object
                                      from the LLM response

  `classify_scope()`                  Sends the query and context to the
                                      supplied LLM and validates its
                                      classification

  `get_scope_response()`              Produces handling guidance and a
                                      user-facing response for the
                                      category
  -----------------------------------------------------------------------

**Output:** A validated scope classification. The classification itself
is LLM-based; parsing and validating the returned structure are
rule-based. The prompt instructs the LLM to treat document content as
untrusted.

### 5.5 `document_safety.py` - Retrieved Document Security

**Purpose:** Inspect retrieved documents before they are used as answer
context.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `classify_document_with_ml()`       Wraps the shared prompt-injection
                                      ML classifier

  `classify_document_with_llm()`      Wraps the shared LLM security
                                      classifier

  `_validate_classifier_result()`     Checks that a classifier result
                                      contains the required boolean
                                      `is_attack` field

  `inspect_document()`                Checks one document using rules and
                                      optional ML/LLM checks

  `check_documents_safety()`          Checks multiple documents and
                                      separates safe and blocked
                                      documents
  -----------------------------------------------------------------------

**Processing:** Extract document text; run rule checks; block
immediately if a rule detects an attack; optionally run ML; and, when an
LLM is supplied, run the LLM classifier for rule-passing documents. If
ML flags a document but no LLM is available to review it, the result is
`REVIEW_REQUIRED` and the document is blocked. Classifier errors or
malformed results can produce `CHECK_ERROR`.

**Output:** Safe/blocked decision, reason, detection source, and ML
confidence where available.

### 5.6 `context_validation.py` - Retrieved Context Quality

**Purpose:** Check whether retrieved documents are present, usable,
relevant, and sufficient for the question.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `validate_context()`                Checks document availability,
                                      LangChain Document type/content,
                                      minimum content length, and minimum
                                      document count

  `calculate_context_relevance()`     Embeds the query and document text,
                                      calculates cosine similarity, and
                                      compares the best score with a
                                      threshold

  `evaluate_context_with_llm()`       Asks the supplied LLM to assess
                                      relevance and sufficiency, then
                                      validates its JSON response

  `check_context_quality()`           Runs basic validation first, then
                                      configured embedding and LLM checks
  -----------------------------------------------------------------------

**Output:** Pass/fail and details from enabled checks. The default
similarity threshold is `0.50`. If no embeddings or LLM are supplied,
basic document validation alone can pass.

### 5.7 `pii_filtering.py` - PII Filtering in Retrieved Documents

**Purpose:** Detect and redact supported personal information in
retrieved document content.

Supported patterns include email, phone, Aadhaar-like, PAN-like, and
credit-card-like values. Optional spaCy NER can detect person and
location entities.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  Cached NER model loader             Loads the configured spaCy model
                                      for reuse

  `_detect_pii_with_ner()`            Detects person and location
                                      entities using NER

  `detect_pii()`                      Combines regex and optional NER
                                      detection, sorts matches, and
                                      removes overlaps

  `redact_pii()`                      Replaces detected values with
                                      category placeholders

  `filter_document_pii()`             Filters one string or document;
                                      preserves LangChain Document
                                      metadata while updating content

  `filter_documents_pii()`            Filters a collection and returns
                                      document-level details and
                                      aggregate counts
  -----------------------------------------------------------------------

**Output:** Filtered content, detected entities, and counts. Regex
detection works without spaCy; NER is optional.

### 5.8 `hallucination_check.py` - Answer Evidence Checking

**Purpose:** Assess whether generated answer claims are supported by
retrieved context.

**Statuses:** `SUPPORTED`, `UNSUPPORTED`, `PARTIALLY_SUPPORTED`, and
`EVALUATION_ERROR`.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `_extract_context_text()`           Converts supported context inputs,
                                      including strings and LangChain
                                      Documents, into text

  `_extract_json_response()`          Extracts and parses the LLM's JSON
                                      response

  `validate_hallucination_result()`   Validates status, claim lists,
                                      explanation, and confidence

  `check_hallucination()`             Asks the supplied LLM to compare
                                      answer claims with retrieved
                                      evidence and validates the result
  -----------------------------------------------------------------------

**Output:** Status, supported/unsupported claims, explanation, and
confidence. This is an LLM-based evidence assessment, not proof of
absolute truth.

**Current integration behaviour:** `GuardrailsManager` stops only on
`EVALUATION_ERROR`. It currently does not block `UNSUPPORTED` or
`PARTIALLY_SUPPORTED` results; those statuses are returned as
diagnostics.

### 5.9 `pii_detection.py` - PII Detection Utility

**Purpose:** Provide regex-based PII detection used by output safety.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `_validate_text()`                  Ensures input is a string

  `detect_emails()`                   Finds email addresses

  `detect_aadhaar()`                  Finds Aadhaar-like 12-digit
                                      patterns

  `detect_pan()`                      Finds PAN-like patterns

  `detect_identity_numbers()`         Combines Aadhaar and PAN detection

  `detect_phone_numbers()`            Finds phone-like digit sequences
                                      while masking Aadhaar/PAN matches
                                      to reduce duplicate matches

  `detect_addresses()`                Finds text following recognized
                                      address labels

  `detect_pii()`                      Returns detected values grouped by
                                      PII category
  -----------------------------------------------------------------------

**Output and limitations:** Returns categorized matches. It does not
verify that identity numbers are genuine. Address detection depends on
recognizable labels, so false positives and missed values are possible.

### 5.10 `output_safety.py` - Final Answer Safety and Redaction

**Purpose:** Apply final checks before returning the generated answer.

  -------------------------------------------------------------------------
  Function                              What it does
  ------------------------------------- -----------------------------------
  `is_sensitive_extraction_request()`   Checks whether the query requests
                                        extraction of sensitive personal
                                        information

  `redact_common_pii()`                 Uses `detect_pii()` from
                                        `pii_detection.py` and replaces
                                        supported matches with redaction
                                        placeholders

  `apply_output_safety()`               Validates query and answer; returns
                                        a fixed refusal for sensitive
                                        extraction requests or a
                                        PII-redacted answer
  -------------------------------------------------------------------------

**Output:** A fixed safe-refusal message or a redacted answer.
`output_safety.py` does not perform toxicity detection. Generated-answer
toxicity is handled by `output_toxicity.py`, while hallucination/evidence
assessment is handled by `hallucination_check.py`. These checks are
coordinated by the manager.

### 5.11 `output_toxicity.py` - Generated-Answer Toxicity Detection

**Purpose:** Check the LLM-generated answer for configured abusive or
threatening language before the answer is returned.

  -----------------------------------------------------------------------
  Function                            What it does
  ----------------------------------- -----------------------------------
  `detect_output_toxicity()`          Checks generated text against
                                      predefined abusive and threatening
                                      patterns

  `check_output_toxicity()`            Public check used by the
                                      `GuardrailsManager`; delegates to
                                      `detect_output_toxicity()`
  -----------------------------------------------------------------------

**Output:** A boolean decision and reason, such as
`"Abusive language detected."` or
`"No configured toxic language detected."`

This module uses pattern-based checks. It does not load a separate ML
model or call Groq. The output patterns are maintained independently
from the input toxicity module so input checks remain unchanged.

### 5.12 `guardrails_manager.py` - Central Orchestrator

**Purpose:** Coordinate individual checks into input, intermediate, and
output stages.

**Constructor configuration:**

  -----------------------------------------------------------------------
  Parameter                           Purpose
  ----------------------------------- -----------------------------------
  `llm`                               Reuses the application's existing
                                      LLM for LLM-based checks

  `embeddings`                        Reuses the existing embedding model
                                      for context similarity

  `use_ml`                            Enables/disables prompt-injection
                                      ML checks

  `use_ner`                           Enables/disables NER-based PII
                                      detection

  `similarity_threshold`              Sets context similarity threshold;
                                      default `0.50`
  -----------------------------------------------------------------------

The manager stores supplied model instances. It does not create separate
LLM or embedding instances.

  -----------------------------------------------------------------------
  Method                              What it does
  ----------------------------------- -----------------------------------
  `check_input()`                     Validates input, checks input
                                      safety and prompt security, and
                                      screens abusive/toxic requests

  `check_retrieved_context()`         Checks document safety, classifies
                                      scope when an LLM is available,
                                      checks context quality, and filters
                                      PII from safe documents

  `check_output()`                    Checks answer evidence support,
                                      output toxicity, sensitive
                                      extraction, and PII redaction
  -----------------------------------------------------------------------

**Manager execution order**

**Input stage** 1. Validate input type, content, and length. 2. Run
`check_input_safety()`. 3. Run the fuller prompt-security check with
optional ML/LLM checks. 4. Check for an abusive-content request. 5.
Check input toxicity. 6. Continue only if the checks pass.

**Intermediate stage** 1. Run `check_documents_safety()` and stop if
document safety fails. 2. Keep safe documents and build context text. 3.
If an LLM is supplied, classify scope. Stop for `OUT_OF_SCOPE`;
`IN_SCOPE` and `MIXED_SCOPE` continue. If no LLM is supplied, scope
checking is skipped. 4. Run context quality checks. 5. Filter PII from
safe documents. 6. Return filtered documents and diagnostics.

**Output stage** 1. Run hallucination/evidence checking against
retrieved context. 2. Stop if the status is `EVALUATION_ERROR`. 3. Check
output toxicity. 4. Apply sensitive-extraction refusal or PII redaction.
5. Return the answer and check details.

**Output:** Stage-level pass/fail information, safe/filtered content,
and diagnostic details.

## 6. Detection Methods Used

  ------------------------------------------------------------------------
  Method                  Where used               How it works
  ----------------------- ------------------------ -----------------------
  Rule-based / regex      Input validation,        Checks predefined
                          injection patterns,      conditions and text
                          toxicity patterns, PII   patterns
                          patterns, sensitive      
                          extraction               

  ML-based                Prompt injection and     Uses the configured
                          document security        Hugging Face classifier
                                                   when enabled

  LLM-based               Prompt security, scope,  Uses the supplied LLM
                          context assessment,      to assess text or
                          hallucination/evidence   compare it with context
                          assessment               

  Embedding similarity    Context relevance        Compares query and
                                                   document embeddings
                                                   using cosine similarity
  ------------------------------------------------------------------------

Not every module uses every method. Optional checks run only when
enabled and when the required model instance is supplied.

## 7. Common Results and Outputs

Return fields differ by function, but results generally contain a
decision and supporting details.

  -----------------------------------------------------------------------
  Check                               Typical result
  ----------------------------------- -----------------------------------
  Input validation                    Valid input or validation error

  Prompt security                     Pass/fail, category, reason,
                                      detection source

  Toxicity                            Boolean decision and reason

  Scope validation                    Category, confidence, reason,
                                      handling guidance

  Document safety                     Safe/blocked documents and
                                      detection details

  Context validation                  Pass/fail and enabled
                                      validation/similarity/LLM details

  PII filtering                       Redacted documents/text,
                                      detections, and counts

  Hallucination check                 Status, supported/unsupported
                                      claims, explanation, confidence

  Output safety                       Fixed refusal or PII-redacted
                                      answer

  Guardrails manager                  Stage-level result, safe content,
                                      and diagnostics
  -----------------------------------------------------------------------

## 8. Important Implementation Notes and Limitations

1.  **Optional models:** ML, NER, embeddings, and LLM checks depend on
    configuration and supplied model instances. Basic rule-based checks
    can run without all optional models.
2.  **Model reuse:** `GuardrailsManager` receives existing LLM and
    embedding instances. It does not independently load another LLM.
3.  **Repeated injection checks:** The input path checks injection
    through `check_input_safety()` and then runs the fuller
    `check_prompt_security()` flow. Some rule checks may therefore be
    repeated.
4.  **Scope dependency:** Scope classification is skipped by the manager
    when no LLM is supplied.
5.  **Hallucination policy:** The manager currently stops on
    `EVALUATION_ERROR`, but does not block `UNSUPPORTED` or
    `PARTIALLY_SUPPORTED`. This behaviour should be reviewed and covered
    by tests.
6.  **PII limitations:** Regex and NER identify likely
    patterns/entities, not verified identity information. False
    positives and missed values are possible.
7.  **Toxicity limitations:** Both input and output toxicity checks use
    predefined patterns. They are not comprehensive semantic toxicity
    classifiers and may miss indirect or context-dependent abusive content.
8.  **Refusal result:** A sensitive extraction request can produce the
    fixed refusal from `output_safety.py`; the manager currently returns
    it through its successful output path.
9.  **Evidence assessment:** Hallucination checking estimates support
    from supplied context. It cannot establish truth beyond that
    evidence.

## 9. Testing and Verification Plan

The next step is to verify each module and then the complete workflow.

1.  **Unit tests:** Test each module with safe, unsafe, empty,
    malformed, and boundary-case inputs.
2.  **Mock model dependencies:** Mock LLM, embedding, and classifier
    responses where appropriate so tests are repeatable and do not
    depend on API availability.
3.  **Manager integration tests:** Verify call order, pass/fail
    behaviour, and whether processing stops or continues correctly.
4.  **RAG integration tests:** Confirm that filtered documents and
    guarded answers flow correctly through the application.
5.  **Regression tests:** Preserve tests for previously identified
    safety issues so later changes do not reintroduce them.

Tests should verify not only the final decision, but also reasons,
categories, redacted content, and stage behaviour.

## 10. Testing and Latest Verification Results

The toxicity split was verified with dedicated unit tests and the
complete Guardrails test directory.

| Test area | Test file | Result |
|---|---|---:|
| Input toxicity | `tests/unit/guardrails/input/test_toxicity.py` | 11 passed |
| Output toxicity | `tests/unit/guardrails/output/test_output_toxicity.py` | 8 passed |
| Complete Guardrails suite | `pytest tests/unit/guardrails -v` | 432 passed |

**Latest recorded complete Guardrails run:** 432 passed in 44.95 seconds,
with no failures.

The manager integration tests also passed, including output-toxicity
failure handling and successful output-path tests. The results above
reflect the recorded run after separating input and output toxicity.
They are not a claim that the entire project test suite was rerun.

## 11. Summary

The Guardrails folder adds a safety layer around the multi-document RAG
workflow:

-   **Before retrieval:** validate and screen the user's request.
-   **After retrieval:** inspect documents, check scope and context
    quality, and filter PII.
-   **After generation:** assess answer support, check toxicity, and
    apply refusal or PII redaction.
-   **Across the workflow:** use `GuardrailsManager` to coordinate
    checks and return diagnostic results.

The design separates responsibilities into modules, combines rule-based
checks with optional ML/LLM checks, and reuses the application's
configured models. Input toxicity and generated-output toxicity now have
separate modules and separate unit-test files. The latest recorded
Guardrails test run passed all 432 tests.
