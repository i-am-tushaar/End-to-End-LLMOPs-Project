"""
MODULE: conftest.py

PURPOSE:
Provides shared pytest fixtures and test configuration for the test suite.

FUNCTION / FIXTURE DEFINITIONS:
- client(): Test or fixture function; see its assertions and setup below.
- clear_sessions(): Test or fixture function; see its assertions and setup below.
- tmp_dirs(): Test or fixture function; see its assertions and setup below.
- embed_query(): Test or fixture function; see its assertions and setup below.
- embed_documents(): Test or fixture function; see its assertions and setup below.
- __call__(): Test or fixture function; see its assertions and setup below.
- __init__(): Test or fixture function; see its assertions and setup below.
- stub_model_loader(): Test or fixture function; see its assertions and setup below.
- stub_ingestor(): Test or fixture function; see its assertions and setup below.
- stub_rag(): Test or fixture function; see its assertions and setup below.

NOTES:
- This documentation describes the existing tests; it does not change their assertions or expected behaviour.
- Fixtures, mocks and parametrized cases are described by their names and implementation below.
"""
import os
import io
import types
import json
import shutil
import pathlib
import sys
import pytest

from langchain_core.runnables import RunnableLambda

os.environ.setdefault("PYTHONPATH", str(pathlib.Path(__file__).resolve().parents[1] / "multi_doc_chat"))
os.environ.setdefault("GROQ_API_KEY", "dummy")
os.environ.setdefault("GOOGLE_API_KEY", "dummy")
os.environ.setdefault("LLM_PROVIDER", "google")

from fastapi.testclient import TestClient

# Ensure repository root is importable for `import main`
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def clear_sessions():
    main.SESSIONS.clear()
    yield
    main.SESSIONS.clear()


@pytest.fixture
def tmp_dirs(tmp_path: pathlib.Path):
    data_dir = tmp_path / "data"
    faiss_dir = tmp_path / "faiss_index"
    data_dir.mkdir(parents=True, exist_ok=True)
    faiss_dir.mkdir(parents=True, exist_ok=True)
    cwd = pathlib.Path.cwd()
    try:
        # Point working directories used by app code to tmp ones by chdir
        os.chdir(tmp_path)
        yield {"data": data_dir, "faiss": faiss_dir}
    finally:
        os.chdir(cwd)


class _StubEmbeddings:
    def embed_query(self, text: str):
        return [0.0, 0.1, 0.2]

    def embed_documents(self, texts):
        return [[0.0, 0.1, 0.2] for _ in texts]

    def __call__(self, text: str):
        return [0.0, 0.1, 0.2]

class _StubLLM(RunnableLambda):
    """A lightweight LLM stub compatible with LangChain LCEL."""

    def __init__(self):
        def generate_response(prompt):
            prompt_text = (
                prompt.to_string()
                if hasattr(prompt, "to_string")
                else str(prompt)
            )

            # 1. Scope validation
            if "CLASSIFICATION CATEGORIES:" in prompt_text:
                return json.dumps({
                    "category": "IN_SCOPE",
                    "in_scope_parts": [
                        "What does Lakshya AI help students do?"
                    ],
                    "out_of_scope_parts": [],
                    "reason": (
                        "The question relates to the uploaded document."
                    ),
                    "confidence": 0.98,
                })

            # 2. Context quality validation
            if "Return exactly one JSON object:" in prompt_text:
                return json.dumps({
                    "relevant": True,
                    "sufficient": True,
                    "reason": (
                        "The retrieved context directly answers the question."
                    ),
                })

            # 3. Hallucination evaluation
            if "evidence-based hallucination evaluator" in prompt_text:
                return json.dumps({
                    "status": "SUPPORTED",
                    "supported_claims": [
                        "Lakshya AI helps students prepare for competitive examinations."
                    ],
                    "unsupported_claims": [],
                    "explanation": (
                        "The generated answer is supported by retrieved context."
                    ),
                    "confidence": 0.98,
                })

            # 4. Normal RAG answer generation
            return (
                "Lakshya AI helps students prepare for "
                "competitive examinations."
            )

        super().__init__(generate_response)



@pytest.fixture
def stub_model_loader(monkeypatch):
    # Patch both module paths to cover imports via `utils.model_loader` and `multi_doc_chat.utils.model_loader`
    import multi_doc_chat.utils.model_loader as ml_mod
    from multi_doc_chat.utils import model_loader as ml_mod2

    class FakeApiKeyMgr:
        def __init__(self):
            self.api_keys = {"GROQ_API_KEY": "x", "GOOGLE_API_KEY": "y"}

        def get(self, key: str) -> str:
            return self.api_keys[key]

    class FakeModelLoader:
        def __init__(self):
            self.api_key_mgr = FakeApiKeyMgr()
            self.config = {
                "embedding_model": {"model_name": "fake-embed"},
                "llm": {
                    "google": {
                        "provider": "google",
                        "model_name": "fake-llm",
                        "temperature": 0.0,
                        "max_output_tokens": 128,
                    }
                },
            }

        def load_embeddings(self):
            return _StubEmbeddings()

        def load_llm(self):
            return _StubLLM()

    monkeypatch.setattr(ml_mod, "ApiKeyManager", FakeApiKeyMgr)
    monkeypatch.setattr(ml_mod, "ModelLoader", FakeModelLoader)
    monkeypatch.setattr(ml_mod2, "ApiKeyManager", FakeApiKeyMgr)
    monkeypatch.setattr(ml_mod2, "ModelLoader", FakeModelLoader)

    # Also patch the already-imported symbols used in modules under test
    import multi_doc_chat.src.document_ingestion.data_ingestion as di
    import multi_doc_chat.src.document_chat.retrieval as r
    monkeypatch.setattr(di, "ModelLoader", FakeModelLoader)
    monkeypatch.setattr(r, "ModelLoader", FakeModelLoader)
    yield FakeModelLoader


@pytest.fixture
def stub_ingestor(monkeypatch):
    import multi_doc_chat.src.document_ingestion.data_ingestion as di

    class FakeIngestor:
        def __init__(self, use_session_dirs=True, **kwargs):
            self.use_session = use_session_dirs
            self.session_id = "sess_test"

        def built_retriver(self, uploaded_files, **kwargs):
            return None

    monkeypatch.setattr(di, "ChatIngestor", FakeIngestor)
    monkeypatch.setattr(main, "ChatIngestor", FakeIngestor)
    yield FakeIngestor


@pytest.fixture
def stub_rag(monkeypatch):
    import multi_doc_chat.src.document_chat.retrieval as r

    class FakeRAG:
        def __init__(self, session_id=None, retriever=None):
            self.session_id = session_id
            self.retriever = retriever

        def load_retriever_from_faiss(self, index_path, **kwargs):
            return None

        def invoke(self, user_input, chat_history=None):
            return "stubbed answer"

    monkeypatch.setattr(r, "ConversationalRAG", FakeRAG)
    monkeypatch.setattr(main, "ConversationalRAG", FakeRAG)
    yield FakeRAG

#==============================================================================
# WORKFLOW
# Test session starts -> pytest loads shared fixtures -> tests request fixtures -> fixture values are provided -> tests execute.
#
# FLOWCHART (Mermaid)
# ```mermaid
# flowchart TD
#     A[Arrange inputs and dependencies] --> B[Execute code under test]
#     B --> C[Capture result or side effect]
#     C --> D{Expected behaviour?}
#     D -->|Yes| E[ test passes ]
#     D -->|No| F[ test fails with assertion ]
# ```
