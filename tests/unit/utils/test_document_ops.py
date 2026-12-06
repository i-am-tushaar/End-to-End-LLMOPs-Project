"""
MODULE: test_document_ops.py

PURPOSE:
    Test document loading and FastAPI file adaptation.

FUNCTION DEFINITIONS:
    test_load_pdf_documents(): Tests PDF loading.
    test_load_docx_documents(): Tests DOCX loading.
    test_load_txt_documents(): Tests TXT loading.
    test_unsupported_extension_is_skipped(): Tests unsupported files.
    test_load_documents_returns_empty_list(): Tests empty input.
    test_loader_error_raises_document_portal_exception(): Tests loader errors.
    test_file_adapter_name_and_getbuffer(): Tests adapter filename and bytes.
    test_file_adapter_default_name(): Tests missing filename fallback.
    test_file_adapter_resets_file_pointer(): Tests file pointer reset.

NOTES:
    Only PDF, DOCX, and TXT are loaded by document_ops.py.
"""

from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.documents import Document

from multi_doc_chat.utils.document_ops import load_documents, FastAPIFileAdapter
from multi_doc_chat.exception.custom_exception import DocumentPortalException


# TEST 1: Verify PDF document loading.
def test_load_pdf_documents():
    """Check that PDF files are loaded into Document objects."""
    # 1. Create a sample PDF path.
    path = Path("sample.pdf")

    # 2. Mock the PDF loader.
    expected = [Document(page_content="PDF content")]
    with patch("multi_doc_chat.utils.document_ops.PyPDFLoader") as loader:
        loader.return_value.load.return_value = expected

        # 3. Load the document.
        result = load_documents([path])

    # 4. Verify the result.
    assert result == expected
    loader.assert_called_once_with(str(path))


# TEST 2: Verify DOCX document loading.
def test_load_docx_documents():
    """Check that DOCX files use Docx2txtLoader."""
    # 1. Create a sample DOCX path.
    path = Path("sample.docx")

    # 2. Mock the DOCX loader.
    expected = [Document(page_content="DOCX content")]
    with patch("multi_doc_chat.utils.document_ops.Docx2txtLoader") as loader:
        loader.return_value.load.return_value = expected

        # 3. Load the document.
        result = load_documents([path])

    # 4. Verify the result.
    assert result == expected
    loader.assert_called_once_with(str(path))


# TEST 3: Verify TXT document loading.
def test_load_txt_documents():
    """Check that TXT files use UTF-8 encoding."""
    # 1. Create a sample TXT path.
    path = Path("sample.txt")

    # 2. Mock the TXT loader.
    expected = [Document(page_content="TXT content")]
    with patch("multi_doc_chat.utils.document_ops.TextLoader") as loader:
        loader.return_value.load.return_value = expected

        # 3. Load the document.
        result = load_documents([path])

    # 4. Verify the loader and result.
    assert result == expected
    loader.assert_called_once_with(str(path), encoding="utf-8")


# TEST 4: Verify unsupported extensions are skipped.
def test_unsupported_extension_is_skipped():
    """Check that unsupported files do not get loaded."""
    # 1. Provide an unsupported file.
    path = Path("sample.xlsx")

    # 2. Run document loading.
    result = load_documents([path])

    # 3. Confirm no documents are returned.
    assert result == []


# TEST 5: Verify empty input.
def test_load_documents_returns_empty_list():
    """Check that an empty path list returns an empty document list."""
    # 1. Pass an empty list.
    result = load_documents([])

    # 2. Verify the result.
    assert result == []


# TEST 6: Verify loader errors are wrapped.
def test_loader_error_raises_document_portal_exception():
    """Check that loader failures raise DocumentPortalException."""
    # 1. Create a PDF path.
    path = Path("sample.pdf")

    # 2. Make the loader raise an error.
    with patch("multi_doc_chat.utils.document_ops.PyPDFLoader") as loader:
        loader.return_value.load.side_effect = RuntimeError("Loading failed")

        # 3. Verify exception handling.
        with pytest.raises(DocumentPortalException):
            load_documents([path])


# TEST 7: Verify adapter filename and file content.
def test_file_adapter_name_and_getbuffer():
    """Check that the adapter exposes filename and uploaded bytes."""
    # 1. Create a mock upload file.
    upload = MagicMock()
    upload.filename = "sample.txt"
    upload.file = BytesIO(b"sample content")

    # 2. Create the adapter.
    adapter = FastAPIFileAdapter(upload)

    # 3. Verify filename and content.
    assert adapter.name == "sample.txt"
    assert adapter.getbuffer() == b"sample content"


# TEST 8: Verify default filename.
def test_file_adapter_default_name():
    """Check that missing filenames use the default name."""
    # 1. Create an upload without a filename.
    upload = MagicMock()
    upload.filename = None
    upload.file = BytesIO(b"content")

    # 2. Create the adapter.
    adapter = FastAPIFileAdapter(upload)

    # 3. Verify the fallback filename.
    assert adapter.name == "file"


# TEST 9: Verify file pointer reset.
def test_file_adapter_resets_file_pointer():
    """Check that getbuffer reads content from the beginning."""
    # 1. Create a file and move its pointer.
    upload = MagicMock()
    upload.filename = "sample.txt"
    upload.file = BytesIO(b"sample content")
    upload.file.seek(5)

    # 2. Create the adapter and read content.
    adapter = FastAPIFileAdapter(upload)

    # 3. Verify the complete content is returned.
    assert adapter.getbuffer() == b"sample content"


# WORKFLOW:
# 1. Create sample paths or mock uploaded files.
# 2. Mock the appropriate document loader.
# 3. Call load_documents() or FastAPIFileAdapter.
# 4. Verify returned documents, filenames, bytes, or exceptions.

# FLOWCHART:
# Test Input -> Mock Loader / UploadFile -> Function Call
#            -> Verify Result -> Test Pass / Fail