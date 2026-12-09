
"""
MODULE: fakes.py

PURPOSE:
    Provides reusable fake components for integration testing.
    Prevents unnecessary external API calls and model initialization.

CLASS DEFINITIONS:
- FakeEmbeddings: Generates deterministic embedding vectors.
- FakeLLM: Returns predictable LLM responses.
- FakeModelLoader: Supplies fake embedding and chat models.
- FakeReranker: Simulates document reranking.
- FakeGuardrails: Simulates input, context, and output validation.
- FakeChatIngestor: Simulates API document ingestion.
- FakeConversationalRAG: Simulates API chat and history handling.

NOTES:
- No real external LLM API calls are made.
- No Hugging Face model downloads are required.
- Fake components are used by integration tests only.
"""

import hashlib
import numpy as np

from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage


# =============================================================================
# 1. FAKE EMBEDDINGS
# =============================================================================

class FakeEmbeddings(Embeddings):
    """Generate deterministic vectors without loading an embedding model."""

    def __init__(self, dimensions=384):
        """Initialize the embedding vector dimensions."""
        self.dimensions = dimensions

    def _embed(self, text):
        """Convert text into a deterministic normalized vector."""
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values = np.resize(np.frombuffer(digest, dtype=np.uint8), self.dimensions)
        vector = values.astype(np.float32) / 255.0
        return (vector / np.linalg.norm(vector)).tolist()

    def embed_documents(self, texts):
        """Generate embedding vectors for multiple documents."""
        return [self._embed(text) for text in texts]

    def embed_query(self, text):
        """Generate an embedding vector for a search query."""
        return self._embed(text)

    def __call__(self, text):
        """Support FAISS compatibility with callable embeddings."""
        return self.embed_query(text)


# =============================================================================
# 2. FAKE LLM
# =============================================================================

class FakeLLM:
    """Return predictable responses without external API calls."""

    def __init__(self, responses=None):
        """Initialize responses, call counter, and prompt history."""
        self.responses = responses if responses is not None else ["Test LLM response."]
        self.call_count = 0
        self.received_prompts = []

    def invoke(self, prompt):
        """Return the next configured response as an AIMessage."""
        self.received_prompts.append(prompt)
        index = min(self.call_count, len(self.responses) - 1)
        response = self.responses[index]
        self.call_count += 1
        return AIMessage(content=response)


# =============================================================================
# 3. FAKE MODEL LOADER
# =============================================================================

class FakeModelLoader:
    """Provide fake embedding and LLM instances to application components."""

    def __init__(self, embeddings=None, llm=None):
        """Initialize reusable fake model instances."""
        self.embeddings = embeddings or FakeEmbeddings()
        self.llm = llm or FakeLLM()

    def load_embeddings(self):
        """Return the configured fake embedding model."""
        return self.embeddings

    def load_llm(self):
        """Return the configured fake LLM."""
        return self.llm


# =============================================================================
# 4. FAKE RERANKER
# =============================================================================

class FakeReranker:
    """Simulate document reranking without loading a Cross-Encoder."""

    def predict(self, pairs, **kwargs):
        """Return deterministic relevance scores for query-document pairs."""
        return [
            1.0 if "FAISS" in pair[1].upper() else 0.5
            for pair in pairs
        ]


# =============================================================================
# 5. FAKE GUARDRAILS
# =============================================================================

class FakeGuardrails:
    """Simulate Guardrails validation for RAG integration tests."""

    def __init__(self, **kwargs):
        """Accept configuration without loading real detection models."""
        self.config = kwargs

    def check_input(self, user_input):
        """Simulate successful input validation."""
        return {
            "passed": True,
            "stage": "input",
            "reason": "Test input passed.",
        }

    def check_retrieved_context(self, user_query, documents):
        """Simulate successful retrieved-context validation."""
        return {
            "passed": True,
            "stage": "intermediate",
            "reason": "Test context passed.",
            "documents": documents,
        }

    def check_output(self, user_input, answer, retrieved_context):
        """Simulate successful output validation."""
        return {
            "passed": True,
            "stage": "output",
            "reason": "Test output passed.",
            "answer": answer,
            "warning": None,
        }


# =============================================================================
# 6. FAKE CHAT INGESTOR
# =============================================================================

class FakeChatIngestor:
    """Simulate document ingestion for FastAPI integration tests."""

    def __init__(self, use_session_dirs=True):
        """Initialize a predictable test session."""
        self.session_id = "test_api_session"
        self.retriever_created = False

    def build_retriever(self, uploaded_files, **kwargs):
        """Simulate document processing and retriever creation."""
        self.retriever_created = True


# =============================================================================
# 7. FAKE CONVERSATIONAL RAG
# =============================================================================

class FakeConversationalRAG:
    """Simulate the ConversationalRAG pipeline for API testing."""

    instances = []

    def __init__(self, session_id=None):
        """Initialize a fake RAG instance for an API session."""

        self.session_id = session_id
        self.index_path = None
        self.received_queries = []
        self.received_history = []

        FakeConversationalRAG.instances.append(self)

    def load_retriever_from_faiss(self, index_path, search_type="similarity"):
        """Record the FAISS index path and retrieval configuration."""

        self.index_path = index_path
        self.search_type = search_type

    def invoke(self, user_input, chat_history=None):
        """Return a predictable answer based on previous conversation turns."""

        # Step 1: Store the current user query.
        self.received_queries.append(user_input)

        # Step 2: Store the history received from the API.
        history = chat_history or []
        self.received_history.append(history)

        # Step 3: Calculate the current conversation turn.
        answer_number = len(history) // 2 + 1

        # Step 4: Return a predictable test response.
        return f"Test answer {answer_number}"


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. Integration tests import reusable fake components from this module.
# 2. FakeEmbeddings replaces real embedding model operations.
# 3. FakeLLM replaces external LLM inference.
# 4. FakeModelLoader supplies fake models to application components.
# 5. FakeReranker replaces Cross-Encoder scoring.
# 6. FakeGuardrails replaces real safety detection operations.
# 7. FakeChatIngestor simulates API document ingestion.
# 8. FakeConversationalRAG simulates API chat and records history.
#
# FLOWCHART
#
# Integration Tests
#       |
#       v
#    fakes.py
#       |
#   +---+-------------------+
#   |       |       |       |
#   v       v       v       v
# Models  Reranker Guardrails API Fakes
#   |       |       |       |
#   +-------+-------+-------+
#               |
#               v
#       Deterministic Tests
#
# =============================================================================
