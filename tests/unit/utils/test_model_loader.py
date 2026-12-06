
"""
MODULE: test_model_loader.py

PURPOSE:
Test API key management, provider selection and model initialization.

FUNCTION / FIXTURE DEFINITIONS:
- test_api_keys_from_environment(): Checks API keys loaded from environment variables.
- test_api_keys_from_json_secret(): Checks API keys loaded from the JSON secret.
- test_environment_keys_override_json(): Verifies environment keys take priority over JSON values.
- test_invalid_json_uses_environment_keys(): Checks fallback to environment keys when JSON is invalid.
- test_missing_api_keys(): Verifies an exception is raised when no API keys are configured.
- test_missing_api_key(): Checks that requesting an unavailable key raises KeyError.
- test_model_loader_provider_selection(): Checks provider selection from configuration.
- test_model_loader_environment_override(): Checks environment-based provider selection.
- test_load_huggingface_embeddings(): Checks Hugging Face embedding initialization.
- test_load_google_embeddings(): Checks Google embedding initialization.
- test_load_embeddings_invalid_provider(): Checks handling of unsupported embedding providers.
- test_load_embeddings_missing_config(): Checks handling of missing embedding configuration.
- test_load_groq_llm(): Checks Groq LLM initialization.
- test_load_google_llm(): Checks Google LLM initialization.
- test_load_llm_invalid_provider(): Checks handling of unsupported LLM providers.
- test_load_llm_missing_config(): Checks handling of missing LLM configuration.

NOTES:
- Model constructors are mocked to avoid downloads and API calls.
- __new__ bypasses __init__, so required instance attributes are initialized manually.
- monkeypatch isolates environment variables and replaces constructors.
- Tests verify the existing implementation without changing source code.
"""

import json
import pytest
from unittest.mock import MagicMock

from multi_doc_chat.utils import model_loader
from multi_doc_chat.utils.model_loader import ApiKeyManager, ModelLoader
from multi_doc_chat.exception.custom_exception import DocumentPortalException


# ---------------------------------------------------------------------
# API KEY MANAGER TESTS
# ---------------------------------------------------------------------

def test_api_keys_from_environment(monkeypatch):
    """Check that API keys are loaded from environment variables."""
    monkeypatch.setenv("GOOGLE_API_KEY", "google-test-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")
    monkeypatch.delenv("apikeyliveclass", raising=False)

    manager = ApiKeyManager()

    assert manager.get("GOOGLE_API_KEY") == "google-test-key"
    assert manager.get("GROQ_API_KEY") == "groq-test-key"


def test_api_keys_from_json_secret(monkeypatch):
    """Check that API keys are loaded from the JSON secret."""
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("apikeyliveclass", json.dumps({
        "GOOGLE_API_KEY": "google-json-key",
        "GROQ_API_KEY": "groq-json-key"
    }))

    manager = ApiKeyManager()

    assert manager.get("GOOGLE_API_KEY") == "google-json-key"
    assert manager.get("GROQ_API_KEY") == "groq-json-key"


def test_environment_keys_override_json(monkeypatch):
    """Verify that environment keys override JSON secret values."""
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("apikeyliveclass", json.dumps({
        "GOOGLE_API_KEY": "google-json-key",
        "GROQ_API_KEY": "groq-json-key"
    }))

    manager = ApiKeyManager()

    assert manager.get("GROQ_API_KEY") == "groq-env-key"
    assert manager.get("GOOGLE_API_KEY") == "google-json-key"


def test_invalid_json_uses_environment_keys(monkeypatch):
    """Check fallback to environment keys when the JSON secret is invalid."""
    monkeypatch.setenv("GOOGLE_API_KEY", "google-env-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")
    monkeypatch.setenv("apikeyliveclass", "{invalid-json")

    manager = ApiKeyManager()

    assert manager.get("GOOGLE_API_KEY") == "google-env-key"
    assert manager.get("GROQ_API_KEY") == "groq-env-key"



def test_missing_api_keys(monkeypatch):
    """Check that the manager initializes but rejects missing API keys."""
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("apikeyliveclass", raising=False)

    manager = ApiKeyManager()

    with pytest.raises(KeyError, match="GOOGLE_API_KEY"):
        manager.get("GOOGLE_API_KEY")

    with pytest.raises(KeyError, match="GROQ_API_KEY"):
        manager.get("GROQ_API_KEY")

def test_missing_api_key(monkeypatch):
    """Check that requesting an unavailable key raises KeyError."""
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("apikeyliveclass", raising=False)

    manager = ApiKeyManager()

    with pytest.raises(KeyError, match="GOOGLE_API_KEY"):
        manager.get("GOOGLE_API_KEY")


# ---------------------------------------------------------------------
# MODEL LOADER INITIALIZATION TESTS
# ---------------------------------------------------------------------

def test_model_loader_provider_selection(monkeypatch):
    """Check that providers are selected from configuration."""
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)

    config = {
        "embedding_model": {
            "huggingface": {"provider": "huggingface"}
        },
        "llm": {
            "groq": {"provider": "groq"}
        }
    }

    monkeypatch.setattr(model_loader, "load_config", lambda: config)
    monkeypatch.setattr(model_loader, "ApiKeyManager", MagicMock())

    loader = ModelLoader()

    assert loader.embedding_provider == "huggingface"
    assert loader.llm_provider == "groq"


def test_model_loader_environment_override(monkeypatch):
    """Check that environment variables override configured providers."""
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "google")
    monkeypatch.setenv("LLM_PROVIDER", "google")

    config = {"embedding_model": {}, "llm": {}}
    api_keys = MagicMock()

    monkeypatch.setattr(model_loader, "load_config", lambda: config)
    monkeypatch.setattr(model_loader, "ApiKeyManager", lambda: api_keys)

    loader = ModelLoader()

    assert loader.embedding_provider == "google"
    assert loader.llm_provider == "google"


# ---------------------------------------------------------------------
# EMBEDDING MODEL TESTS
# ---------------------------------------------------------------------

def test_load_huggingface_embeddings(monkeypatch):
    """Check that Hugging Face embeddings are initialized correctly."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "embedding_model": {
            "huggingface": {"model_name": "test-hf-model"}
        }
    }
    loader.embedding_provider = "huggingface"
    loader._embeddings = None

    mock_embeddings = MagicMock()
    constructor = MagicMock(return_value=mock_embeddings)
    monkeypatch.setattr(model_loader, "HuggingFaceEmbeddings", constructor)

    result = loader.load_embeddings()

    assert result == mock_embeddings
    constructor.assert_called_once_with(model_name="test-hf-model")


def test_load_google_embeddings(monkeypatch):
    """Check that Google embeddings are initialized correctly."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "embedding_model": {
            "google": {"model_name": "test-google-model"}
        }
    }
    loader.embedding_provider = "google"
    loader.api_keys = MagicMock()
    loader.api_keys.get.return_value = "google-test-key"
    loader._embeddings = None

    mock_embeddings = MagicMock()
    constructor = MagicMock(return_value=mock_embeddings)
    monkeypatch.setattr(model_loader, "GoogleGenerativeAIEmbeddings", constructor)

    result = loader.load_embeddings()

    assert result == mock_embeddings
    constructor.assert_called_once_with(
        model="test-google-model",
        google_api_key="google-test-key"
    )


def test_load_embeddings_invalid_provider():
    """Check that unsupported embedding providers raise an exception."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "embedding_model": {
            "unsupported": {"model_name": "test-model"}
        }
    }
    loader.embedding_provider = "unsupported"
    loader._embeddings = None

    with pytest.raises(DocumentPortalException):
        loader.load_embeddings()


def test_load_embeddings_missing_config():
    """Check that missing embedding configuration raises an exception."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {"embedding_model": {}}
    loader.embedding_provider = "google"
    loader.api_keys = MagicMock()
    loader._embeddings = None

    with pytest.raises(DocumentPortalException):
        loader.load_embeddings()


# ---------------------------------------------------------------------
# LLM TESTS
# ---------------------------------------------------------------------

def test_load_groq_llm(monkeypatch):
    """Check that Groq LLM is initialized with configured parameters."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "llm": {
            "groq": {
                "model_name": "test-groq-model",
                "temperature": 0.2,
                "max_output_tokens": 1024
            }
        }
    }
    loader.llm_provider = "groq"
    loader.api_keys = MagicMock()
    loader.api_keys.get.return_value = "groq-test-key"
    loader._llm = None

    mock_llm = MagicMock()
    constructor = MagicMock(return_value=mock_llm)
    monkeypatch.setattr(model_loader, "ChatGroq", constructor)

    result = loader.load_llm()

    assert result == mock_llm
    constructor.assert_called_once_with(
        model="test-groq-model",
        api_key="groq-test-key",
        temperature=0.2,
        max_tokens=1024
    )


def test_load_google_llm(monkeypatch):
    """Check that Google LLM is initialized with configured parameters."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "llm": {
            "google": {
                "model_name": "test-google-model",
                "temperature": 0.3,
                "max_output_tokens": 2048
            }
        }
    }
    loader.llm_provider = "google"
    loader.api_keys = MagicMock()
    loader.api_keys.get.return_value = "google-test-key"
    loader._llm = None

    mock_llm = MagicMock()
    constructor = MagicMock(return_value=mock_llm)
    monkeypatch.setattr(model_loader, "ChatGoogleGenerativeAI", constructor)

    result = loader.load_llm()

    assert result == mock_llm
    constructor.assert_called_once_with(
        model="test-google-model",
        google_api_key="google-test-key",
        temperature=0.3,
        max_output_tokens=2048
    )


def test_load_llm_invalid_provider():
    """Check that unsupported LLM providers raise an exception."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "llm": {
            "unsupported": {"model_name": "test-model"}
        }
    }
    loader.llm_provider = "unsupported"
    loader._llm = None

    with pytest.raises(DocumentPortalException):
        loader.load_llm()


def test_load_llm_missing_config():
    """Check that missing LLM configuration raises an exception."""
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {"llm": {}}
    loader.llm_provider = "groq"
    loader.api_keys = MagicMock()
    loader._llm = None

    with pytest.raises(DocumentPortalException):
        loader.load_llm()


# ---------------------------------------------------------------------
# WORKFLOW
# ---------------------------------------------------------------------

"""
WORKFLOW:
1. Test API key loading from environment variables and JSON secrets.
2. Verify environment priority and missing-key handling.
3. Test provider selection from configuration and environment variables.
4. Mock Hugging Face and Google embedding constructors.
5. Mock Groq and Google LLM constructors.
6. Verify unsupported providers and missing configurations.

FLOWCHART:

    API KEY TESTS
          |
          v
    Environment / JSON
          |
          v
    Validate API Keys
          |
          v
    PROVIDER SELECTION
          |
          v
    Configuration / Environment
          |
          v
    EMBEDDING TESTS
          |
          v
    Hugging Face / Google
          |
          v
    LLM TESTS
          |
          v
    Groq / Google
          |
          v
    Invalid Provider / Missing Config
"""
