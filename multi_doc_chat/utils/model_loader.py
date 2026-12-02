"""
Module: model_loader.py

Purpose:
    Centralizes environment configuration, API key management, embedding
    model initialization, and chat model initialization for the RAG
    application. Supports Hugging Face and Google embeddings, plus Groq
    and Google Gemini chat models.

Workflow:
    Application Startup
        -> Load Local .env (Development Only)
        -> Read config.yaml
        -> Resolve Embedding and LLM Providers
        -> Load API Keys
        -> Validate Selected LLM API Key
        -> Initialize Embedding Model
        -> Initialize Chat Model
        -> Provide Models to Ingestion and RAG Components

Main Classes:

    ApiKeyManager:
        Retrieves Google and Groq API keys from direct environment
        variables or a JSON secret supplied through the
        apikeyliveclass environment variable. Direct environment
        variables take precedence over values in the JSON secret.

    ModelLoader:
        Reads application configuration, selects the configured
        embedding and LLM providers, validates required credentials,
        and creates the requested model instances.

Function Reference:

    ApiKeyManager.__init__():
        Reads supported API keys from the ECS JSON secret and direct
        environment variables. Raises DocumentPortalException if no
        supported API key is available.

    ApiKeyManager.get(key):
        Returns the requested API key from the loaded key dictionary
        or environment. Raises KeyError when the key is unavailable.

    ModelLoader.__init__():
        Loads .env in non-production environments without overriding
        existing environment variables, reads config.yaml, resolves
        provider selections, and validates the selected LLM API key.

    ModelLoader.load_embeddings():
        Initializes the configured Hugging Face or Google embedding
        model using the model settings in config.yaml.

    ModelLoader.load_llm():
        Initializes the configured Groq or Google Gemini chat model
        using the model name, temperature, token limit, and API key
        from the configuration and environment.

Configuration:
    Provider selection can be controlled through:
        EMBEDDING_PROVIDER
        LLM_PROVIDER
        APP_ENV

    If provider environment variables are not set, provider defaults
    are inferred from config.yaml.

Supported Providers:

    Embeddings:
        - Hugging Face: HuggingFaceEmbeddings
        - Google: GoogleGenerativeAIEmbeddings

    Chat Models:
        - Groq: ChatGroq
        - Google: ChatGoogleGenerativeAI

Error Handling:
    Missing API keys, unsupported providers, missing optional Google
    packages, and model initialization failures are logged and raised
    through DocumentPortalException or the relevant underlying error.

Dependencies:
    - python-dotenv
    - LangChain Hugging Face
    - LangChain Groq
    - LangChain Google GenAI (optional unless Google is selected)
    - config_loader.load_config
    - Custom Logger
    - DocumentPortalException

Pipeline Position:
    This module is a shared model-initialization utility. data_ingestion.py
    uses its embedding model to vectorize document chunks for FAISS.
    retrieval.py uses its chat model to rewrite questions and generate
    answers. Other Guardrails components can reuse the configured model
    rather than creating unnecessary model instances.

Important Notes:
    - Local .env values are loaded only outside production.
    - Existing environment variables are not overwritten by load_dotenv.
    - Direct API key environment variables override JSON secret values.
    - Google integrations are optional until a Google provider is selected.
    - API keys must never be printed or included in application logs.
    - The module's main block provides a basic manual model-loading test.
"""

from __future__ import annotations

import json
import os
import sys

from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq

try:
    from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
except ImportError:  # Google support is optional unless selected.
    ChatGoogleGenerativeAI = None
    GoogleGenerativeAIEmbeddings = None

from multi_doc_chat.utils.config_loader import load_config
from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.exception.custom_exception import DocumentPortalException


class ApiKeyManager:
    """Load supported API keys from environment variables or an ECS JSON secret."""

    SUPPORTED_KEYS = ("GOOGLE_API_KEY", "GROQ_API_KEY")

    def __init__(self):
        """Load available API keys and validate that at least one is configured."""
        self.api_keys = {}
        raw_secret = os.getenv("apikeyliveclass")

        if raw_secret:
            try:
                secret_values = json.loads(raw_secret)
                if isinstance(secret_values, dict):
                    self.api_keys.update({key: secret_values[key] for key in self.SUPPORTED_KEYS if secret_values.get(key)})
                else:
                    log.warning("ECS API secret must contain a JSON object")
            except (json.JSONDecodeError, TypeError):
                log.warning("Could not parse apikeyliveclass JSON secret")

        # Direct environment variables take precedence over JSON secret values.
        for key in self.SUPPORTED_KEYS:
            if os.getenv(key):
                self.api_keys[key] = os.getenv(key)

        if not any(self.api_keys.values()):
            raise DocumentPortalException("Missing API keys: configure GOOGLE_API_KEY or GROQ_API_KEY", sys)

        log.info("API key manager initialized")

    def get(self, key: str) -> str:
        """Return an API key or raise KeyError when it is unavailable."""
        value = self.api_keys.get(key) or os.getenv(key)
        if not value:
            raise KeyError(f"API key '{key}' is missing")
        return value


class ModelLoader:
    """Load the configured embedding provider and chat model provider."""

    def __init__(self):
        """Load configuration, resolve providers, and validate required credentials."""
        if os.getenv("APP_ENV", "development").lower() != "production":
            load_dotenv(override=False)
            log.info("Running in LOCAL mode")
        else:
            log.info("Running in PRODUCTION mode")

        self.config = load_config()
        self.api_keys = ApiKeyManager()

        embedding_defaults = self.config.get("embedding_model", {})
        llm_defaults = self.config.get("llm", {})

        configured_embedding_provider = next(
            (name for name, settings in embedding_defaults.items()
             if isinstance(settings, dict) and settings.get("provider") == name),
            "huggingface",
        )
        configured_llm_provider = next(
            (name for name, settings in llm_defaults.items()
             if isinstance(settings, dict) and settings.get("provider") == name),
            "groq",
        )

        self.embedding_provider = os.getenv("EMBEDDING_PROVIDER", configured_embedding_provider).strip().lower()
        self.llm_provider = os.getenv("LLM_PROVIDER", configured_llm_provider).strip().lower()

        log.info("Selected providers", embedding_provider=self.embedding_provider, llm_provider=self.llm_provider)

        if self.llm_provider == "google":
            self.api_keys.get("GOOGLE_API_KEY")
        elif self.llm_provider == "groq":
            self.api_keys.get("GROQ_API_KEY")

    def load_embeddings(self):
        """Initialize the configured Google or Hugging Face embedding model."""
        try:
            provider = getattr(
                self,
                "embedding_provider",
                os.getenv("EMBEDDING_PROVIDER", "huggingface"),
            ).strip().lower()
            cfg = self.config["embedding_model"][provider]
            model = cfg["model_name"]

            if provider == "huggingface":
                log.info("Loading embeddings", provider=provider, model=model)
                return HuggingFaceEmbeddings(model_name=model)

            if provider == "google":
                if GoogleGenerativeAIEmbeddings is None:
                    raise ImportError("Install langchain-google-genai to use Google embeddings")
                return GoogleGenerativeAIEmbeddings(model=model, google_api_key=self.api_keys.get("GOOGLE_API_KEY"))

            raise ValueError(f"Unsupported embedding provider: {provider}")

        except Exception as e:
            log.error("Failed to load embeddings", error=str(e))
            raise DocumentPortalException("Failed to load embeddings", sys) from e

    def load_llm(self):
        """Initialize the configured Groq or Google Gemini chat model."""
        try:
            provider = getattr(
                self,
                "llm_provider",
                os.getenv("LLM_PROVIDER", "groq"),
            ).strip().lower()
            cfg = self.config["llm"][provider]

            model = cfg["model_name"]
            temperature = cfg.get("temperature", 0)
            max_tokens = cfg.get("max_output_tokens", 2048)

            log.info("Loading LLM", provider=provider, model=model)

            if provider == "groq":
                return ChatGroq(model=model, api_key=self.api_keys.get("GROQ_API_KEY"),
                                temperature=temperature, max_tokens=max_tokens)

            if provider == "google":
                if ChatGoogleGenerativeAI is None:
                    raise ImportError("Install langchain-google-genai to use Google Gemini")
                return ChatGoogleGenerativeAI(model=model, google_api_key=self.api_keys.get("GOOGLE_API_KEY"),
                                               temperature=temperature, max_output_tokens=max_tokens)

            raise ValueError(f"Unsupported LLM provider: {provider}")

        except Exception as e:
            log.error("Failed to load LLM", error=str(e))
            raise DocumentPortalException("Failed to load LLM", sys) from e


if __name__ == "__main__":
    loader = ModelLoader()
    embeddings = loader.load_embeddings()
    print(f"Embedding dimensions: {len(embeddings.embed_query('Hello'))}")

    llm = loader.load_llm()
    print(llm.invoke("Hello, how are you?").content)


# =============================================================================
# MODEL LOADER - PURPOSE, WORKFLOW & FLOWCHART
# =============================================================================
#
# Purpose:
# Centralized module for API key management, embedding model initialization,
# and chat model initialization. Supports local development and production
# environments with Hugging Face, Google Gemini, and Groq providers.
#
# WORKFLOW DESCRIPTION:
#
# 1. ModelLoader checks APP_ENV to determine whether the application is
#    running locally or in production.
#
# 2. In development, load_dotenv(override=False) loads environment variables
#    from the local .env file without overwriting existing system variables.
#
# 3. In production, API credentials can be supplied through ECS environment
#    variables or the apikeyliveclass JSON secret.
#
# 4. load_config() reads embedding and LLM provider settings from config.yaml.
#
# 5. ApiKeyManager loads GOOGLE_API_KEY and GROQ_API_KEY from:
#       a. apikeyliveclass JSON secret, when provided.
#       b. Direct environment variables.
#    Direct environment variables take precedence over JSON secret values.
#
# 6. ModelLoader selects EMBEDDING_PROVIDER and LLM_PROVIDER from environment
#    variables. If they are not set, provider defaults are inferred from
#    config.yaml.
#
# 7. ModelLoader validates the API key required by the selected LLM provider.
#
# 8. data_ingestion.py uses load_embeddings() to initialize the configured
#    embedding model.
#
# 9. The embedding model converts document chunks into vector representations.
#
# 10. FAISS stores the generated vectors along with their document chunks.
#
# 11. retrieval.py uses load_llm() to initialize the configured chat model.
#
# 12. The chat model supports question rewriting and answer generation
#     within the RAG pipeline.
#
# 13. Guardrails components can reuse the configured LLM where appropriate.
#
# PROVIDER FLOW:
#
# Embeddings:
# Hugging Face / Google -> Vector Representations -> FAISS
#
# Chat LLM:
# Groq / Google Gemini -> Question Rewriting -> RAG Answer
#                                  |
#                                  └──> Guardrails (where applicable)
#
#
# FLOWCHART:
#
#             Application Startup
#                     |
#                     ▼
#              Check APP_ENV
#                     |
#          ┌──────────┴──────────┐
#          ▼                     ▼
#     Development             Production
#          |                     |
#          ▼                     ▼
#      Load .env          ECS Environment /
#     override=False      JSON Secret
#          |                     |
#          └──────────┬──────────┘
#                     ▼
#                load_config()
#                     |
#                     ▼
#                 config.yaml
#                     |
#                     ▼
#                ApiKeyManager
#                     |
#             ┌───────┴────────┐
#             ▼                ▼
#        GOOGLE_API_KEY    GROQ_API_KEY
#             |                |
#             └───────┬────────┘
#                     ▼
#                 ModelLoader
#                     |
#             ┌───────┴────────┐
#             ▼                ▼
#      load_embeddings()    load_llm()
#             |                |
#       ┌─────┴─────┐    ┌─────┴─────┐
#       ▼           ▼    ▼           ▼
#  Hugging Face  Google Groq    Google Gemini
#       |       Embeddings |         |
#       |           |      |         |
#       └─────┬─────┘      └────┬────┘
#             ▼                ▼
#         Embeddings           LLM
#             |                |
#             ▼                ▼
#      Document Chunks    RAG Pipeline
#             |                |
#             ▼                ▼
#           FAISS        RAG Answer
#                              |
#                              ▼
#                    Guardrails (where
#                       applicable)
#
# =============================================================================