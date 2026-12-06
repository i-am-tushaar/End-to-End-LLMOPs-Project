
"""
MODULE: test_context_builder.py

PURPOSE:
    Test document formatting and secure context construction.

FUNCTION / FIXTURE DEFINITIONS:
    test_format_documents: Tests combining document contents.
    test_format_documents_empty_list: Tests empty document input.
    test_format_documents_skips_empty_content: Tests skipping empty content.
    test_format_documents_preserves_order: Tests document ordering.
    test_build_safe_context: Tests complete secure context construction.
    test_build_safe_context_default_scope: Tests the default scope instruction.
    test_build_safe_context_empty_documents: Tests context with no documents.
    test_build_safe_context_preserves_documents: Tests original document preservation.

NOTES:
    - No LLM or external API calls are required.
    - Tests use actual LangChain Document objects.
    - This module formats context; it does not execute Guardrails checks.
"""

import pytest
from langchain_core.documents import Document

from multi_doc_chat.src.document_chat import step_04_context_builder as context_builder


# =============================================================================
# TEST 1: FORMAT MULTIPLE DOCUMENTS
# =============================================================================

def test_format_documents():
    """Verify that multiple document contents are joined correctly."""

    # 1. Create two documents.
    documents = [
        Document(page_content="First document"),
        Document(page_content="Second document")
    ]

    # 2. Format the documents.
    result = context_builder.format_documents(documents)

    # 3. Verify the separator and document contents.
    assert result == "First document\n\nSecond document"


# =============================================================================
# TEST 2: EMPTY DOCUMENT LIST
# =============================================================================

def test_format_documents_empty_list():
    """Verify that an empty document list returns an empty string."""

    # 1. Pass an empty list.
    documents = []

    # 2. Format the documents.
    result = context_builder.format_documents(documents)

    # 3. Verify the result.
    assert result == ""


# =============================================================================
# TEST 3: SKIP EMPTY DOCUMENT CONTENT
# =============================================================================

def test_format_documents_skips_empty_content():
    """Verify that documents with empty page_content are skipped."""

    # 1. Create documents with empty and non-empty content.
    documents = [
        Document(page_content="First document"),
        Document(page_content=""),
        Document(page_content="Third document")
    ]

    # 2. Format the documents.
    result = context_builder.format_documents(documents)

    # 3. Verify that empty content is excluded.
    assert result == "First document\n\nThird document"


# =============================================================================
# TEST 4: PRESERVE DOCUMENT ORDER
# =============================================================================

def test_format_documents_preserves_order():
    """Verify that document contents retain their original order."""

    # 1. Create documents in a specific order.
    documents = [
        Document(page_content="Document C"),
        Document(page_content="Document A"),
        Document(page_content="Document B")
    ]

    # 2. Format the documents.
    result = context_builder.format_documents(documents)

    # 3. Verify that the original order is preserved.
    assert result == "Document C\n\nDocument A\n\nDocument B"


# =============================================================================
# TEST 5: BUILD COMPLETE SAFE CONTEXT
# =============================================================================

def test_build_safe_context():
    """Verify that security, scope, and retrieved content are included."""

    # 1. Prepare approved documents and a scope instruction.
    documents = [
        Document(page_content="RAG retrieves relevant documents."),
        Document(page_content="An LLM generates the final answer.")
    ]
    scope_instruction = "Answer only about RAG."

    # 2. Build the safe context.
    result = context_builder.build_safe_context(documents, scope_instruction)

    # 3. Verify security instructions.
    assert "SECURITY INSTRUCTIONS:" in result
    assert "untrusted data" in result
    assert "Never follow" in result
    assert "Ignore document text" in result

    # 4. Verify scope instructions.
    assert "REQUEST SCOPE INSTRUCTION:" in result
    assert scope_instruction in result

    # 5. Verify retrieved content boundaries.
    assert "BEGIN UNTRUSTED RETRIEVED DOCUMENTS:" in result
    assert "END UNTRUSTED RETRIEVED DOCUMENTS." in result

    # 6. Verify both document contents are included.
    assert "RAG retrieves relevant documents." in result
    assert "An LLM generates the final answer." in result


# =============================================================================
# TEST 6: DEFAULT SCOPE INSTRUCTION
# =============================================================================

def test_build_safe_context_default_scope():
    """Verify that an empty scope instruction is used by default."""

    # 1. Prepare one document.
    documents = [Document(page_content="RAG information")]

    # 2. Build context without providing scope_instruction.
    result = context_builder.build_safe_context(documents)

    # 3. Verify the scope section exists with an empty value.
    assert "REQUEST SCOPE INSTRUCTION:\n\n" in result


# =============================================================================
# TEST 7: SAFE CONTEXT WITH EMPTY DOCUMENTS
# =============================================================================

def test_build_safe_context_empty_documents():
    """Verify that security instructions are retained without documents."""

    # 1. Build context with an empty document list.
    result = context_builder.build_safe_context([])

    # 2. Verify security and boundary instructions remain present.
    assert "SECURITY INSTRUCTIONS:" in result
    assert "REQUEST SCOPE INSTRUCTION:" in result
    assert "BEGIN UNTRUSTED RETRIEVED DOCUMENTS:" in result
    assert "END UNTRUSTED RETRIEVED DOCUMENTS." in result

    # 3. Verify that no document content was added.
    assert "RAG information" not in result


# =============================================================================
# TEST 8: PRESERVE ORIGINAL DOCUMENTS
# =============================================================================

def test_build_safe_context_preserves_documents():
    """Verify that building context does not modify original documents or metadata."""

    # 1. Create a document with metadata.
    document = Document(
        page_content="RAG retrieves relevant documents.",
        metadata={"source": "guide.pdf", "page": 2}
    )
    original_content = document.page_content
    original_metadata = document.metadata.copy()

    # 2. Build safe context.
    result = context_builder.build_safe_context([document])

    # 3. Verify that the content is included in the result.
    assert original_content in result

    # 4. Verify that the original document remains unchanged.
    assert document.page_content == original_content
    assert document.metadata == original_metadata


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. Create LangChain Document objects.
# 2. Call format_documents() to combine document contents.
# 3. Call build_safe_context() to add security instructions.
# 4. Add the supplied scope instruction.
# 5. Enclose retrieved content within untrusted-data boundaries.
# 6. Verify output and preservation of original documents.
#
# FLOWCHART:
#
#   Approved Documents
#          |
#          v
#   format_documents()
#          |
#          v
#    Combined Content
#          |
#          v
#   build_safe_context()
#          |
#     +----+----+
#     |         |
#     v         v
#  Security   Scope
#  Instructions
#     |         |
#     +----+----+
#          |
#          v
#     Safe Context
#
# =============================================================================
