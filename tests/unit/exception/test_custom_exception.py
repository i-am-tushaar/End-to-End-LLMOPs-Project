
"""
MODULE: test_custom_exception.py

PURPOSE:
    Test DocumentPortalException and its exception-detail extraction.

FUNCTION DEFINITIONS:
    1. test_custom_exception_stores_error_message(): Checks message storage.
    2. test_custom_exception_captures_file_and_line(): Checks source location.
    3. test_custom_exception_includes_traceback_for_original_exception(): Checks traceback formatting.
    4. test_custom_exception_repr(): Checks developer representation.
    5. test_custom_exception_without_traceback_uses_unknown_location(): Checks missing traceback handling.
    6. test_custom_exception_uses_current_exception(): Checks sys.exc_info() fallback.
    7. test_custom_exception_accepts_sys_module(): Checks sys module support.
    8. test_custom_exception_accepts_custom_exc_info_provider(): Checks custom exc_info() support.

NOTES:
    - Tests use real Python exceptions.
    - No external API, model or database is required.
    - Application source code is not modified.
"""

import sys

from multi_doc_chat.exception.custom_exception import DocumentPortalException


# Test 1: Store the error message
# Objective: Verify that the supplied message is stored and displayed.
def test_custom_exception_stores_error_message():
    """Verify error message storage and string representation."""

    # 1. Create a custom exception.
    error = DocumentPortalException("Failed to load documents")

    # 2. Verify the stored message.
    assert error.error_message == "Failed to load documents"

    # 3. Verify the message appears in str().
    assert "Failed to load documents" in str(error)


# Test 2: Capture filename and line number
# Objective: Verify source location from the original exception.
def test_custom_exception_captures_file_and_line():
    """Verify filename and line number extraction."""

    # 1. Raise an original exception.
    try:
        raise ValueError("Original error")
    except ValueError as original_error:

        # 2. Wrap the original exception.
        error = DocumentPortalException("Document processing failed", original_error)

    # 3. Verify the source location.
    assert error.file_name != "<unknown>"
    assert error.lineno > 0
    assert error.file_name.endswith("test_custom_exception.py")


# Test 3: Include the original traceback
# Objective: Verify traceback storage and display.
def test_custom_exception_includes_traceback_for_original_exception():
    """Verify the original traceback is preserved."""

    # 1. Raise an original exception.
    try:
        raise ValueError("Original error")
    except ValueError as original_error:

        # 2. Pass the original exception to the custom exception.
        error = DocumentPortalException("Document processing failed", original_error)

    # 3. Verify traceback details.
    assert "ValueError: Original error" in error.traceback_str
    assert "Traceback:" in str(error)


# Test 4: Generate developer-friendly representation
# Objective: Verify repr() contains debugging information.
def test_custom_exception_repr():
    """Verify the developer-friendly representation."""

    # 1. Create a custom exception without an active traceback.
    error = DocumentPortalException("Document loading failed")

    # 2. Generate its representation.
    result = repr(error)

    # 3. Verify expected information.
    assert "DocumentPortalException" in result
    assert "file=" in result
    assert "line=" in result
    assert "Document loading failed" in result


# Test 5: Handle missing traceback
# Objective: Verify safe handling when no exception is active.
def test_custom_exception_without_traceback_uses_unknown_location():
    """Verify default location and empty traceback."""

    # 1. Create an exception without an active original exception.
    error = DocumentPortalException("No active exception")

    # 2. Verify fallback values.
    assert error.file_name == "<unknown>"
    assert error.lineno == -1
    assert error.traceback_str == ""

    # 3. Verify the message remains available.
    assert "No active exception" in str(error)


# Test 6: Capture the currently handled exception
# Objective: Verify automatic sys.exc_info() fallback.
def test_custom_exception_uses_current_exception():
    """Verify the currently handled exception is captured."""

    # 1. Raise an exception and handle it.
    try:
        raise ValueError("Current error")
    except ValueError:

        # 2. Create the custom exception without error_details.
        error = DocumentPortalException("Wrapped current error")

    # 3. Verify the active exception details were captured.
    assert "ValueError: Current error" in error.traceback_str
    assert error.file_name.endswith("test_custom_exception.py")
    assert error.lineno > 0


# Test 7: Accept the sys module
# Objective: Verify error_details.exc_info() is supported.
def test_custom_exception_accepts_sys_module():
    """Verify exception extraction through the sys module."""

    # 1. Raise and handle an exception.
    try:
        raise ValueError("System exception")
    except ValueError:

        # 2. Pass sys as the error-details provider.
        error = DocumentPortalException("Wrapped system exception", sys)

    # 3. Verify exception details.
    assert "ValueError: System exception" in error.traceback_str
    assert error.file_name.endswith("test_custom_exception.py")
    assert error.lineno > 0


# Test 8: Accept a custom exc_info provider
# Objective: Verify support for objects exposing exc_info().
def test_custom_exception_accepts_custom_exc_info_provider():
    """Verify exception extraction from a custom provider."""

    # 1. Create a provider with an exc_info() method.
    class CustomErrorProvider:
        def exc_info(self):
            """Return the currently handled exception details."""
            return sys.exc_info()

    # 2. Raise and handle an exception.
    try:
        raise ValueError("Custom provider error")
    except ValueError:

        # 3. Pass the custom provider.
        error = DocumentPortalException("Wrapped custom error", CustomErrorProvider())

    # 4. Verify the extracted exception details.
    assert "ValueError: Custom provider error" in error.traceback_str
    assert error.file_name.endswith("test_custom_exception.py")
    assert error.lineno > 0


# ==============================================================================
# WORKFLOW
#
# 1. Arrange an original exception or error-details provider.
# 2. Create DocumentPortalException.
# 3. Extract exception details through _get_exc_info().
# 4. Verify message, filename, line number and traceback.
# 5. Verify __str__() and __repr__().
#
# FLOWCHART
#
# Test Input
#     |
#     v
# DocumentPortalException
#     |
#     v
# _get_exc_info()
#     |
#     v
# Extract Exception Details
#     |
#     v
# Verify Stored Attributes
#     |
#     v
# Verify String / Representation
#     |
#     v
# Test Passed or Failed
# ==============================================================================
