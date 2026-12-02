"""
Module: custom_logger.py

Purpose:
    Configures centralized structured JSON logging for the application.
    Log records are written to both the console and a timestamped log file
    stored in the project's logs directory.

Responsibilities:
    1. Create the project logs directory when a CustomLogger is initialized.
    2. Generate a timestamped log file for the logger instance.
    3. Configure standard Python logging with console and file handlers.
    4. Configure structlog to add timestamps and log levels and render
       structured log records as JSON.
    5. Provide named structured loggers for application modules.
    6. Expose GLOBAL_LOGGER for reuse across the project.

Main Components:

    CustomLogger:
        Configures the logging output destinations and structlog
        processors. Each instance creates a timestamped log file.

    CustomLogger._configure():
        Sets up console and file handlers and configures structlog
        processors for ISO timestamps, log levels, event names, and
        JSON rendering.

    CustomLogger.get_logger(name=None):
        Returns a structlog logger. If no name is supplied, it uses
        this module's filename. Windows and Linux path separators are
        handled when deriving the logger name.

    GLOBAL_LOGGER:
        A module-level logger instance intended for use by other
        application modules.

Dependencies:
    - logging: Creates console and file handlers.
    - os: Extracts the logger name from a path.
    - datetime.datetime: Generates timestamped log filenames.
    - pathlib.Path: Creates the logs directory.
    - structlog: Adds structured fields and renders JSON log messages.

Pipeline Position:
    This is a shared infrastructure utility used throughout the application.
    Modules obtain a logger and record events such as document loading,
    retrieval, model initialization, evaluation, guardrail checks, and
    application errors. The configured handlers write those records to
    the console and the timestamped log file.

Important Notes:
    - GLOBAL_LOGGER is initialized when this module is imported.
    - Initializing CustomLogger creates the configured logs directory.
    - The current project root is explicitly set to
      F:\\AI Projects\\End-to-End-LLMOPs-Project.
    - The log filename uses the current date and time.
    - structlog renders each event as JSON before the standard logging
      handlers write the message to their destinations.
    - logging.basicConfig() may not reconfigure logging if handlers have
      already been configured by the running process.
"""

import logging
import os
from datetime import datetime

import structlog


class CustomLogger:
    """Configure and provide a structured JSON logger."""

    def __init__(self, log_dir: str = "logs"):
        """Create the project logs directory and a timestamped log file."""
        from pathlib import Path

        # Project root: End-to-End-LLMOPs-Project
        project_root = Path(r"F:\AI Projects\End-to-End-LLMOPs-Project")

        # Always store logs in the project root/logs directory.
        logs_dir = project_root / log_dir
        logs_dir.mkdir(parents=True, exist_ok=True)

        # Create a timestamped log file.
        log_file = f"{datetime.now().strftime('%m_%d_%Y_%H_%M_%S')}.log"
        self.log_file_path = str(logs_dir / log_file)

        self._configure()

    def _configure(self) -> None:
        """Configure console/file handlers and JSON log formatting."""
        # structlog creates the JSON message; logging writes it to outputs.
        formatter = logging.Formatter("%(message)s")

        file_handler = logging.FileHandler(self.log_file_path)
        file_handler.setFormatter(formatter)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        logging.basicConfig(
            level=logging.INFO,
            handlers=[console_handler, file_handler],
        )

        # Add common fields and render every log record as JSON.
        structlog.configure(
            processors=[
                structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
                structlog.processors.add_log_level,
                structlog.processors.EventRenamer(to="event"),
                structlog.processors.JSONRenderer(),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )

    def get_logger(self, name: str = None):
        """
        Return a structured logger using the supplied name or this module's filename.

        Supports both Windows and Linux path separators.
        """
        if name is None:
            name = __file__

        name = os.path.basename(name.replace("\\", "/"))
        return structlog.get_logger(name)


# Global logger instance used across the project.
GLOBAL_LOGGER = CustomLogger().get_logger(__name__)


if __name__ == "__main__":
    # Quick manual test.
    logger = CustomLogger().get_logger(__file__)
    logger.info(
        "data_ingestion_started",
        file_name="essay.txt",
        chunk_size=200,
    )


# =============================================================================
# CUSTOM LOGGER - PURPOSE, WORKFLOW & FLOWCHART
# =============================================================================
#
# Purpose:
# Provides centralized structured JSON logging for debugging, monitoring,
# and error tracking. Log records are written to the console and a
# timestamped log file.
#
# WORKFLOW DESCRIPTION:
#
# 1. An application module imports GLOBAL_LOGGER or creates a CustomLogger.
#
# 2. When CustomLogger is initialized, it identifies the configured project
#    root and creates the logs directory if it does not already exist.
#
# 3. A timestamped .log filename is generated and its full path is stored
#    in self.log_file_path.
#
# 4. _configure() creates two logging handlers:
#       a. StreamHandler for console output.
#       b. FileHandler for the timestamped log file.
#
# 5. structlog is configured with processors that:
#       a. Add an ISO-format UTC timestamp.
#       b. Add the log level.
#       c. Rename the event field to "event".
#       d. Render the structured record as JSON.
#
# 6. get_logger() returns a named structlog logger for the calling module.
#
# 7. The module-level GLOBAL_LOGGER is created for reuse across the project.
#
# 8. Application modules call logger.info(), logger.warning(), or
#    logger.error() with an event name and optional structured fields.
#
# 9. structlog processes the event and renders it as a JSON log message.
#
# 10. The configured logging handlers write the JSON message to both the
#     console and the timestamped log file.
#
# FLOWCHART:
#
#                Application Module
#                        |
#                        ▼
#                  GLOBAL_LOGGER
#                        |
#                        ▼
#              logger.info / warning /
#                    error()
#                        |
#                        ▼
#                    structlog
#                        |
#                        ▼
#                 Log Processors
#                        |
#          ┌─────────────┼─────────────┐
#          ▼             ▼             ▼
#      Timestamp      Log Level     Event Name
#          |             |             |
#          └─────────────┼─────────────┘
#                        |
#                        ▼
#                   JSONRenderer
#                        |
#                        ▼
#                    JSON Log
#                        |
#                 ┌──────┴──────┐
#                 ▼             ▼
#              Console     Timestamped
#                           logs/*.log
#
# Example:
# logger.info("documents_loaded", count=10)
#
# Example JSON output:
# {"count": 10, "timestamp": "...", "level": "info",
#  "event": "documents_loaded"}
#
# =============================================================================
