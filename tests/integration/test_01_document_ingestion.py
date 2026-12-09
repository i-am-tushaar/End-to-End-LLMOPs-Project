
"""
MODULE: test_document_ingestion.py

PURPOSE:
Verify the complete document ingestion workflow using real application
components and reusable fake model dependencies.

FUNCTION / FIXTURE DEFINITIONS:
- test_txt_document_ingestion_pipeline():
  Verifies file saving, document loading, chunking, FAISS indexing,
  and document retrieval.

NOTES:
- Uses the actual ChatIngestor and FaissManager.
- Uses real FAISS indexing and retrieval.
- Imports FakeModelLoader from integration/fakes.py.
- No external embedding or LLM API calls are made.
"""

from io import BytesIO

import multi_doc_chat.src.document_ingestion.ingestion_orchestrator as ingestion_module

from tests.integration.fakes import FakeModelLoader


# =============================================================================
# INTEGRATION TEST 1: DOCUMENT INGESTION
# =============================================================================

def test_txt_document_ingestion_pipeline(tmp_path, monkeypatch):
    """Verify saving, loading, chunking, indexing, and retrieval of a TXT file."""

    # Step 1: Initialize the shared fake model loader.
    fake_loader = FakeModelLoader()

    # Step 2: Replace ModelLoader in the ingestion module.
    monkeypatch.setattr(
        ingestion_module, "ModelLoader",
        lambda: fake_loader
    )

    # Step 3: Prepare a TXT document in memory.
    content = (
        "FAISS is a vector similarity search library. "
        "It helps retrieve relevant document chunks. "
        "Document ingestion prepares text for retrieval."
    )
    uploaded_file = BytesIO(content.encode("utf-8"))
    uploaded_file.name = "integration_test.txt"

    # Step 4: Initialize ChatIngestor with temporary directories.
    ingestor = ingestion_module.ChatIngestor(
        temp_base=str(tmp_path / "data"),
        faiss_base=str(tmp_path / "faiss_index"),
        use_session_dirs=False
    )

    # Step 5: Run the actual ingestion workflow.
    retriever = ingestor.build_retriever(
        uploaded_files=[uploaded_file],
        chunk_size=60,
        chunk_overlap=10,
        k=3,
        search_type="similarity"
    )

    # Step 6: Verify that the uploaded file was saved.
    saved_files = list((tmp_path / "data").glob("*.txt"))
    assert len(saved_files) == 1

    # Step 7: Verify that the FAISS index and metadata were created.
    index_dir = tmp_path / "faiss_index"
    assert (index_dir / "index.faiss").exists()
    assert (index_dir / "index.pkl").exists()
    assert (index_dir / "ingested_meta.json").exists()

    # Step 8: Search the real FAISS retriever.
    results = retriever.invoke("What is FAISS used for?")

    # Step 9: Verify that relevant documents were returned.
    assert results
    assert all(hasattr(doc, "page_content") for doc in results)
    assert any("FAISS" in doc.page_content for doc in results)

    # Step 10: Verify that the fake embeddings were used.
    assert fake_loader.embeddings is not None


# =============================================================================
# WORKFLOW
# =============================================================================
#
# 1. Initialize FakeModelLoader.
# 2. Replace the ingestion module's ModelLoader.
# 3. Prepare an in-memory TXT document.
# 4. Initialize ChatIngestor with temporary directories.
# 5. Save and load the uploaded document.
# 6. Split the document into chunks.
# 7. Create and save the real FAISS index.
# 8. Configure the retriever.
# 9. Search the index and verify retrieved documents.
#
# FLOWCHART:
#
#       In-memory TXT File
#               |
#               v
#          ChatIngestor
#               |
#               v
#       Save Uploaded File
#               |
#               v
#        Load and Split Text
#               |
#               v
#         FakeEmbeddings
#               |
#               v
#         Real FAISS Index
#               |
#               v
#         FAISS Retriever
#               |
#               v
#       Verify Retrieved Docs
#               |
#               v
#          Test Passed
#
# =============================================================================
