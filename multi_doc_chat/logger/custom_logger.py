
"""
Module: custom_logger.py

Purpose:
    Provides centralized structured JSON logging to the console and
    a timestamped file in the project logs directory.

Workflow:
    CustomLogger -> Create logs directory -> Configure handlers
    -> Configure structlog -> Expose GLOBAL_LOGGER.

Important Notes:
    - Project paths are resolved automatically.
    - Logs are stored in <project_root>/logs/.
    - Only one console and one file handler are registered.
    - Log records use UTC timestamps and JSON formatting.
    - GLOBAL_LOGGER is shared across application modules.
"""

import logging
from datetime import datetime
from pathlib import Path

import structlog


class CustomLogger:
    """Configure and provide structured JSON logging."""

    def __init__(self, log_dir: str = "logs"):
        project_root = Path(__file__).resolve().parents[2]
        logs_dir = project_root / log_dir
        logs_dir.mkdir(parents=True, exist_ok=True)

        filename = datetime.now().strftime("%Y%m%d_%H%M%S_%f.log")
        self.log_file_path = str(logs_dir / filename)

        self._configure()

    def _configure(self) -> None:
        """Configure console/file handlers and structlog processors."""
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)

        handlers = getattr(root_logger, "handlers", [])
        console_exists = any(getattr(h, "_llmops_console", False) for h in handlers)
        file_handler = next(
            (h for h in handlers if getattr(h, "_llmops_file", False)), None
        )

        if not console_exists:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(logging.Formatter("%(message)s"))
            console_handler._llmops_console = True
            root_logger.addHandler(console_handler)

        if file_handler:
            self.log_file_path = file_handler.baseFilename
        else:
            file_handler = logging.FileHandler(self.log_file_path, encoding="utf-8")
            file_handler.setFormatter(logging.Formatter("%(message)s"))
            file_handler._llmops_file = True
            root_logger.addHandler(file_handler)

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

    def get_logger(self, name: str | None = None):
        """Return a named structured logger."""
        name = name or __file__
        name = Path(name.replace("\\", "/")).stem
        return structlog.get_logger(name)


# Shared logger instance used throughout the application.
GLOBAL_LOGGER = CustomLogger().get_logger(__name__)


if __name__ == "__main__":
    logger = CustomLogger().get_logger(__name__)
    logger.info("data_ingestion_started", file_name="essay.txt", chunk_size=200)


# WORKFLOW:
#
# 1. Application imports GLOBAL_LOGGER.
# 2. CustomLogger identifies the project root.
# 3. Creates the logs directory if required.
# 4. Registers console and file handlers without duplicating them.
# 5. Configures structlog processors.
# 6. get_logger() returns a named structured logger.
# 7. Application modules log events using info(), warning(), or error().
# 8. structlog converts events into JSON.
# 9. Logging handlers write records to the console and log file.
#
# FLOWCHART:
#
#       Application Module
#               |
#               v
#          GLOBAL_LOGGER
#               |
#               v
#         logger.info()
#               |
#               v
#            structlog
#               |
#               v
#        Timestamp + Level
#               |
#               v
#          JSONRenderer
#               |
#               v
#          JSON Log Record
#               |
#          +----+----+
#          |         |
#          v         v
#       Console   logs/*.log
#
