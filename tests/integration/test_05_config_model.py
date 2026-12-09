
"""
MODULE: test_05_config_model.py

PURPOSE:
    Integration tests for API key management, provider selection,
    embedding initialization, and LLM initialization.

FUNCTION / FIXTURE DEFINITIONS:
    create_model_loader() - Creates a ModelLoader instance with test configuration.
    test_api_keys_from_json_secret() - Tests loading API keys from JSON.
    test_environment_keys_override_json() - Tests environment variable precedence.
    test_missing_api_key() - Tests missing API key handling.
    test_provider_selection_from_config() - Tests provider selection from config.
    test_provider_environment_override() - Tests environment-based provider override.
    test_load_huggingface_embeddings() - Tests Hugging Face embedding initialization.
    test_load_google_embeddings() - Tests Google embedding initialization.
    test_load_groq_llm() - Tests Groq LLM initialization.
    test_load_google_llm() - Tests Google Gemini initialization.
    test_invalid_embedding_provider() - Tests unsupported embedding providers.
    test_invalid_llm_provider() - Tests unsupported LLM providers.

NOTES:
    - Real model APIs are not called. Model constructors are mocked.
    - API key handling is tested using controlled environment variables.
    - ModelLoader.__new__() bypasses __init__() for isolated model tests.
    - Cache attributes are initialized manually to match ModelLoader.__init__().
"""

import json
from unittest.mock import MagicMock

import pytest

import multi_doc_chat.utils.model_loader as model_loader
from multi_doc_chat.utils.model_loader import ApiKeyManager, ModelLoader
from multi_doc_chat.exception.custom_exception import DocumentPortalException


# ---------------------------------------------------------
# HELPER
# ---------------------------------------------------------

def create_model_loader(config, embedding_provider="huggingface", llm_provider="groq"):
    """Create a ModelLoader instance with controlled test configuration."""

    # 1. Create an instance without running the real constructor.
    loader = ModelLoader.__new__(ModelLoader)

    # 2. Provide test configuration and a mocked API key manager.
    loader.config = config
    loader.api_keys = MagicMock()

    # 3. Set the selected providers.
    loader.embedding_provider = embedding_provider
    loader.llm_provider = llm_provider

    # 4. Initialize the model caches used by load_embeddings() and load_llm().
    loader._embeddings = None
    loader._llm = None

    return loader


# ---------------------------------------------------------
# 1. API KEY MANAGEMENT TESTS
# ---------------------------------------------------------

def test_api_keys_from_json_secret(monkeypatch):
    """Verify that API keys are loaded from the JSON environment secret."""

    # 1. Remove direct API keys to isolate JSON secret behavior.
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    # 2. Prepare JSON secret.
    secret = {
        "GOOGLE_API_KEY": "google-json-key",
        "GROQ_API_KEY": "groq-json-key",
    }
    monkeypatch.setenv("apikeyliveclass", json.dumps(secret))

    # 3. Initialize the API key manager.
    manager = ApiKeyManager()

    # 4. Verify that both keys are loaded.
    assert manager.get("GOOGLE_API_KEY") == "google-json-key"
    assert manager.get("GROQ_API_KEY") == "groq-json-key"


def test_environment_keys_override_json(monkeypatch):
    """Verify that direct environment keys override JSON secret values."""

    # 1. Remove existing API keys from the test environment.
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    # 2. Provide API keys through the JSON secret.
    secret = {
        "GOOGLE_API_KEY": "google-json-key",
        "GROQ_API_KEY": "groq-json-key",
    }
    monkeypatch.setenv("apikeyliveclass", json.dumps(secret))

    # 3. Override the Groq key using a direct environment variable.
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")

    # 4. Initialize the API key manager.
    manager = ApiKeyManager()

    # 5. Verify direct environment precedence and JSON fallback.
    assert manager.get("GROQ_API_KEY") == "groq-env-key"
    assert manager.get("GOOGLE_API_KEY") == "google-json-key"


def test_missing_api_key(monkeypatch):
    """Verify that a missing API key raises KeyError."""

    # 1. Remove the requested key and JSON secret.
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("apikeyliveclass", raising=False)

    # 2. Initialize the API key manager.
    manager = ApiKeyManager()

    # 3. Verify that requesting the missing key raises an error.
    with pytest.raises(KeyError):
        manager.get("GOOGLE_API_KEY")


# ---------------------------------------------------------
# 2. PROVIDER SELECTION TESTS
# ---------------------------------------------------------

def test_provider_selection_from_config(monkeypatch):
    """Verify that ModelLoader selects providers from configuration."""

    # 1. Prepare configuration with explicit provider names.
    config = {
        "embedding_model": {
            "google": {"provider": "google", "model_name": "test-embedding"},
        },
        "llm": {
            "google": {"provider": "google", "model_name": "test-llm"},
        },
    }

    # 2. Remove environment-based provider overrides.
    monkeypatch.delenv("EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)

    # 3. Prevent .env from reloading provider variables.
    monkeypatch.setattr(model_loader, "load_dotenv", lambda **kwargs: None)

    # 4. Mock config loading and initialize ModelLoader.
    monkeypatch.setattr(model_loader, "load_config", lambda: config)
    loader = ModelLoader()

    # 5. Verify providers selected from configuration.
    assert loader.embedding_provider == "google"
    assert loader.llm_provider == "google"


def test_provider_environment_override(monkeypatch):
    """Verify that environment variables override configured providers."""

    # 1. Prepare configuration with Hugging Face and Groq.
    config = {
        "embedding_model": {
            "huggingface": {"provider": "huggingface", "model_name": "test-embedding"},
        },
        "llm": {
            "groq": {"provider": "groq", "model_name": "test-llm"},
        },
    }

    # 2. Set environment variables to override configured providers.
    monkeypatch.setenv("EMBEDDING_PROVIDER", "google")
    monkeypatch.setenv("LLM_PROVIDER", "google")

    # 3. Mock config loading and initialize ModelLoader.
    monkeypatch.setattr(model_loader, "load_config", lambda: config)
    loader = ModelLoader()

    # 4. Verify that environment values take precedence.
    assert loader.embedding_provider == "google"
    assert loader.llm_provider == "google"


# ---------------------------------------------------------
# 3. EMBEDDING INITIALIZATION TESTS
# ---------------------------------------------------------

def test_load_huggingface_embeddings(monkeypatch):
    """Verify that Hugging Face embeddings are initialized and cached."""

    # 1. Prepare the Hugging Face embedding configuration.
    config = {
        "embedding_model": {
            "huggingface": {"model_name": "test-hf-model"},
        },
    }
    loader = create_model_loader(config)

    # 2. Create a fake embedding object.
    fake_embeddings = MagicMock()

    # 3. Mock the Hugging Face embedding constructor.
    constructor = MagicMock(return_value=fake_embeddings)
    monkeypatch.setattr(model_loader, "HuggingFaceEmbeddings", constructor)

    # 4. Load embeddings and verify the returned object.
    result = loader.load_embeddings()
    assert result is fake_embeddings

    # 5. Verify the constructor received the configured model name.
    constructor.assert_called_once_with(model_name="test-hf-model")

    # 6. Verify that the loaded object is cached.
    assert loader.load_embeddings() is fake_embeddings
    constructor.assert_called_once()


def test_load_google_embeddings(monkeypatch):
    """Verify that Google embeddings receive the configured model and API key."""

    # 1. Prepare Google embedding configuration.
    config = {
        "embedding_model": {
            "google": {"model_name": "test-google-model"},
        },
    }
    loader = create_model_loader(config, embedding_provider="google")
    loader.api_keys.get.return_value = "google-test-key"

    # 2. Create a fake embedding object.
    fake_embeddings = MagicMock()

    # 3. Mock the Google embedding constructor.
    constructor = MagicMock(return_value=fake_embeddings)
    monkeypatch.setattr(model_loader, "GoogleGenerativeAIEmbeddings", constructor)

    # 4. Load embeddings and verify the returned object.
    result = loader.load_embeddings()
    assert result is fake_embeddings

    # 5. Verify model name and API key passed to the constructor.
    constructor.assert_called_once_with(
        model="test-google-model",
        google_api_key="google-test-key",
    )

    # 6. Verify that the embedding object is cached.
    assert loader.load_embeddings() is fake_embeddings
    constructor.assert_called_once()


# ---------------------------------------------------------
# 4. LLM INITIALIZATION TESTS
# ---------------------------------------------------------

def test_load_groq_llm(monkeypatch):
    """Verify that Groq receives configured model parameters and API key."""

    # 1. Prepare Groq configuration.
    config = {
        "llm": {
            "groq": {
                "model_name": "test-groq-model",
                "temperature": 0.2,
                "max_output_tokens": 1024,
            },
        },
    }
    loader = create_model_loader(config)
    loader.api_keys.get.return_value = "groq-test-key"

    # 2. Create a fake LLM object.
    fake_llm = MagicMock()

    # 3. Mock the Groq chat model constructor.
    constructor = MagicMock(return_value=fake_llm)
    monkeypatch.setattr(model_loader, "ChatGroq", constructor)

    # 4. Load the LLM and verify the returned object.
    result = loader.load_llm()
    assert result is fake_llm

    # 5. Verify the configured parameters.
    constructor.assert_called_once_with(
        model="test-groq-model",
        api_key="groq-test-key",
        temperature=0.2,
        max_tokens=1024,
    )

    # 6. Verify that the LLM object is cached.
    assert loader.load_llm() is fake_llm
    constructor.assert_called_once()


def test_load_google_llm(monkeypatch):
    """Verify that Google Gemini receives configured model parameters."""

    # 1. Prepare Google LLM configuration.
    config = {
        "llm": {
            "google": {
                "model_name": "test-google-model",
                "temperature": 0.3,
                "max_output_tokens": 2048,
            },
        },
    }
    loader = create_model_loader(config, llm_provider="google")
    loader.api_keys.get.return_value = "google-test-key"

    # 2. Create a fake LLM object.
    fake_llm = MagicMock()

    # 3. Mock the Google chat model constructor.
    constructor = MagicMock(return_value=fake_llm)
    monkeypatch.setattr(model_loader, "ChatGoogleGenerativeAI", constructor)

    # 4. Load the LLM and verify the returned object.
    result = loader.load_llm()
    assert result is fake_llm

    # 5. Verify configured parameters and API key.
    constructor.assert_called_once_with(
        model="test-google-model",
        google_api_key="google-test-key",
        temperature=0.3,
        max_output_tokens=2048,
    )

    # 6. Verify that the LLM object is cached.
    assert loader.load_llm() is fake_llm
    constructor.assert_called_once()


# ---------------------------------------------------------
# 5. INVALID PROVIDER TESTS
# ---------------------------------------------------------

def test_invalid_embedding_provider():
    """Verify that unsupported embedding providers raise DocumentPortalException."""

    # 1. Create a loader with an unsupported embedding provider.
    config = {"embedding_model": {}}
    loader = create_model_loader(config, embedding_provider="unsupported")

    # 2. Verify that the loading error is wrapped.
    with pytest.raises(DocumentPortalException):
        loader.load_embeddings()


def test_invalid_llm_provider():
    """Verify that unsupported LLM providers raise DocumentPortalException."""

    # 1. Create a loader with an unsupported LLM provider.
    config = {"llm": {}}
    loader = create_model_loader(config, llm_provider="unsupported")

    # 2. Verify that the loading error is wrapped.
    with pytest.raises(DocumentPortalException):
        loader.load_llm()


# ---------------------------------------------------------
# WORKFLOW
# ---------------------------------------------------------

# 1. Test API key loading from JSON and environment variables.
# 2. Verify environment variables take precedence over JSON secrets.
# 3. Test missing API key handling.
# 4. Verify provider selection from config.yaml.
# 5. Verify environment-based provider overrides.
# 6. Mock and test Hugging Face and Google embedding initialization.
# 7. Mock and test Groq and Google Gemini LLM initialization.
# 8. Verify model caching within the ModelLoader instance.
# 9. Verify unsupported providers raise DocumentPortalException.

# FLOWCHART
#
#          test_05_config_model.py
#                    |
#          +---------+---------+
#          |                   |
#     API Key Tests       Provider Tests
#          |                   |
#      JSON / ENV          Config / ENV
#          |                   |
#          +---------+---------+
#                    |
#             ModelLoader
#                    |
#          +---------+---------+
#          |                   |
#      Embeddings              LLM
#          |                   |
#    +-----+-----+       +-----+-----+
#    |           |       |           |
# HuggingFace  Google   Groq       Gemini
#                    |
#              Cache Models
#                    |
#             Invalid Provider
#                    |
#          DocumentPortalException
