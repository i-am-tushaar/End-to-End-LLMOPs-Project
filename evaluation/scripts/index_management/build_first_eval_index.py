
"""
===============================================================================
Module: build_first_eval_index.py

Purpose:
    Builds and verifies the first dedicated evaluation FAISS index.

Document:
    attention_is_all_you_need.pdf

Output:
    evaluation/fixtures/test_indexes/attention_is_all_you_need/

Dependencies:
    - io, json
    - pathlib.Path
    - ingestion_orchestrator.py -> ChatIngestor

===============================================================================
"""

import io
import json
from pathlib import Path

from multi_doc_chat.src.document_ingestion.ingestion_orchestrator import ChatIngestor


# =============================================================================
# EVALUATION INDEX CREATION
# =============================================================================

# 1. Define project and evaluation paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]

DOCUMENT_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "fixtures"
    / "test_documents"
    / "attention_is_all_you_need.pdf"
)

UPLOAD_DIR = (
    PROJECT_ROOT
    / "evaluation"
    / "fixtures"
    / "test_uploads"
)

INDEX_BASE_DIR = (
    PROJECT_ROOT
    / "evaluation"
    / "fixtures"
    / "test_indexes"
)

SESSION_ID = "attention_is_all_you_need"
INDEX_DIR = INDEX_BASE_DIR / SESSION_ID


# 2. Adapt a local file to the upload interface expected by file_io.py
class EvaluationFile(io.BytesIO):
    """Wrap a local file as a compatible upload object."""

    def __init__(self, file_path: Path):
        super().__init__(file_path.read_bytes())
        self.filename = file_path.name


def main():
    # 3. Validate the source document
    if not DOCUMENT_PATH.exists():
        raise FileNotFoundError(f"Document not found: {DOCUMENT_PATH}")

    # 4. Prevent accidental overwriting of an existing index
    if (INDEX_DIR / "index.faiss").exists() or (INDEX_DIR / "index.pkl").exists():
        raise FileExistsError(f"Index already exists: {INDEX_DIR}")

    # 5. Wrap the PDF as a file-like upload object
    uploaded_file = EvaluationFile(DOCUMENT_PATH)

    try:
        # 6. Build the index using the existing ingestion pipeline
        ingestor = ChatIngestor(
            temp_base=UPLOAD_DIR,
            faiss_base=INDEX_BASE_DIR,
            use_session_dirs=True,
            session_id=SESSION_ID,
        )

        retriever = ingestor.build_retriever(
            uploaded_files=[uploaded_file],
            chunk_size=1000,
            chunk_overlap=200,
            k=5,
            search_type="mmr",
            fetch_k=20,
            lambda_mult=0.5,
        )

        # 7. Verify the generated FAISS index files
        required_files = [
            INDEX_DIR / "index.faiss",
            INDEX_DIR / "index.pkl",
            INDEX_DIR / "ingested_meta.json",
        ]

        missing_files = [path.name for path in required_files if not path.exists()]
        if missing_files:
            raise RuntimeError(f"Index creation incomplete: {missing_files}")

        # 8. Read metadata and count registered chunks
        metadata = json.loads(
            (INDEX_DIR / "ingested_meta.json").read_text(encoding="utf-8")
        )
        chunk_count = len(metadata.get("rows", {}))

        print("\nEvaluation index created successfully.")
        print(f"Document: {DOCUMENT_PATH.name}")
        print(f"Index directory: {INDEX_DIR}")
        print(f"Registered chunks: {chunk_count}")

        for path in required_files:
            print(f"{path.name}: {path.stat().st_size:,} bytes")

        print(f"Retriever type: {type(retriever).__name__}")

    finally:
        uploaded_file.close()


if __name__ == "__main__":
    main()


# =============================================================================
# WORKFLOW
# =============================================================================

# 1. Read the evaluation PDF from fixtures/test_documents/.
# 2. Validate that the source document exists.
# 3. Wrap the local PDF as a file-like upload object.
# 4. Initialize ChatIngestor with evaluation-specific directories.
# 5. Save the uploaded file using save_uploaded_files().
# 6. Load the PDF into LangChain Document objects.
# 7. Split documents into chunks (1000 size, 200 overlap).
# 8. Generate embeddings and create the FAISS index.
# 9. Save index files and chunk fingerprints.
# 10. Verify index files and registered chunk count.


# =============================================================================
# ASCII FLOWCHART
# =============================================================================

#       Evaluation PDF
#             |
#             v
#       EvaluationFile
#             |
#             v
#       ChatIngestor
#             |
#             v
#     save_uploaded_files()
#             |
#             v
#       load_documents()
#             |
#             v
#      split_documents()
#             |
#             v
#       FaissManager
#             |
#             v
#      Generate Embeddings
#             |
#             v
#       Create FAISS Index
#             |
#             v
#       Save Index Files
#             |
#             v
#       Verify Index
#
# =============================================================================
