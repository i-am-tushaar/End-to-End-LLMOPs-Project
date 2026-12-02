"""
Module: custom_exception.py

Purpose:
    Defines a custom application exception that enriches an error with
    debugging information, including the source filename, line number,
    and formatted traceback.

Responsibilities:
    1. Define DocumentPortalException as the application's custom exception.
    2. Accept an error message and optional original exception details.
    3. Extract exception type, value, and traceback information.
    4. Identify the final traceback frame to report the location where
       the error occurred.
    5. Store a formatted traceback for debugging and logging.
    6. Provide readable string and developer-friendly representation
       formats.

Main Components:

    DocumentPortalException:
        Custom exception class that stores the supplied error message,
        source filename, line number, and formatted traceback.

    DocumentPortalException._get_exc_info(error_details):
        Static method that extracts exception information from an
        exception object, a module exposing exc_info(), or the currently
        handled exception.

    DocumentPortalException.__str__():
        Returns the error message with source location and traceback
        when traceback information is available.

    DocumentPortalException.__repr__():
        Returns a concise developer-oriented representation.

Dependencies:
    - sys: Retrieves the currently handled exception information.
    - traceback: Formats exception details into a readable traceback.
    - typing.Optional: Documents the optional error_details argument.
    - built-in Exception and BaseException: Provide exception behavior
      and exception object type checking.

Pipeline Position:
    This module is a shared error-handling utility used across the
    application. When a component such as document ingestion, retrieval,
    model loading, evaluation, or an API operation fails, the original
    exception can be wrapped in DocumentPortalException. The enriched
    exception can then be logged or returned to the appropriate
    application-level error handler.

Important Notes:
    - Passing an exception object preserves that exception's traceback.
    - Passing a module with an exc_info() method, such as sys, uses that
      method to retrieve exception details.
    - Passing None uses sys.exc_info(), which is useful inside an
      active except block.
    - If no traceback is available, the filename is "<unknown>", the
      line number is -1, and the traceback string is empty.
    - The class reports the last frame in the traceback chain.
    - Use exception chaining with "raise ... from e" when wrapping an
      original exception so Python also retains the causal relationship.
"""

import sys
import traceback
from typing import Optional


class DocumentPortalException(Exception):
    """Custom exception that adds file, line, and traceback details."""

    def __init__(self, error_message, error_details: Optional[object] = None):
        """Initialize the custom exception with message and source details."""
        self.error_message = str(error_message)

        # Get information about the original exception.
        exc_type, exc_value, exc_tb = self._get_exc_info(error_details)

        # Move to the last traceback frame where the actual error occurred.
        while exc_tb and exc_tb.tb_next:
            exc_tb = exc_tb.tb_next

        self.file_name = exc_tb.tb_frame.f_code.co_filename if exc_tb else "<unknown>"
        self.lineno = exc_tb.tb_lineno if exc_tb else -1

        # Store full traceback for debugging and logging.
        self.traceback_str = (
            "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            if exc_tb else ""
        )

        super().__init__(str(self))

    @staticmethod
    def _get_exc_info(error_details):
        """
        Return exception type, value, and traceback.

        Supports an exception object, a module exposing exc_info(),
        or None to use the currently handled exception.
        """
        if isinstance(error_details, BaseException):
            return type(error_details), error_details, error_details.__traceback__

        if hasattr(error_details, "exc_info"):
            return error_details.exc_info()

        return sys.exc_info()

    def __str__(self):
        """Return the message with source location and available traceback."""
        message = (
            f"Error in [{self.file_name}] at line [{self.lineno}] "
            f"| Message: {self.error_message}"
        )

        return (
            f"{message}\nTraceback:\n{self.traceback_str}"
            if self.traceback_str else message
        )

    def __repr__(self):
        """Return a concise developer-friendly representation."""
        return (
            f"DocumentPortalException(file={self.file_name!r}, "
            f"line={self.lineno}, message={self.error_message!r})"
        )


if __name__ == "__main__":
    # Quick manual test: wrap a normal Python error.
    try:
        1 / 0
    except Exception as e:
        raise DocumentPortalException("Division failed", e) from e


# =============================================================================
# CUSTOM EXCEPTION - PURPOSE, WORKFLOW & FLOWCHART
# =============================================================================
#
# Purpose:
# Adds useful debugging details to application errors so that developers
# can identify where an error occurred and inspect its original traceback.
#
# WORKFLOW DESCRIPTION:
#
# 1. An application component encounters an error, such as a document
#    loading, retrieval, model initialization, or API processing failure.
#
# 2. The component catches the original exception.
#
# 3. It raises DocumentPortalException with a meaningful error message
#    and, when available, the original exception object.
#
# 4. The constructor stores the supplied message and calls _get_exc_info()
#    to retrieve the exception type, value, and traceback.
#
# 5. _get_exc_info() checks the supplied details:
#       a. If they are an exception object, it reads its type, value,
#          and __traceback__.
#       b. If they expose an exc_info() method, it calls that method.
#       c. Otherwise, it uses sys.exc_info() for the active exception.
#
# 6. The constructor walks to the last traceback frame and extracts the
#    source filename and line number. If no traceback exists, it uses
#    "<unknown>" and -1.
#
# 7. traceback.format_exception() creates a formatted traceback string
#    when a traceback is available.
#
# 8. __str__() provides a readable error message with source location
#    and traceback. __repr__() provides a concise developer representation.
#
# 9. The application can send the enriched exception to its logger or
#    application-level error handler for debugging and diagnosis.
#
# FLOWCHART:
#
#              Application Component
#                       |
#                       ▼
#                 Original Error
#                       |
#                       ▼
#             Catch Original Exception
#                       |
#                       ▼
#           DocumentPortalException(...)
#                       |
#                       ▼
#                 _get_exc_info()
#                       |
#          ┌────────────┼────────────┐
#          ▼            ▼            ▼
#      Exception     Object with   sys.exc_info()
#       object       exc_info()
#          └────────────┼────────────┘
#                       |
#                       ▼
#             Extract Traceback Frame
#                       |
#                       ▼
#             Filename + Line Number
#                       |
#                       ▼
#              Format Traceback Text
#                       |
#                       ▼
#             Enriched Custom Exception
#                       |
#                       ▼
#              Logger / Error Handler
#
# Example:
#
#   try:
#       load_documents(...)
#   except Exception as e:
#       raise DocumentPortalException("Failed to load documents", e) from e
#
# =============================================================================
