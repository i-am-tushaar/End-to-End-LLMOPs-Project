
"""
MODULE: test_model_loader.py

PURPOSE:
    Test API key management, provider selection, embedding loading,
    LLM loading, caching, and error handling.

FUNCTION DEFINITIONS:
    test_api_keys_from_environment(): Tests environment API keys.
    test_api_keys_from_json_secret(): Tests JSON secret API keys.
    test_environment_keys_override_json(): Tests environment precedence.
    test_invalid_json_uses_environment_keys(): Tests invalid JSON fallback.
    test_missing_api_keys(): Tests missing-key behavior.
    test_missing_api_key(): Tests retrieval of an unavailable key.
    test_model_loader_provider_selection(): Tests config-based providers.
    test_model_loader_environment_override(): Tests environment overrides.
    test_load_huggingface_embeddings(): Tests Hugging Face initialization.
    test_load_google_embeddings(): Tests Google embedding initialization.
    test_load_embeddings_invalid_provider(): Tests invalid provider.
    test_load_embeddings_missing_config(): Tests missing configuration.
    test_load_groq_llm(): Tests Groq initialization.
    test_load_google_llm(): Tests Gemini initialization.
    test_load_llm_invalid_provider(): Tests invalid LLM provider.
    test_load_llm_missing_config(): Tests missing LLM configuration.

NOTES:
    - Model constructors are mocked to avoid API calls and downloads.
    - ModelLoader caches initialized embedding and LLM instances.
    - API keys are read from environment variables or JSON secrets.
    - Environment variables take precedence over JSON secret values.
"""

import json
from unittest.mock import MagicMock

import pytest

import multi_doc_chat.utils.model_loader as model_loader
from multi_doc_chat.utils.model_loader import ApiKeyManager, ModelLoader
from multi_doc_chat.exception.custom_exception import DocumentPortalException


# ============================================================
# API KEY MANAGER TESTS
# ============================================================

# TEST 1: Load API keys from environment variables.
# Objective: Verify that both supported keys are retrieved.

def test_api_keys_from_environment(monkeypatch):
    """Verify that API keys are loaded from environment variables."""

    # 1. Remove any existing JSON secret.
    monkeypatch.delenv("apikeyliveclass", raising=False)

    # 2. Configure environment API keys.
    monkeypatch.setenv("GOOGLE_API_KEY", "google-env-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")

    # 3. Initialize the manager.
    manager = ApiKeyManager()

    # 4. Verify both keys.
    assert manager.get("GOOGLE_API_KEY") == "google-env-key"
    assert manager.get("GROQ_API_KEY") == "groq-env-key"


# TEST 2: Load API keys from JSON secret.
# Objective: Verify that keys are extracted from valid JSON.

def test_api_keys_from_json_secret(monkeypatch):
    """Verify that API keys are loaded from the JSON secret."""

    # 1. Configure a JSON secret.
    monkeypatch.setenv("apikeyliveclass", json.dumps({
        "GOOGLE_API_KEY": "google-json-key",
        "GROQ_API_KEY": "groq-json-key",
    }))

    # 2. Remove direct environment keys.
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    # 3. Initialize the manager.
    manager = ApiKeyManager()

    # 4. Verify the extracted keys.
    assert manager.get("GOOGLE_API_KEY") == "google-json-key"
    assert manager.get("GROQ_API_KEY") == "groq-json-key"


# TEST 3: Environment keys override JSON keys.
# Objective: Verify environment variable precedence.

def test_environment_keys_override_json(monkeypatch):
    """Verify that direct environment keys override JSON values."""

    # 1. Configure JSON secret values.
    monkeypatch.setenv("apikeyliveclass", json.dumps({
        "GOOGLE_API_KEY": "google-json-key",
        "GROQ_API_KEY": "groq-json-key",
    }))

    # 2. Override only the Groq key through the environment.
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")

    # 3. Initialize the manager.
    manager = ApiKeyManager()

    # 4. Verify both sources.
    assert manager.get("GOOGLE_API_KEY") == "google-json-key"
    assert manager.get("GROQ_API_KEY") == "groq-env-key"


# TEST 4: Handle invalid JSON secret.
# Objective: Verify fallback to direct environment keys.

def test_invalid_json_uses_environment_keys(monkeypatch):
    """Verify that invalid JSON does not block environment keys."""

    # 1. Configure invalid JSON.
    monkeypatch.setenv("apikeyliveclass", "{invalid-json")

    # 2. Configure valid environment keys.
    monkeypatch.setenv("GOOGLE_API_KEY", "google-env-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")

    # 3. Initialize the manager.
    manager = ApiKeyManager()

    # 4. Verify environment fallback.
    assert manager.get("GOOGLE_API_KEY") == "google-env-key"
    assert manager.get("GROQ_API_KEY") == "groq-env-key"


# TEST 5: Handle missing API keys.
# Objective: Verify initialization succeeds but key retrieval fails.

def test_missing_api_keys(monkeypatch):
    """Verify that missing keys raise KeyError when requested."""

    # 1. Remove all API key sources.
    monkeypatch.delenv("apikeyliveclass", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    # 2. Initialize the manager.
    manager = ApiKeyManager()

    # 3. Verify missing keys raise KeyError.
    with pytest.raises(KeyError, match="GOOGLE_API_KEY"):
        manager.get("GOOGLE_API_KEY")

    with pytest.raises(KeyError, match="GROQ_API_KEY"):
        manager.get("GROQ_API_KEY")


# TEST 6: Request an unavailable API key.
# Objective: Verify meaningful error handling for an unknown key.

def test_missing_api_key(monkeypatch):
    """Verify that requesting an unknown key raises KeyError."""

    # 1. Configure at least one valid API key.
    monkeypatch.delenv("apikeyliveclass", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    # 2. Initialize the manager.
    manager = ApiKeyManager()

    # 3. Request an unknown key.
    with pytest.raises(KeyError, match="UNKNOWN_API_KEY"):
        manager.get("UNKNOWN_API_KEY")


# ============================================================
# MODEL LOADER INITIALIZATION TESTS
# ============================================================

# TEST 7: Select providers from configuration.
# Objective: Verify that configured providers are selected.

def test_model_loader_provider_selection(monkeypatch):
    """Verify that providers are inferred from application config."""

    # 1. Use production mode to avoid loading a local .env file.
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")

    # 2. Provide configuration with provider selections.
    config = {
        "embedding_model": {
            "huggingface": {
                "provider": "huggingface",
                "model_name": "test-embedding",
            }
        },
        "llm": {
            "groq": {
                "provider": "groq",
                "model_name": "test-llm",
            }
        },
    }

    # 3. Mock configuration loading.
    monkeypatch.setattr(model_loader, "load_config", lambda: config)

    # 4. Initialize ModelLoader.
    loader = ModelLoader()

    # 5. Verify selected providers.
    assert loader.embedding_provider == "huggingface"
    assert loader.llm_provider == "groq"


# TEST 8: Override providers through environment variables.
# Objective: Verify environment provider settings take priority.

def test_model_loader_environment_override(monkeypatch):
    """Verify that environment variables override config providers."""

    # 1. Configure production mode and provider overrides.
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("EMBEDDING_PROVIDER", " GOOGLE ")
    monkeypatch.setenv("LLM_PROVIDER", " GOOGLE ")
    monkeypatch.setenv("GOOGLE_API_KEY", "google-test-key")

    # 2. Provide an empty configuration.
    monkeypatch.setattr(
        model_loader,
        "load_config",
        lambda: {"embedding_model": {}, "llm": {}},
    )

    # 3. Initialize ModelLoader.
    loader = ModelLoader()

    # 4. Verify provider normalization and API key validation.
    assert loader.embedding_provider == "google"
    assert loader.llm_provider == "google"
    assert loader.api_keys.get("GOOGLE_API_KEY") == "google-test-key"


# ============================================================
# EMBEDDING MODEL TESTS
# ============================================================

# TEST 9: Load Hugging Face embeddings.
# Objective: Verify model initialization and caching.

def test_load_huggingface_embeddings(monkeypatch):
    """Verify Hugging Face embeddings are initialized and cached."""

    # 1. Prepare a loader with Hugging Face configuration.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "embedding_model": {
            "huggingface": {"model_name": "test-hf-model"}
        }
    }
    loader.embedding_provider = "huggingface"
    loader._embeddings = None

    # 2. Mock the embedding constructor.
    mock_embeddings = MagicMock()
    constructor = MagicMock(return_value=mock_embeddings)
    monkeypatch.setattr(model_loader, "HuggingFaceEmbeddings", constructor)

    # 3. Load embeddings.
    result = loader.load_embeddings()

    # 4. Verify initialization.
    assert result is mock_embeddings
    constructor.assert_called_once_with(model_name="test-hf-model")

    # 5. Verify the cached instance is reused.
    assert loader.load_embeddings() is mock_embeddings
    constructor.assert_called_once()


# TEST 10: Load Google embeddings.
# Objective: Verify Google model initialization and caching.

def test_load_google_embeddings(monkeypatch):
    """Verify Google embeddings use the configured API key."""

    # 1. Prepare a loader with Google configuration.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "embedding_model": {
            "google": {"model_name": "test-google-model"}
        }
    }
    loader.embedding_provider = "google"
    loader._embeddings = None
    loader.api_keys = MagicMock()
    loader.api_keys.get.return_value = "google-test-key"

    # 2. Mock the Google embedding constructor.
    mock_embeddings = MagicMock()
    constructor = MagicMock(return_value=mock_embeddings)
    monkeypatch.setattr(
        model_loader,
        "GoogleGenerativeAIEmbeddings",
        constructor,
    )

    # 3. Load embeddings.
    result = loader.load_embeddings()

    # 4. Verify constructor arguments.
    assert result is mock_embeddings
    constructor.assert_called_once_with(
        model="test-google-model",
        google_api_key="google-test-key",
    )

    # 5. Verify cached instance reuse.
    assert loader.load_embeddings() is mock_embeddings
    constructor.assert_called_once()


# TEST 11: Handle invalid embedding provider.
# Objective: Verify unsupported providers raise a custom exception.

def test_load_embeddings_invalid_provider():
    """Verify that an unsupported embedding provider is rejected."""

    # 1. Prepare a loader with an unsupported provider.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {"embedding_model": {"unsupported": {}}}
    loader.embedding_provider = "unsupported"
    loader._embeddings = None

    # 2. Verify the wrapped exception.
    with pytest.raises(DocumentPortalException, match="Failed to load embeddings"):
        loader.load_embeddings()


# TEST 12: Handle missing embedding configuration.
# Objective: Verify missing provider settings are handled.

def test_load_embeddings_missing_config():
    """Verify that missing embedding configuration raises an exception."""

    # 1. Prepare a loader with an absent provider configuration.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {"embedding_model": {}}
    loader.embedding_provider = "google"
    loader._embeddings = None

    # 2. Verify the wrapped exception.
    with pytest.raises(DocumentPortalException, match="Failed to load embeddings"):
        loader.load_embeddings()


# ============================================================
# CHAT MODEL TESTS
# ============================================================

# TEST 13: Load Groq LLM.
# Objective: Verify Groq initialization and caching.

def test_load_groq_llm(monkeypatch):
    """Verify Groq is initialized with its configured parameters."""

    # 1. Prepare a loader with Groq configuration.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "llm": {
            "groq": {
                "model_name": "test-groq-model",
                "temperature": 0.3,
                "max_output_tokens": 1024,
            }
        }
    }
    loader.llm_provider = "groq"
    loader._llm = None
    loader.api_keys = MagicMock()
    loader.api_keys.get.return_value = "groq-test-key"

    # 2. Mock the Groq constructor.
    mock_llm = MagicMock()
    constructor = MagicMock(return_value=mock_llm)
    monkeypatch.setattr(model_loader, "ChatGroq", constructor)

    # 3. Load the LLM.
    result = loader.load_llm()

    # 4. Verify constructor arguments.
    assert result is mock_llm
    constructor.assert_called_once_with(
        model="test-groq-model",
        api_key="groq-test-key",
        temperature=0.3,
        max_tokens=1024,
    )

    # 5. Verify cached instance reuse.
    assert loader.load_llm() is mock_llm
    constructor.assert_called_once()


# TEST 14: Load Google Gemini LLM.
# Objective: Verify Gemini initialization and caching.

def test_load_google_llm(monkeypatch):
    """Verify Google Gemini is initialized with configured parameters."""

    # 1. Prepare a loader with Google configuration.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {
        "llm": {
            "google": {
                "model_name": "test-gemini-model",
                "temperature": 0.2,
                "max_output_tokens": 1024,
            }
        }
    }
    loader.llm_provider = "google"
    loader._llm = None
    loader.api_keys = MagicMock()
    loader.api_keys.get.return_value = "google-test-key"

    # 2. Mock the Gemini constructor.
    mock_llm = MagicMock()
    constructor = MagicMock(return_value=mock_llm)
    monkeypatch.setattr(
        model_loader,
        "ChatGoogleGenerativeAI",
        constructor,
    )

    # 3. Load the LLM.
    result = loader.load_llm()

    # 4. Verify constructor arguments.
    assert result is mock_llm
    constructor.assert_called_once_with(
        model="test-gemini-model",
        google_api_key="google-test-key",
        temperature=0.2,
        max_output_tokens=1024,
    )

    # 5. Verify cached instance reuse.
    assert loader.load_llm() is mock_llm
    constructor.assert_called_once()


# TEST 15: Handle invalid LLM provider.
# Objective: Verify unsupported LLM providers raise an exception.

def test_load_llm_invalid_provider():
    """Verify that an unsupported LLM provider is rejected."""

    # 1. Prepare a loader with an unsupported provider.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {"llm": {"unsupported": {}}}
    loader.llm_provider = "unsupported"
    loader._llm = None

    # 2. Verify the wrapped exception.
    with pytest.raises(DocumentPortalException, match="Failed to load LLM"):
        loader.load_llm()


# TEST 16: Handle missing LLM configuration.
# Objective: Verify missing provider settings are handled.

def test_load_llm_missing_config():
    """Verify that missing LLM configuration raises an exception."""

    # 1. Prepare a loader with an absent provider configuration.
    loader = ModelLoader.__new__(ModelLoader)
    loader.config = {"llm": {}}
    loader.llm_provider = "groq"
    loader._llm = None

    # 2. Verify the wrapped exception.
    with pytest.raises(DocumentPortalException, match="Failed to load LLM"):
        loader.load_llm()


# ============================================================
# WORKFLOW
# ============================================================
#
# 1. ApiKeyManager reads API keys from environment or JSON secret.
# 2. ModelLoader reads config.yaml.
# 3. Provider selection uses config or environment overrides.
# 4. load_embeddings() initializes Hugging Face or Google embeddings.
# 5. load_llm() initializes Groq or Google Gemini.
# 6. Initialized models are cached and reused.
# 7. Errors are wrapped in DocumentPortalException.
#
# ============================================================
# FLOWCHART
# ============================================================
#
# Environment / JSON Secret
#          |
#          v
#    ApiKeyManager
#          |
#          v
#      ModelLoader <---- config.yaml
#          |
#          v
#    Provider Selection
#          |
#       +--+--+
#       |     |
#       v     v
#  Embeddings  Chat LLM
#       |     |
#       v     v
#  HuggingFace / Google
#       |     |
#       v     v
#     Cache and Reuse
#          |
#          v
#      Return Model
#
# ============================================================
