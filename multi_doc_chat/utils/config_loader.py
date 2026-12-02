"""
Module: config_loader.py

Purpose:
    Loads the project's YAML configuration file and returns its contents
    as a Python dictionary. It provides a consistent way for application
    modules to locate configuration, whether the path is supplied directly,
    through an environment variable, or through the project's default path.

Workflow:
    load_config(config_path)
        -> _resolve_path(config_path)
        -> Check whether the resolved file exists
        -> Open the YAML file
        -> Parse it using yaml.safe_load()
        -> Return the configuration dictionary

Main Functions:

    _project_root():
        Determines the project root directory from this module's location.
        This allows the default configuration path to be independent of
        the terminal's current working directory.

    _resolve_path(config_path):
        Resolves the configuration file path using this priority:
            1. Explicit path passed to load_config().
            2. CONFIG_PATH environment variable.
            3. Default path: <project_root>/config/config.yaml.
        Relative paths are resolved from the project root.

    load_config(config_path=None):
        Loads the resolved YAML file and returns its contents as a
        dictionary. Raises FileNotFoundError if the file does not exist.
        Returns an empty dictionary if the YAML file is empty or contains
        a YAML null value.

Dependencies:
    - os: Reads the CONFIG_PATH environment variable.
    - pathlib.Path: Resolves and validates filesystem paths.
    - PyYAML (yaml): Parses YAML configuration files.

Pipeline Position:
    This is a shared configuration utility. ModelLoader uses it to read
    embedding and LLM provider settings. Other modules can use it to access
    project configuration without duplicating file-path and YAML-loading
    logic.

Important Notes:
    - An explicitly supplied config_path has the highest priority.
    - CONFIG_PATH is used when no explicit path is supplied.
    - The default path is config/config.yaml under the project root.
    - Relative paths are resolved from the project root, not the current
      working directory.
    - yaml.safe_load() is used to parse the YAML file safely.
    - A missing file raises FileNotFoundError.
    - An empty YAML file returns an empty dictionary.
"""

import os
from pathlib import Path

import yaml


def _project_root() -> Path:
    """Return the project root directory."""
    # utils/config_loader.py -> project root
    return Path(__file__).resolve().parents[1]


def _resolve_path(config_path: str | None) -> Path:
    """
    Resolve the config path using the explicit, environment, or default path.

    Priority:
        1. Path passed to load_config().
        2. CONFIG_PATH environment variable.
        3. <project_root>/config/config.yaml.
    """
    path = Path(
        config_path
        or os.getenv("CONFIG_PATH")
        or _project_root() / "config" / "config.yaml"
    )

    # Resolve relative paths from the project root.
    if not path.is_absolute():
        path = _project_root() / path

    return path


def load_config(config_path: str | None = None) -> dict:
    """Load the YAML configuration file and return its contents as a dictionary."""
    path = _resolve_path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


if __name__ == "__main__":
    # Quick manual test.
    print(load_config())


# =============================================================================
# CONFIG LOADER - PURPOSE, WORKFLOW & FLOWCHART
# =============================================================================
#
# Purpose:
# Finds and loads config.yaml so application modules can access project
# settings through a consistent configuration-loading function.
#
# WORKFLOW DESCRIPTION:
#
# 1. A module calls load_config(), optionally providing a custom config path.
#
# 2. load_config() calls _resolve_path() to determine which configuration
#    file should be loaded.
#
# 3. _resolve_path() checks the following sources in priority order:
#       a. Explicit config_path argument.
#       b. CONFIG_PATH environment variable.
#       c. Default path: config/config.yaml under the project root.
#
# 4. If the selected path is relative, it is resolved from the project root.
#
# 5. load_config() checks whether the resolved configuration file exists.
#
# 6. If the file does not exist, FileNotFoundError is raised with the
#    resolved file path.
#
# 7. If the file exists, it is opened using UTF-8 encoding.
#
# 8. yaml.safe_load() parses the YAML content into Python data structures.
#
# 9. The parsed configuration is returned as a dictionary. An empty YAML
#    file or YAML null value results in an empty dictionary.
#
# 10. ModelLoader and other application modules use the returned dictionary
#     to access their required configuration settings.
#
# FLOWCHART:
#
#              Application Module
#                      |
#                      ▼
#                 load_config()
#                      |
#                      ▼
#               _resolve_path()
#                      |
#             ┌────────┼─────────┐
#             ▼        ▼         ▼
#        Explicit   CONFIG_PATH  Default
#        Argument   Environment  config.yaml
#             |        |         |
#             └────────┼─────────┘
#                      |
#                      ▼
#              Resolve Full Path
#                      |
#                      ▼
#               Check File Exists
#                      |
#               ┌──────┴──────┐
#               ▼             ▼
#             Exists       Not Found
#               |             |
#               ▼             ▼
#          Open YAML     Raise FileNotFoundError
#               |
#               ▼
#          yaml.safe_load()
#               |
#               ▼
#       Python Configuration Dict
#               |
#               ▼
#       ModelLoader / Other Modules
#
# =============================================================================
