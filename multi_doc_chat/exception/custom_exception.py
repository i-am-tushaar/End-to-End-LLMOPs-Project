
"""
Module: custom_exception.py

Purpose:
    Provides application-specific exceptions with source location and
    traceback information.

Workflow:
    DocumentPortalException -> Extract exception details
    -> Identify source location -> Format traceback -> Raise enriched error.

Important Notes:
    - Supports exception objects, sys.exc_info(), and sys modules.
    - Preserves compatibility with existing DocumentPortalException calls.
    - Use 'raise ... from e' to preserve exception chaining.
    - Missing traceback information is handled safely.
"""

import sys
import traceback


class DocumentPortalException(Exception):
    """Application exception enriched with debugging information."""

    def __init__(self, error_message: str, error_details=None):
        self.error_message = str(error_message)
        exc_type, exc_value, exc_tb = self._get_exc_info(error_details)

        # Identify the innermost traceback frame.
        current_tb = exc_tb
        while current_tb and current_tb.tb_next:
            current_tb = current_tb.tb_next

        self.file_name = (
            current_tb.tb_frame.f_code.co_filename if current_tb else "<unknown>"
        )
        self.lineno = current_tb.tb_lineno if current_tb else -1

        self.traceback_str = (
            "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            if exc_type else ""
        )

        super().__init__(self.error_message)

    @staticmethod
    def _get_exc_info(error_details=None):
        """Extract exception type, value, and traceback."""
        if isinstance(error_details, BaseException):
            return type(error_details), error_details, error_details.__traceback__

        if callable(getattr(error_details, "exc_info", None)):
            return error_details.exc_info()

        return sys.exc_info()

    def __str__(self) -> str:
        """Return the error message with source location and traceback."""
        message = (
            f"Error in [{self.file_name}] at line [{self.lineno}] "
            f"| Message: {self.error_message}"
        )
        return f"{message}\nTraceback:\n{self.traceback_str}" if self.traceback_str else message

    def __repr__(self) -> str:
        """Return a concise developer-friendly representation."""
        return (
            f"DocumentPortalException(file={self.file_name!r}, "
            f"line={self.lineno}, message={self.error_message!r})"
        )


# WORKFLOW:
#
# 1. An application component encounters an exception.
# 2. It raises DocumentPortalException with a meaningful message.
# 3. _get_exc_info() extracts the original exception details.
# 4. The innermost traceback frame provides filename and line number.
# 5. traceback.format_exception() formats the original traceback.
# 6. __str__() returns a readable error message.
# 7. __repr__() returns a concise developer representation.
# 8. The enriched exception reaches the application error handler.
#
# FLOWCHART:
#
#       Application Component
#                |
#                v
#          Original Error
#                |
#                v
#      DocumentPortalException
#                |
#                v
#          _get_exc_info()
#                |
#                v
#       Extract Traceback Details
#                |
#                v
#       Filename + Line Number
#                |
#                v
#        Format Traceback
#                |
#                v
#       Enriched Exception
#                |
#                v
#         Logger / Handler
#
