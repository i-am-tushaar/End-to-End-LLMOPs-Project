"""
Module: file_io.py

Purpose:
    Handles uploaded-file validation, filename sanitization, byte reading,
    and local file storage before document loading and ingestion.

Workflow:
    Uploaded File
        -> Extract Original Filename
        -> Identify File Extension
        -> Check Against SUPPORTED_EXTENSIONS
        -> Generate a Safe Unique Filename
        -> Read Uploaded File Bytes
        -> Save File in the Target Directory
        -> Return Saved File Paths to data_ingestion.py

Main Components:

    SUPPORTED_EXTENSIONS:
        Defines the file extensions accepted by this file-saving module.
        Acceptance here does not guarantee that document_ops.py can load
        the format. The current document loader supports PDF, DOCX, and TXT.

    _get_filename():
        Extracts the original filename from supported upload objects.

    _read_bytes():
        Reads the uploaded file content from supported file interfaces
        and converts memoryview content into bytes when necessary.

    _safe_filename():
        Sanitizes the original filename and adds a random suffix to
        create a unique filesystem-safe filename.

    save_uploaded_files():
        Validates file extensions, reads file content, saves accepted
        files in the target directory, and returns their saved paths.

Function Reference:

    _get_filename(uploaded_file):
        Reads the filename from .filename (FastAPI/Starlette UploadFile)
        or .name (generic file-like objects). Uses "file" as a fallback.

    _read_bytes(uploaded_file):
        Reads bytes from an UploadFile-style .file object, a generic
        .read() interface, or a .getbuffer() interface. Converts
        memoryview values to bytes before writing.

    _safe_filename(original_name, ext):
        Removes unsafe characters from the original filename, converts
        the name to lowercase, and appends a six-character UUID suffix.

    save_uploaded_files(uploaded_files, target_dir):
        Creates the destination directory, skips unsupported extensions,
        saves accepted uploads using unique filenames, logs each saved
        file, and returns a list of pathlib.Path objects.

File Handling:
    Accepted by this module:
        PDF, DOCX, TXT, PPTX, MD, CSV, XLSX, XLS, DB, SQLITE, SQLITE3.

    Currently loaded by document_ops.py:
        PDF, DOCX, and TXT.

Error Handling:
    Unsupported file extensions are skipped with a warning.
    File-saving and reading errors are logged and raised as
    DocumentPortalException.

Dependencies:
    - pathlib
    - re
    - uuid
    - typing
    - CustomLogger
    - DocumentPortalException

Pipeline Position:
    This module is the File Saving stage of Data Ingestion. It receives
    uploaded file objects and returns local file paths to data_ingestion.py,
    which passes those paths to document_ops.py for document loading.

Important Notes:
    - Filenames are sanitized before being written to disk.
    - A random suffix prevents filename collisions.
    - The original filename is logged for traceability.
    - SUPPORTED_EXTENSIONS describes formats accepted for saving only.
    - Add a corresponding loader in document_ops.py before treating a
      newly accepted extension as supported by the complete ingestion flow.
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Iterable, List

from multi_doc_chat.logger.custom_logger import CustomLogger
from multi_doc_chat.exception.custom_exception import DocumentPortalException


SUPPORTED_EXTENSIONS = {
    ".pdf", ".docx", ".txt", ".pptx", ".md", ".csv",
    ".xlsx", ".xls", ".db", ".sqlite", ".sqlite3",
}

log = CustomLogger().get_logger(__name__)


def _get_filename(uploaded_file) -> str:
    """Get the original filename from an uploaded or file-like object."""
    return getattr(uploaded_file, "filename", getattr(uploaded_file, "name", "file"))


def _read_bytes(uploaded_file) -> bytes:
    """Read uploaded content from supported file interfaces and return bytes."""
    if hasattr(uploaded_file, "file") and hasattr(uploaded_file.file, "read"):
        file_obj = uploaded_file.file
        if callable(getattr(file_obj, "seek", None)):
            file_obj.seek(0)
        data = file_obj.read()
    elif callable(getattr(uploaded_file, "read", None)):
        if callable(getattr(uploaded_file, "seek", None)):
            uploaded_file.seek(0)
        data = uploaded_file.read()
    elif callable(getattr(uploaded_file, "getbuffer", None)):
        data = uploaded_file.getbuffer()
    else:
        raise ValueError("Unsupported uploaded file object; no readable interface")

    return data.tobytes() if isinstance(data, memoryview) else data


def _safe_filename(original_name: str, ext: str) -> str:
    """Create a unique, filesystem-safe filename based on the original name."""
    stem = re.sub(r"[^a-zA-Z0-9_\-]", "_", Path(original_name).stem).lower()
    return f"{stem}_{uuid.uuid4().hex[:6]}{ext}"


def save_uploaded_files(uploaded_files: Iterable, target_dir: Path) -> List[Path]:
    """Validate, save uploaded files, and return their local paths."""
    try:
        target_dir = Path(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        saved: List[Path] = []

        for uploaded_file in uploaded_files:
            name = _get_filename(uploaded_file)
            ext = Path(name).suffix.lower()

            if ext not in SUPPORTED_EXTENSIONS:
                log.warning("Unsupported file skipped", filename=name)
                continue

            out_path = target_dir / _safe_filename(name, ext)
            out_path.write_bytes(_read_bytes(uploaded_file))
            saved.append(out_path)
            log.info("File saved for ingestion", uploaded=name, saved_as=str(out_path))

        return saved

    except Exception as e:
        log.error("Failed to save uploaded files", error=str(e), dir=str(target_dir))
        raise DocumentPortalException("Failed to save uploaded files", e) from e


# =============================================================================
# FILE SAVING WORKFLOW
# =============================================================================
#
# 1. data_ingestion.py receives uploaded file objects.
# 2. save_uploaded_files() creates the target directory if required.
# 3. _get_filename() extracts the original filename.
# 4. The file extension is checked against SUPPORTED_EXTENSIONS.
#       Unsupported extension -> Log warning -> Skip file.
#       Supported extension   -> Continue processing.
# 5. _safe_filename() sanitizes the filename and adds a unique UUID suffix.
# 6. _read_bytes() reads the uploaded content as bytes.
# 7. The content is written to the target directory.
# 8. The saved pathlib.Path is added to the result list.
# 9. save_uploaded_files() returns all successfully saved file paths.
# 10. data_ingestion.py passes those paths to document_ops.load_documents().
# 11. document_ops.py loads supported document formats into LangChain
#     Document objects for chunking, embedding, and FAISS indexing.
#
# Important distinction:
#     This module currently accepts more extensions for file saving than
#     document_ops.py can load. The complete ingestion pipeline currently
#     loads PDF, DOCX, and TXT only.
#
# =============================================================================
