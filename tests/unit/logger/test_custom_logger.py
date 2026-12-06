
"""
MODULE: test_custom_logger.py

PURPOSE:
    Test CustomLogger initialization, handler configuration,
    structlog processors and named logger creation.

FUNCTION / FIXTURE DEFINITIONS:
    1. _isolated_root_logger(): Isolates root logging handlers for each test.
    2. test_custom_logger_initialization(): Checks directory and log file creation.
    3. test_configure_sets_handlers_and_info_level(): Checks handler registration and log level.
    4. test_configure_reuses_existing_handlers(): Checks duplicate handler prevention.
    5. test_get_logger_returns_structured_logger(): Checks logger creation.
    6. test_get_logger_uses_default_name(): Checks default module name.
    7. test_configure_includes_json_renderer(): Checks JSON rendering processor.
    8. test_configure_includes_event_renamer(): Checks event renaming processor.
    9. test_configure_includes_timestamp_processor(): Checks timestamp processor.
    10. test_configure_includes_log_level_processor(): Checks log-level processor.
    11. test_get_logger_extracts_basename(): Checks path normalization.

NOTES:
    - Root logger handlers are isolated to prevent test interference.
    - structlog configuration is mocked where appropriate.
    - No external API or model is required.
"""

import logging
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import structlog

import multi_doc_chat.logger.custom_logger as logger_module
from multi_doc_chat.logger.custom_logger import CustomLogger


@pytest.fixture
def _isolated_root_logger(monkeypatch):
    """Isolate root logger handlers without interfering with pytest handlers."""

    # 1. Get the root logger.
    root_logger = logging.getLogger()

    # 2. Replace existing handlers for test isolation.
    monkeypatch.setattr(root_logger, "handlers", [])

    # 3. Yield the root logger to the test.
    yield root_logger

    # 4. Remove and close only handlers created by CustomLogger.
    for handler in root_logger.handlers[:]:
        if getattr(handler, "_llmops_console", False) or getattr(handler, "_llmops_file", False):
            root_logger.removeHandler(handler)
            handler.close()

# Test 1: Initialize the custom logger
# Objective: Verify logs directory and timestamped file creation.
def test_custom_logger_initialization(_isolated_root_logger, monkeypatch, tmp_path):
    """Verify initialization creates the log directory and file."""

    # 1. Prevent changes to global structlog configuration.
    monkeypatch.setattr(structlog, "configure", MagicMock())

    # 2. Provide an absolute temporary log directory.
    log_dir = tmp_path / "logs"

    # 3. Initialize CustomLogger.
    logger = CustomLogger(log_dir=str(log_dir))

    # 4. Verify the directory and log file.
    assert log_dir.exists()
    assert Path(logger.log_file_path).exists()
    assert logger.log_file_path.endswith(".log")


# Test 2: Configure logging handlers
# Objective: Verify INFO level and console/file handler registration.
def test_configure_sets_handlers_and_info_level(_isolated_root_logger, monkeypatch, tmp_path):
    """Verify root logger level and handler configuration."""

    # 1. Create a logger instance without running initialization.
    logger = CustomLogger.__new__(CustomLogger)
    logger.log_file_path = str(tmp_path / "test.log")

    # 2. Mock structlog configuration.
    configure_mock = MagicMock()
    monkeypatch.setattr(structlog, "configure", configure_mock)

    # 3. Execute logger configuration.
    logger._configure()

    # 4. Verify root logger level.
    assert _isolated_root_logger.level == logging.INFO

    # 5. Filter only application-created handlers.
    handlers = _isolated_root_logger.handlers
    app_handlers = [h for h in handlers if getattr(h, "_llmops_console", False) or getattr(h, "_llmops_file", False)]

    # 6. Verify one console and one file handler.
    assert len(app_handlers) == 2
    assert sum(getattr(h, "_llmops_console", False) for h in app_handlers) == 1
    assert sum(getattr(h, "_llmops_file", False) for h in app_handlers) == 1

    # 7. Verify structlog configuration.
    configure_mock.assert_called_once()

# Test 3: Reuse existing handlers
# Objective: Verify repeated configuration does not add duplicate handlers.
def test_configure_reuses_existing_handlers(_isolated_root_logger, monkeypatch, tmp_path):
    """Verify existing application handlers are reused."""

    # 1. Create an existing console handler.
    console_handler = logging.StreamHandler()
    console_handler._llmops_console = True

    # 2. Create an existing file handler.
    existing_log = tmp_path / "existing.log"
    file_handler = logging.FileHandler(existing_log, encoding="utf-8")
    file_handler._llmops_file = True

    # 3. Register both handlers.
    _isolated_root_logger.addHandler(console_handler)
    _isolated_root_logger.addHandler(file_handler)

    # 4. Create a logger instance.
    logger = CustomLogger.__new__(CustomLogger)
    logger.log_file_path = str(tmp_path / "new.log")

    # 5. Mock structlog and configure the logger.
    monkeypatch.setattr(structlog, "configure", MagicMock())
    logger._configure()

    # 6. Filter application-created handlers.
    app_handlers = [h for h in _isolated_root_logger.handlers if getattr(h, "_llmops_console", False) or getattr(h, "_llmops_file", False)]

    # 7. Verify existing handlers were reused.
    assert len(app_handlers) == 2
    assert logger.log_file_path == file_handler.baseFilename

# Test 4: Return a structured logger
# Objective: Verify get_logger() calls structlog with the normalized name.
def test_get_logger_returns_structured_logger(monkeypatch):
    """Verify get_logger() returns the structlog logger."""

    # 1. Create an instance without running initialization.
    logger = CustomLogger.__new__(CustomLogger)

    # 2. Mock structlog.get_logger().
    get_logger_mock = MagicMock(return_value="mock_logger")
    monkeypatch.setattr(logger_module.structlog, "get_logger", get_logger_mock)

    # 3. Request a logger using a Python filename.
    result = logger.get_logger("my_module.py")

    # 4. Verify the returned logger and normalized name.
    assert result == "mock_logger"
    get_logger_mock.assert_called_once_with("my_module")


# Test 5: Use the default logger name
# Objective: Verify the default name comes from the module filename.
def test_get_logger_uses_default_name(monkeypatch):
    """Verify the default logger name uses the module basename."""

    # 1. Create an instance without initialization.
    logger = CustomLogger.__new__(CustomLogger)

    # 2. Mock the structlog logger factory.
    get_logger_mock = MagicMock(return_value="mock_logger")
    monkeypatch.setattr(logger_module.structlog, "get_logger", get_logger_mock)

    # 3. Set a known module filename.
    monkeypatch.setattr(logger_module, "__file__", "/app/custom_logger.py")

    # 4. Request the default logger.
    result = logger.get_logger()

    # 5. Verify the extension is removed.
    assert result == "mock_logger"
    get_logger_mock.assert_called_once_with("custom_logger")


# Test 6: Configure JSON rendering
# Objective: Verify JSONRenderer is included in the processor list.
def test_configure_includes_json_renderer(_isolated_root_logger, monkeypatch, tmp_path):
    """Verify JSONRenderer is configured."""

    # 1. Create a logger instance.
    logger = CustomLogger.__new__(CustomLogger)
    logger.log_file_path = str(tmp_path / "test.log")

    # 2. Capture structlog configuration.
    captured_config = {}
    monkeypatch.setattr(structlog, "configure", lambda **kwargs: captured_config.update(kwargs))

    # 3. Execute configuration.
    logger._configure()

    # 4. Verify JSONRenderer is present.
    processors = captured_config["processors"]
    assert any(isinstance(p, structlog.processors.JSONRenderer) for p in processors)


# Test 7: Configure event renaming
# Objective: Verify EventRenamer is included.
def test_configure_includes_event_renamer(_isolated_root_logger, monkeypatch, tmp_path):
    """Verify EventRenamer is configured."""

    # 1. Create a logger instance.
    logger = CustomLogger.__new__(CustomLogger)
    logger.log_file_path = str(tmp_path / "test.log")

    # 2. Capture structlog configuration.
    captured_config = {}
    monkeypatch.setattr(structlog, "configure", lambda **kwargs: captured_config.update(kwargs))

    # 3. Execute configuration.
    logger._configure()

    # 4. Verify EventRenamer is present.
    processors = captured_config["processors"]
    assert any(isinstance(p, structlog.processors.EventRenamer) for p in processors)


# Test 8: Configure timestamp generation
# Objective: Verify TimeStamper is included.
def test_configure_includes_timestamp_processor(_isolated_root_logger, monkeypatch, tmp_path):
    """Verify TimeStamper is configured."""

    # 1. Create a logger instance.
    logger = CustomLogger.__new__(CustomLogger)
    logger.log_file_path = str(tmp_path / "test.log")

    # 2. Capture structlog configuration.
    captured_config = {}
    monkeypatch.setattr(structlog, "configure", lambda **kwargs: captured_config.update(kwargs))

    # 3. Execute configuration.
    logger._configure()

    # 4. Verify TimeStamper is present.
    processors = captured_config["processors"]
    assert any(isinstance(p, structlog.processors.TimeStamper) for p in processors)


# Test 9: Configure log-level processing
# Objective: Verify add_log_level is included.
def test_configure_includes_log_level_processor(_isolated_root_logger, monkeypatch, tmp_path):
    """Verify the log-level processor is configured."""

    # 1. Create a logger instance.
    logger = CustomLogger.__new__(CustomLogger)
    logger.log_file_path = str(tmp_path / "test.log")

    # 2. Capture structlog configuration.
    captured_config = {}
    monkeypatch.setattr(structlog, "configure", lambda **kwargs: captured_config.update(kwargs))

    # 3. Execute configuration.
    logger._configure()

    # 4. Verify add_log_level is present.
    processors = captured_config["processors"]
    assert structlog.processors.add_log_level in processors


# Test 10: Extract filename from a full path
# Objective: Verify get_logger() uses only the filename without extension.
def test_get_logger_extracts_basename(monkeypatch):
    """Verify Windows paths are normalized to a logger name."""

    # 1. Create an instance without initialization.
    logger = CustomLogger.__new__(CustomLogger)

    # 2. Mock structlog.get_logger().
    get_logger_mock = MagicMock(return_value="mock_logger")
    monkeypatch.setattr(logger_module.structlog, "get_logger", get_logger_mock)

    # 3. Pass a Windows-style file path.
    result = logger.get_logger(r"F:\app\modules\data_ingestion.py")

    # 4. Verify only the filename stem is passed.
    assert result == "mock_logger"
    get_logger_mock.assert_called_once_with("data_ingestion")


# ==============================================================================
# WORKFLOW
#
# 1. Isolate root logger handlers.
# 2. Arrange temporary paths and mocked structlog configuration.
# 3. Execute CustomLogger methods.
# 4. Inspect handlers, processors, filenames and logger names.
# 5. Assert expected behavior and close test handlers.
#
# FLOWCHART
#
# Test Setup
#     |
#     v
# Isolate Root Logger
#     |
#     v
# Execute CustomLogger
#     |
#     v
# Inspect Handlers / Processors
#     |
#     v
# Verify Logger Output Configuration
#     |
#     v
# Test Passed or Failed
# ==============================================================================
