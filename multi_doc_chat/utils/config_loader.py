
"""
Module: config_loader.py

Purpose:
    Loads config.yaml and returns configuration as a Python dictionary.

Workflow:
    load_config() -> Resolve path -> Validate file -> Parse YAML
    -> Validate dictionary -> Return configuration.

Path Priority:
    1. Explicit config_path.
    2. CONFIG_PATH environment variable.
    3. Default: multi_doc_chat/config/config.yaml.

Important Notes:
    - Relative paths are resolved from the multi_doc_chat directory.
    - yaml.safe_load() safely parses YAML.
    - Empty YAML files return an empty dictionary.
    - Missing files raise FileNotFoundError.
    - Invalid YAML structures raise ValueError.
"""

import os
from pathlib import Path

import yaml


def _config_root() -> Path:
    """Return the multi_doc_chat package directory."""
    return Path(__file__).resolve().parents[1]


def _resolve_path(config_path: str | None = None) -> Path:
    """Resolve the configuration path using the defined priority."""
    selected_path = config_path or os.getenv("CONFIG_PATH") or "config/config.yaml"
    path = Path(selected_path)

    if not path.is_absolute():
        path = _config_root() / path

    return path.resolve()


def load_config(config_path: str | None = None) -> dict:
    """Load YAML configuration and return it as a dictionary."""
    path = _resolve_path(config_path)

    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as file:
            config = yaml.safe_load(file)

        if config is None:
            return {}

        if not isinstance(config, dict):
            raise ValueError("Configuration YAML must contain a dictionary.")

        return config

    except yaml.YAMLError as error:
        raise ValueError(f"Invalid YAML configuration: {error}") from error


# WORKFLOW:
#
# 1. ModelLoader or another module calls load_config().
# 2. _resolve_path() selects the explicit, environment, or default path.
# 3. Relative paths are resolved from multi_doc_chat/.
# 4. load_config() verifies that the file exists.
# 5. yaml.safe_load() parses the YAML file.
# 6. Empty YAML returns {}.
# 7. Non-dictionary YAML raises ValueError.
# 8. The configuration dictionary is returned to the caller.
#
# FLOWCHART:
#
#       ModelLoader / Application
#                 |
#                 v
#            load_config()
#                 |
#                 v
#           _resolve_path()
#                 |
#                 v
#          Validate YAML File
#                 |
#                 v
#            safe_load()
#                 |
#          +------+------+
#          |             |
#       Valid Dict    Invalid YAML
#          |             |
#          v             v
#       Return {}     Raise Error
#       or Config
#
