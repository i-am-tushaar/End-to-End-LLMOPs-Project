
"""
MODULE: test_config_loader.py

PURPOSE:
Verifies the behaviour of the configuration loader in isolation.

FUNCTION / FIXTURE DEFINITIONS:
- test_load_config_success(): Test loading a valid YAML configuration.
- test_load_config_missing_file(): Test handling of a missing configuration file.
- test_load_config_empty_or_null(): Test loading empty or null YAML content.
- test_load_config_invalid_yaml(): Test handling of invalid YAML syntax.
- test_config_path_environment_variable(): Test configuration loading through CONFIG_PATH.
- test_explicit_path_priority(): Test that an explicit path takes priority over CONFIG_PATH.

NOTES:
- Tests use temporary YAML files created by pytest's tmp_path fixture.
- Invalid YAML is wrapped in ValueError by the application code.
- Relative-path testing is excluded because the current source does not define _project_root.
- Parametrization runs the empty/null test with two different inputs.
"""

import pytest

from multi_doc_chat.utils.config_loader import load_config


# =============================================================================
# Test 1: Load valid configuration
# =============================================================================
# Objective: Verify that load_config() reads a valid YAML file
# and returns its contents as a Python dictionary.

def test_load_config_success(tmp_path):
    """Test loading a valid YAML configuration."""

    # Step 1: Create a temporary YAML configuration file.
    config_file = tmp_path / "config.yaml"

    # Step 2: Write valid YAML content into the file.
    config_file.write_text(
        "llm:\n  provider: google\n",
        encoding="utf-8",
    )

    # Step 3: Call the function being tested.
    result = load_config(str(config_file))

    # Step 4: Verify the returned dictionary matches expectations.
    assert result == {"llm": {"provider": "google"}}


# =============================================================================
# Test 2: Missing configuration file
# =============================================================================
# Objective: Verify that load_config() raises FileNotFoundError
# when the requested configuration file does not exist.

def test_load_config_missing_file(tmp_path):
    """Test handling of a missing configuration file."""

    # Step 1: Define a path to a nonexistent configuration file.
    config_file = tmp_path / "missing.yaml"

    # Step 2: Call load_config() and verify the expected exception.
    with pytest.raises(
        FileNotFoundError,
        match="Config file not found",
    ):
        load_config(str(config_file))


# =============================================================================
# Test 3: Empty or null configuration file
# =============================================================================
# Objective: Verify that empty YAML content and YAML null
# both return an empty dictionary.

@pytest.mark.parametrize("content", ["", "null"])
def test_load_config_empty_or_null(tmp_path, content):
    """Test loading empty and null YAML configurations."""

    # Step 1: Create a temporary YAML configuration file.
    config_file = tmp_path / "empty.yaml"

    # Step 2: Write the supplied empty or null content.
    config_file.write_text(content, encoding="utf-8")

    # Step 3: Load the configuration file.
    result = load_config(str(config_file))

    # Step 4: Verify that the result is an empty dictionary.
    assert result == {}


# =============================================================================
# Test 4: Invalid YAML syntax
# =============================================================================
# Objective: Verify that invalid YAML syntax is caught
# and raised as ValueError by load_config().

def test_load_config_invalid_yaml(tmp_path):
    """Test handling of invalid YAML syntax."""

    # Step 1: Create a temporary YAML configuration file.
    config_file = tmp_path / "invalid.yaml"

    # Step 2: Write deliberately invalid YAML syntax.
    config_file.write_text(
        "key: [unclosed",
        encoding="utf-8",
    )

    # Step 3: Verify that the loader raises ValueError.
    with pytest.raises(
        ValueError,
        match="Invalid YAML configuration",
    ):
        load_config(str(config_file))


# =============================================================================
# Test 5: Configuration path from environment variable
# =============================================================================
# Objective: Verify that load_config() uses CONFIG_PATH
# when no explicit configuration path is provided.

def test_config_path_environment_variable(tmp_path, monkeypatch):
    """Test loading configuration using the CONFIG_PATH environment variable."""

    # Step 1: Create a temporary YAML configuration file.
    config_file = tmp_path / "environment_config.yaml"

    # Step 2: Write valid YAML content.
    config_file.write_text(
        "app_name: test_app",
        encoding="utf-8",
    )

    # Step 3: Set CONFIG_PATH to the temporary configuration file.
    monkeypatch.setenv("CONFIG_PATH", str(config_file))

    # Step 4: Call load_config() without passing an explicit path.
    result = load_config()

    # Step 5: Verify that the environment configuration was loaded.
    assert result == {"app_name": "test_app"}


# =============================================================================
# Test 6: Explicit configuration path priority
# =============================================================================
# Objective: Verify that an explicitly supplied path takes priority
# over the CONFIG_PATH environment variable.

def test_explicit_path_priority(tmp_path, monkeypatch):
    """Test that an explicit path overrides CONFIG_PATH."""

    # Step 1: Create two different YAML configuration files.
    explicit_file = tmp_path / "explicit.yaml"
    environment_file = tmp_path / "environment.yaml"

    # Step 2: Write different content into both files.
    explicit_file.write_text(
        "source: explicit",
        encoding="utf-8",
    )
    environment_file.write_text(
        "source: environment",
        encoding="utf-8",
    )

    # Step 3: Set CONFIG_PATH to the environment configuration file.
    monkeypatch.setenv("CONFIG_PATH", str(environment_file))

    # Step 4: Call load_config() with the explicit file path.
    result = load_config(str(explicit_file))

    # Step 5: Verify that the explicit file was loaded.
    assert result == {"source": "explicit"}


# =============================================================================
# WORKFLOW
# =============================================================================
# 1. Create temporary YAML configuration files.
# 2. Write valid, empty, null, or invalid YAML content.
# 3. Configure CONFIG_PATH when environment-based loading is tested.
# 4. Call load_config() with or without an explicit path.
# 5. Verify returned dictionaries or expected exceptions.
#
# SOURCE TRACEABILITY:
# tests/unit/utils/test_config_loader.py
#       -> load_config()
#       -> multi_doc_chat/utils/config_loader.py
#       -> Resolve configuration path
#       -> Read YAML file
#       -> Parse YAML content
#       -> Return dictionary or raise exception
#
# =============================================================================
# FLOWCHART (Mermaid)
# =============================================================================
#
# flowchart TD
#     A[Create temporary YAML file] --> B[Write YAML content]
#     B --> C[Set environment path if required]
#     C --> D[Call load_config]
#     D --> E[Resolve configuration path]
#     E --> F[Read and parse YAML]
#     F --> G{Valid configuration?}
#     G -->|Yes| H[Return Python dictionary]
#     G -->|No| I[Raise expected exception]
#     H --> J[Verify assertions]
#     I --> J
#     J --> K[Test passes or fails]
#
# =============================================================================
