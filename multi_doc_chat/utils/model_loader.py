
"""
Module: model_loader.py

Purpose:
    Centralizes configuration, API key management, embedding initialization,
    and LLM initialization for the Multi-Document RAG application.

Workflow:
    Load .env -> Load config.yaml -> Select providers -> Load API keys
    -> Initialize embeddings and/or LLM -> Reuse cached model instances.

Supported Providers:
    Embeddings: Hugging Face, Google
    LLMs: Groq, Google Gemini

Important Notes:
    - API keys are required only when the selected provider needs them.
    - Hugging Face embeddings do not require an API key.
    - Models are cached within each ModelLoader instance.
    - Direct environment variables override JSON secret values.
    - API keys must never be logged.
"""

import json
import os
import sys

from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq

try:
    from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
except ImportError:
    ChatGoogleGenerativeAI = None
    GoogleGenerativeAIEmbeddings = None

from multi_doc_chat.utils.config_loader import load_config
from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.exception.custom_exception import DocumentPortalException


class ApiKeyManager:
    """Load API keys from environment variables or a JSON secret."""

    SUPPORTED_KEYS = ("GOOGLE_API_KEY", "GROQ_API_KEY")

    def __init__(self):
        self.api_keys = {}
        raw_secret = os.getenv("apikeyliveclass")

        if raw_secret:
            try:
                secret_values = json.loads(raw_secret)
                if isinstance(secret_values, dict):
                    self.api_keys.update({
                        key: secret_values[key]
                        for key in self.SUPPORTED_KEYS
                        if secret_values.get(key)
                    })
                else:
                    log.warning("ECS API secret must contain a JSON object")
            except (json.JSONDecodeError, TypeError):
                log.warning("Could not parse apikeyliveclass JSON secret")

        # Direct environment variables take precedence.
        for key in self.SUPPORTED_KEYS:
            if os.getenv(key):
                self.api_keys[key] = os.getenv(key)

        log.info("API key manager initialized")

    def get(self, key: str) -> str:
        """Return the requested API key or raise KeyError."""
        value = self.api_keys.get(key) or os.getenv(key)
        if not value:
            raise KeyError(f"API key '{key}' is missing")
        return value


class ModelLoader:
    """Load and cache configured embedding and chat models."""

    def __init__(self):
        if os.getenv("APP_ENV", "development").lower() != "production":
            load_dotenv(override=False)
            log.info("Running in LOCAL mode")
        else:
            log.info("Running in PRODUCTION mode")

        self.config = load_config()
        self.api_keys = ApiKeyManager()

        embedding_config = self.config.get("embedding_model", {})
        llm_config = self.config.get("llm", {})

        configured_embedding = next(
            (name for name, settings in embedding_config.items()
             if isinstance(settings, dict) and settings.get("provider") == name),
            "huggingface"
        )
        configured_llm = next(
            (name for name, settings in llm_config.items()
             if isinstance(settings, dict) and settings.get("provider") == name),
            "groq"
        )

        self.embedding_provider = os.getenv(
            "EMBEDDING_PROVIDER", configured_embedding
        ).strip().lower()

        self.llm_provider = os.getenv(
            "LLM_PROVIDER", configured_llm
        ).strip().lower()

        self._embeddings = None
        self._llm = None

        log.info("Selected providers",
                 embedding_provider=self.embedding_provider,
                 llm_provider=self.llm_provider)

    def load_embeddings(self):
        """Initialize and cache the configured embedding model."""
        if self._embeddings is not None:
            return self._embeddings

        try:
            provider = self.embedding_provider
            cfg = self.config["embedding_model"][provider]
            model = cfg["model_name"]

            if provider == "huggingface":
                self._embeddings = HuggingFaceEmbeddings(model_name=model)

            elif provider == "google":
                if GoogleGenerativeAIEmbeddings is None:
                    raise ImportError("Install langchain-google-genai")

                self._embeddings = GoogleGenerativeAIEmbeddings(
                    model=model,
                    google_api_key=self.api_keys.get("GOOGLE_API_KEY")
                )
            else:
                raise ValueError(f"Unsupported embedding provider: {provider}")

            log.info("Embeddings loaded", provider=provider, model=model)
            return self._embeddings

        except Exception as e:
            log.error("Failed to load embeddings", error=str(e))
            raise DocumentPortalException("Failed to load embeddings", sys) from e

    def load_llm(self):
        """Initialize and cache the configured chat model."""
        if self._llm is not None:
            return self._llm

        try:
            provider = self.llm_provider
            cfg = self.config["llm"][provider]

            model = cfg["model_name"]
            temperature = cfg.get("temperature", 0)
            max_tokens = cfg.get("max_output_tokens", 2048)

            if provider == "groq":
                self._llm = ChatGroq(
                    model=model,
                    api_key=self.api_keys.get("GROQ_API_KEY"),
                    temperature=temperature,
                    max_tokens=max_tokens
                )

            elif provider == "google":
                if ChatGoogleGenerativeAI is None:
                    raise ImportError("Install langchain-google-genai")

                self._llm = ChatGoogleGenerativeAI(
                    model=model,
                    google_api_key=self.api_keys.get("GOOGLE_API_KEY"),
                    temperature=temperature,
                    max_output_tokens=max_tokens
                )
            else:
                raise ValueError(f"Unsupported LLM provider: {provider}")

            log.info("LLM loaded", provider=provider, model=model)
            return self._llm

        except Exception as e:
            log.error("Failed to load LLM", error=str(e))
            raise DocumentPortalException("Failed to load LLM", sys) from e


# WORKFLOW:
#
# 1. Load environment variables and config.yaml.
# 2. Resolve embedding and LLM providers.
# 3. Read available API keys without requiring them immediately.
# 4. load_embeddings() initializes Hugging Face or Google embeddings.
# 5. load_llm() initializes Groq or Google Gemini.
# 6. Cache each model within this ModelLoader instance.
# 7. Ingestion and retrieval reuse the configured embeddings.
# 8. RAG and applicable Guardrails reuse the configured LLM.
#
# FLOWCHART:
#
#          Application
#               |
#          ModelLoader
#               |
#       Config + API Keys
#               |
#         Provider Selection
#               |
#        +------+------+
#        |             |
#   Embeddings         LLM
#        |             |
#   Hugging Face      Groq
#        or             or
#      Google        Gemini
#        |             |
#      FAISS       RAG / Guardrails
#
