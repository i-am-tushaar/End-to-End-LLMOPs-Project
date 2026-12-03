"""
MODULE: test_config_loader.py

PURPOSE:
Verifies the behaviour of the corresponding application component in isolation.

FUNCTION / FIXTURE DEFINITIONS:
- test_load_config_success(): Test loading a valid YAML configuration.
- test_load_config_missing_file(): Test handling of a missing configuration file.
- test_load_config_empty_file(): Test loading an empty YAML configuration.
- test_load_config_invalid_yaml(): Test handling of invalid YAML syntax.
- test_load_config_relative_path(): Test loading configuration using a relative path.

NOTES:
- This documentation describes the existing tests; it does not change their assertions or expected behaviour.
- Fixtures, mocks and parametrized cases are described by their names and implementation below.
"""
import pytest
import yaml

from multi_doc_chat.utils.config_loader import load_config


# Test 1: Load valid configuration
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


# Test 2: Missing configuration file
# Objective: Verify that load_config() raises FileNotFoundError
# when the requested configuration file does not exist.
def test_load_config_missing_file(tmp_path):
    """Test handling of a missing configuration file."""

    # Step 1: Define a path to a nonexistent file.
    config_file = tmp_path / "missing.yaml"

    # Step 2: Verify that the expected exception is raised.
    with pytest.raises(
        FileNotFoundError,
        match="Config file not found",
    ):
        load_config(str(config_file))


# Test 3: Empty configuration file
# Objective: Verify that an empty YAML file returns an empty dictionary.
def test_load_config_empty_file(tmp_path):
    """Test loading an empty YAML configuration."""

    # Step 1: Create a temporary YAML file.
    config_file = tmp_path / "empty.yaml"

    # Step 2: Write empty content to the file.
    config_file.write_text("", encoding="utf-8")

    # Step 3: Load the empty configuration file.
    result = load_config(str(config_file))

    # Step 4: Verify that the result is an empty dictionary.
    assert result == {}


# Test 4: Invalid YAML syntax
# Objective: Verify that invalid YAML syntax raises yaml.YAMLError.
def test_load_config_invalid_yaml(tmp_path):
    """Test handling of invalid YAML syntax."""

    # Step 1: Create a temporary YAML file.
    config_file = tmp_path / "invalid.yaml"

    # Step 2: Write deliberately invalid YAML syntax.
    config_file.write_text(
        "key: [unclosed",
        encoding="utf-8",
    )

    # Step 3: Verify that loading the file raises a YAML error.
    with pytest.raises(yaml.YAMLError):
        load_config(str(config_file))


# Test 5: Relative configuration path
# Objective: Verify that a relative configuration path is resolved
# from the project root.
def test_load_config_relative_path(tmp_path, monkeypatch):
    """Test loading configuration using a relative path."""

    # Step 1: Import the config_loader module.
    import multi_doc_chat.utils.config_loader as config_module

    # Step 2: Create a temporary configuration file.
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        "app_name: test_app",
        encoding="utf-8",
    )

    # Step 3: Temporarily treat tmp_path as the project root.
    monkeypatch.setattr(
        config_module,
        "_project_root",
        lambda: tmp_path,
    )

    # Step 4: Load the file using only its relative path.
    result = load_config("config.yaml")

    # Step 5: Verify the loaded configuration.
    assert result == {"app_name": "test_app"}


#==============================================================================
# WORKFLOW
# Arrange test inputs and dependencies -> call the component under test -> inspect returned value or side effect -> assert expected behaviour.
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
